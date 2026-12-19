"""Normalized public web search and extraction over the shared HTTP client."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import math

from .http import Download
from .impact_common import canonical_url
from .source_health import ToolResult, ToolStatus, error_status

TAVILY_URL = "https://api.tavily.com"


def response_with(*fields):
    def validate(data):
        result = json.loads(data)
        if not isinstance(result, dict) or any(not isinstance(result.get(key), list) for key in fields):
            raise ValueError("invalid provider response")
    return validate


@dataclass(frozen=True)
class WebPage:
    url: str
    text: str
    snapshot: tuple[Download, str]
    title: str = ""
    publisher: str = ""
    published_at: str | None = None
    author: str = ""
    author_url: str = ""


@dataclass
class Extraction:
    pages: dict[str, WebPage]
    errors: dict[str, str]
    cache_hits: int = 0


class Tavily:
    name = "tavily"

    def __init__(self, web, key, *, search_cache_days=3, page_cache_days=7):
        self.web = web
        self.key = key.get_secret_value().strip() if key else ""
        self.search_cache_days = search_cache_days
        self.page_cache_days = page_cache_days

    @property
    def available(self):
        return bool(self.key)

    def request(self, path, payload, cache_days, validate):
        return self.web.post_json(TAVILY_URL + path, self.name, payload,
                                  headers={"Authorization": "Bearer " + self.key},
                                  validate=validate, cache_days=cache_days)

    def search(self, query, limit=5):
        common = dict(source=self.name, query=query)
        if not self.available:
            return ToolResult(**common, status=ToolStatus.AUTH_REQUIRED,
                              failure_detail={"error": "missing_TAVILY_API_KEY", "configuration": "TAVILY_API_KEY"})
        reply = self.request("/search", {"query": query, "max_results": limit, "search_depth": "basic",
                                         "include_raw_content": False, "include_answer": False},
                             self.search_cache_days, response_with("results"))
        if not reply:
            return ToolResult(**common, status=error_status(self.web.last_error),
                              retry_after=self.web.last_retry_after, failure_detail={"error": self.web.last_error})
        results, invalid = [], 0
        for row in json.loads(reply.data)["results"][:limit]:
            url = canonical_url(row.get("url")) if isinstance(row, dict) else ""
            if not url or not isinstance(row.get("title"), str) or not row["title"].strip():
                invalid += 1
                continue
            item = {"title": row["title"], "url": url, "description": text(row, "content")}
            item.update({key: text(row, key) for key in ("publisher", "author", "author_url") if text(row, key)})
            score = row.get("score")
            if type(score) in {float, int} and 0 <= score <= 1 and math.isfinite(score):
                item["score"] = score
            if date := text(row, "published_date"):
                item["published_date"] = date
            results.append(item)
        status = (ToolStatus.PARTIAL if results else ToolStatus.PARSE_ERROR) if invalid else (
            ToolStatus.SUCCESS if results else ToolStatus.EMPTY)
        return ToolResult(**common, status=status, results=results,
                          failure_detail={"error": "invalid_search_results", "invalid_rows": invalid} if invalid else {},
                          provenance=[{"url": reply.url, "sha256": reply.sha256, "snapshot": reply.file,
                                       "fetched_at": self.web.last_fetched_at}])

    def cached_extractions(self, urls):
        """Reuse Tavily page snapshots when the URL batch changes between runs."""
        wanted, pages = set(urls), {}
        directory = self.web.store.directory
        now = datetime.now(timezone.utc)
        for row in reversed(self.web.store.events("web_extract_snapshot")):
            url = row.get("url")
            if row.get("provider") != self.name or url not in wanted or url in pages:
                continue
            try:
                captured = row["fetched_at"]
                if not self.web.cache_only and (now - datetime.fromisoformat(captured)).total_seconds() >= self.page_cache_days * 86400:
                    continue
                digest, raw_digest = row["sha256"], row["response_sha256"]
                if any(not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value)
                       for value in (digest, raw_digest)):
                    continue
                blob = directory / "blobs" / digest[:2] / digest
                response = (directory / "blobs" / raw_digest[:2] / raw_digest).read_bytes()
                body = blob.read_bytes()
                if sha256(body).hexdigest() != digest or sha256(response).hexdigest() != raw_digest:
                    continue
                item = next((item for item in json.loads(response)["results"] if isinstance(item, dict)
                             and canonical_url(item.get("url")) == url and text(item, "raw_content").encode() == body), None)
                if item:
                    proof = Download(body, url, blob.relative_to(directory).as_posix(), digest)
                    pages[url] = WebPage(url, body.decode("utf-8"), (proof, captured), text(item, "title"),
                                         text(item, "publisher"), text(item, "published_date") or None,
                                         text(item, "author"), text(item, "author_url"))
            except (OSError, KeyError, TypeError, ValueError):
                continue
        return pages

    def extract(self, urls, *, reuse_pages=False):
        requested = sorted({url for raw in urls if (url := canonical_url(raw))})
        result = Extraction({}, {})
        if not requested:
            return result
        if not self.available:
            return Extraction({}, dict.fromkeys(requested, "missing_TAVILY_API_KEY"))
        if reuse_pages and not self.web.refresh:
            result.pages = self.cached_extractions(requested)
            result.cache_hits = len(result.pages)
            requested = [url for url in requested if url not in result.pages]
            if not requested:
                return result
        reply = self.request("/extract", {"urls": requested, "extract_depth": "basic", "format": "markdown"},
                             self.page_cache_days, response_with("results", "failed_results"))
        if not reply:
            result.errors = dict.fromkeys(requested, self.web.last_error)
            return result
        captured = self.web.last_fetched_at
        payload = json.loads(reply.data)
        for row in payload["results"]:
            if not isinstance(row, dict):
                continue
            url = canonical_url(row.get("url"))
            content = text(row, "raw_content")
            if url in requested and content.strip():
                digest, file = self.web.store.blob(content.encode("utf-8"))
                snapshot = Download(content.encode("utf-8"), url, file.as_posix(), digest), captured
                result.pages[url] = WebPage(url, content, snapshot, text(row, "title"), text(row, "publisher"),
                                            text(row, "published_date") or None, text(row, "author"), text(row, "author_url"))
                self.web.store.event("web_extract_snapshot", {"provider": self.name, "url": url,
                                     "sha256": digest, "file": file.as_posix(), "fetched_at": captured,
                                     "response_sha256": reply.sha256})
        failed = {canonical_url(row.get("url")) for row in payload["failed_results"] if isinstance(row, dict)}
        result.errors = {url: "extract_failed" if url in failed else "extract_missing_body"
                         for url in requested if url not in result.pages}
        return result


def text(row, key):
    value = row.get(key)
    return value if isinstance(value, str) else ""


def provider(web, settings, **options):
    providers = {"tavily": Tavily}
    return providers[settings.web_search_provider](web, settings.tavily_api_key, **options)


def main():
    """Opt-in connectivity check with one search and one extraction."""
    import argparse
    from pathlib import Path
    import ssl

    from .http import Web
    from .models import Settings
    from .store import Store

    parser = argparse.ArgumentParser(description="Check live web search and extraction.")
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    settings = Settings()
    store = Store(args.data_dir, "web-search-connectivity")
    web = Web(store, 2, refresh=True, verify=ssl.create_default_context())
    try:
        search = provider(web, settings)
        result = search.search("F5-TTS official project", 1)
        extracted = search.extract([result.results[0]["url"]]) if result.results else Extraction({}, {})
        print(json.dumps({"provider": search.name, "search": result.status, "results": len(result.results),
                          "extract": len(extracted.pages), "search_error": result.failure_detail.get("error"),
                          "extract_errors": extracted.errors}, ensure_ascii=False))
        return 0 if extracted.pages else 1
    finally:
        web.client.close()
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
