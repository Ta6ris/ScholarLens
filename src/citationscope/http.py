from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

from .store import Store, timestamp

SECRET_PARAMS = {"api_key", "apikey", "key", "email", "mailto", "token", "access_token"}
ORDER_INTERVAL = {"api.semanticscholar.org": 1.1, "export.arxiv.org": 3, "api.opencitations.net": .6}
MAX_PDF_BYTES = 25 * 1024 * 1024
TRANSFER_TIMEOUT = 35


def public_url(url: str | httpx.URL) -> str:
    parsed = httpx.URL(url)
    params = [(key, value) for key, value in parsed.params.multi_items() if key.lower() not in SECRET_PARAMS]
    return str(parsed.copy_with(params=httpx.QueryParams(params), username="", password=""))


@dataclass
class Download:
    data: bytes
    url: str
    file: str
    sha256: str


class Web:
    def __init__(self, store: Store, budget: int, email: str = "", transport=None, *, cache_only=False) -> None:
        self.store, self.budget = store, budget
        self.client = httpx.Client(
            follow_redirects=True, timeout=httpx.Timeout(18, connect=5), transport=transport,
            headers={"User-Agent": "CitationScope/0.1" + (f" (mailto:{email})" if email else "")},
        )
        self.calls = 0
        self.recent: dict[str, float] = {}
        self.cooldowns: dict[str, float] = {}
        self.last_error = ""
        self.cache_only = cache_only
        self.last_fetched_at = ""
        self.transfer_timeout = TRANSFER_TIMEOUT

    @staticmethod
    def supported(url: str) -> bool:
        parsed = urlsplit(url)
        return parsed.scheme in {"https", "http"} and bool(parsed.hostname) and parsed.username is None

    def get(self, url: str, source: str, *, params=None, headers=None, pdf=False) -> Download | None:
        self.last_error = ""
        self.last_fetched_at = ""
        if not self.supported(url):
            self.last_error = "unsupported_url"
            return None
        if urlsplit(url).scheme == "http":
            url = "https:" + url[5:]
        request = self.client.build_request("GET", url, params=params, headers=headers)
        shown = public_url(request.url)
        key = hashlib.sha256((shown + ("#pdf" if pdf else "")).encode()).hexdigest()
        cached = self.store.db.execute("SELECT * FROM cache WHERE key=?", (key,)).fetchone()
        if cached:
            path = self.store.directory / cached["body"]
            if path.is_file():
                data = path.read_bytes()
                self.last_fetched_at = cached["fetched_at"]
                self.store.event("http", {"source": source, "url": shown, "result": "cache_hit",
                                           "final_url": cached["final_url"], "file": cached["body"],
                                           "fetched_at": cached["fetched_at"]})
                return Download(data, cached["final_url"], cached["body"], path.name)

        if pdf and not self.cache_only:
            # Do not restart a transfer that just timed out in a prefetch worker.
            failure = self.store.get("transfer_failure:" + key)
            if failure and time.time() - failure["at"] < 1800:
                self.last_error = failure["error"]
                self.store.event("http", {"source": source, "url": shown, "result": "failed_link_cooldown"})
                return None
        if self.cache_only:
            self.last_error = "not_in_cache"
            self.store.event("http", {"source": source, "url": shown, "result": self.last_error})
            return None
        host = request.url.host
        if self.cooldowns.get(host, 0) > time.monotonic():
            self.last_error = "source_cooldown"
            self.store.event("http", {"source": source, "url": shown, "result": self.last_error})
            return None
        for attempt in range(2):
            if self.calls >= self.budget:
                self.last_error = "http_budget_exhausted"
                self.store.event("http", {"source": source, "url": shown, "result": self.last_error})
                return None
            delay = ORDER_INTERVAL.get(host, .25) - (time.monotonic() - self.recent.get(host, 0))
            if delay > 0:
                time.sleep(delay)
            self.recent[host] = time.monotonic()
            self.calls += 1
            record = {"source": source, "url": shown, "attempt": attempt + 1}
            try:
                started = time.monotonic()
                with self.client.stream("GET", url, params=params, headers=headers) as response:
                    record["status"] = response.status_code
                    response.raise_for_status()
                    body = bytearray()
                    limit = MAX_PDF_BYTES if pdf else 10 * 1024 * 1024
                    length = response.headers.get("content-length", "")
                    if length.isdigit() and int(length) > limit:
                        raise ValueError("body_size_limit")
                    for chunk in response.iter_bytes(64 * 1024):
                        if time.monotonic() - started > self.transfer_timeout:
                            raise ValueError("body_transfer_timeout")
                        body.extend(chunk)
                        if len(body) > limit:
                            raise ValueError("body_size_limit")
                        if pdf and len(body) >= 1024 and b"%PDF-" not in body[:1024]:
                            raise ValueError("not_pdf")
                    if pdf and b"%PDF-" not in body[:1024]:
                        raise ValueError("not_pdf")
                    data = bytes(body)
                    final = public_url(response.url)
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                self.last_error = f"http_{status}"
                self.store.event("http", {**record, "result": self.last_error})
                if status in {429, 503}:
                    retry_after = error.response.headers.get("retry-after", "")
                    wait = int(retry_after) if retry_after.isdigit() else 60
                    if status == 429 or wait > 3 and retry_after:
                        self.cooldowns[host] = time.monotonic() + max(wait, 15)
                        break
                if status not in {408, 500, 502, 503, 504}:
                    break
            except (httpx.HTTPError, ValueError) as error:
                self.last_error = str(error) if isinstance(error, ValueError) else type(error).__name__
                self.store.event("http", {**record, "result": self.last_error})
                if pdf and self.last_error in {"body_transfer_timeout", "body_size_limit", "ReadTimeout"}:
                    self.store.put("transfer_failure:" + key, {"at": time.time(), "error": self.last_error})
                    break
                if isinstance(error, ValueError):
                    break
            else:
                digest, file = self.store.blob(data)
                fetched = timestamp()
                self.last_fetched_at = fetched
                with self.store.db:
                    self.store.db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?, ?)",
                                          (key, file.as_posix(), final, fetched))
                self.store.event("http", {**record, "result": "downloaded", "final_url": final,
                                           "file": file.as_posix(), "sha256": digest, "fetched_at": fetched})
                return Download(data, final, file.as_posix(), digest)
            if attempt == 0:
                time.sleep(1)
        return None

    def json(self, url: str, source: str, **kwargs):
        reply = self.get(url, source, **kwargs)
        if reply:
            try:
                return json.loads(reply.data)
            except (ValueError, UnicodeError):
                self.store.event("parse_error", {"source": source, "url": reply.url, "file": reply.file})
        return None
