from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from .store import Store, timestamp
from .source_health import SourceHealth, retry_seconds

SECRET_PARAMS = {"api_key", "apikey", "key", "email", "mailto", "token", "access_token"}
ORDER_INTERVAL = {"api.semanticscholar.org": 1.1, "export.arxiv.org": 3, "api.opencitations.net": 0.6}
MAX_PDF_BYTES = 25 * 1024 * 1024
TRANSFER_TIMEOUT = 35
GITHUB_HOST = "api.github.com"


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
    def __init__(
        self,
        store: Store,
        budget: int,
        email: str = "",
        transport=None,
        *,
        cache_only=False,
        health_rpm=None,
        shared=None,
        refresh=False,
        url_guard=None,
        verify=True,
    ) -> None:
        self.store, self.budget = store, budget
        self.client = httpx.Client(
            follow_redirects=True,
            timeout=httpx.Timeout(18, connect=5),
            transport=transport,
            verify=verify,
            headers={"User-Agent": "CitationScope/0.1" + (f" (mailto:{email})" if email else "")},
        )
        self.shared = shared
        self._calls = 0
        self.recent: dict[str, float] = {}
        self.cooldowns: dict[str, float] = {}
        self.reported_cooldowns = set()
        self.github_rate_limit = None
        self.last_error = ""
        self.cache_only = cache_only
        self.last_fetched_at = ""
        self.transfer_timeout = TRANSFER_TIMEOUT
        self.transport = transport
        self.health_rpm = health_rpm
        self.health = SourceHealth(store, health_rpm) if health_rpm else None
        self.last_retry_after = None
        self.refresh = refresh
        self.refreshed = set()
        if url_guard:
            self.client.event_hooks["request"].append(lambda request: url_guard(request.url))

    @property
    def calls(self):
        return self.shared.calls if self.shared else self._calls

    @calls.setter
    def calls(self, value):
        self._calls = value

    @staticmethod
    def supported(url: str) -> bool:
        parsed = urlsplit(url)
        return parsed.scheme in {"https", "http"} and bool(parsed.hostname) and parsed.username is None

    def get(
        self,
        url: str,
        source: str,
        *,
        params=None,
        headers=None,
        pdf=False,
        validate=None,
        redirects=True,
        cache_days=None,
    ) -> Download | None:
        return self._request(
            "GET",
            url,
            source,
            params=params,
            headers=headers,
            pdf=pdf,
            validate=validate,
            redirects=redirects,
            cache_days=cache_days,
        )

    def post_json(
        self, url: str, source: str, payload: dict, *, headers=None, validate=json.loads, cache_days=None
    ) -> Download | None:
        return self._request(
            "POST",
            url,
            source,
            headers=headers,
            validate=validate,
            redirects=False,
            cache_days=cache_days,
            payload=payload,
        )

    def _request(
        self,
        method,
        url,
        source,
        *,
        params=None,
        headers=None,
        pdf=False,
        validate=None,
        redirects=True,
        cache_days=None,
        payload=None,
    ):
        self.last_error = ""
        self.last_fetched_at = ""
        self.last_retry_after = None
        if not self.supported(url):
            self.last_error = "unsupported_url"
            return None
        if urlsplit(url).scheme == "http":
            url = "https:" + url[5:]
        request = self.client.build_request(method, url, params=params, headers=headers, json=payload)
        shown = public_url(request.url)
        cache_input = shown + ("#pdf" if pdf else "")
        if method == "POST":
            cache_input = "POST\n" + shown + "\n" + json.dumps(payload, sort_keys=True)
        key = hashlib.sha256(cache_input.encode()).hexdigest()
        options = dict(pdf=pdf, validate=validate, redirects=redirects, cache_days=cache_days)
        if self.health or self.shared:
            with self.store.lease("http:" + key, ttl=180):
                return self._download(request, shown, key, source, **options)
        return self._download(request, shown, key, source, **options)

    def _download(self, request, shown, key, source, *, pdf, validate, redirects, cache_days):
        config = self.store.get("research_config") if self.cache_only else None
        if config and config.get("layer") == "C":
            cached = self.store.db.execute(
                "SELECT * FROM fixed_cache WHERE run=? AND key=?", (self.store.run, key)
            ).fetchone()
        else:
            cached = self.store.db.execute("SELECT * FROM cache WHERE key=?", (key,)).fetchone()
        if cached and not self.cache_only and (cache_days is not None or self.refresh):
            fetched = datetime.fromisoformat(cached["fetched_at"])
            expired = (
                cache_days is not None
                and (datetime.now(timezone.utc) - fetched).total_seconds() >= cache_days * 86400
            )
            if expired or (self.refresh and key not in self.refreshed):
                cached = None
        if cached:
            path = self.store.directory / cached["body"]
            if path.is_file():
                data = path.read_bytes()
                try:
                    if self.health and pdf and hashlib.sha256(data).hexdigest() != path.name:
                        raise ValueError("corrupt_cache")
                    if validate:
                        validate(data)
                except (ValueError, UnicodeError):
                    data = None
            else:
                data = None
            if data is not None and (redirects or cached["final_url"] == shown):
                self.last_fetched_at = cached["fetched_at"]
                self.store.event(
                    "http",
                    {
                        "source": source,
                        "url": shown,
                        "result": "cache_hit",
                        "final_url": cached["final_url"],
                        "file": cached["body"],
                        "fetched_at": cached["fetched_at"],
                    },
                )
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
        if host == GITHUB_HOST:
            state = self.store.get("github_rate_limit") or {}
            if state.get("retry_at", 0) > time.time():
                self.github_rate_limit = state
                self.last_retry_after = state["retry_at"] - time.time()
        if self.last_retry_after is not None or self.cooldowns.get(host, 0) > time.monotonic():
            self.last_error = "source_cooldown"
            if host != GITHUB_HOST or host not in self.reported_cooldowns:
                self.store.event(
                    "http",
                    {
                        "source": source,
                        "url": shown,
                        "result": self.last_error,
                        "retry_after": self.last_retry_after,
                    },
                )
                self.reported_cooldowns.add(host)
            return None
        for attempt in range(2):
            if self.calls >= self.budget:
                self.last_error = "http_budget_exhausted"
                self.store.event("http", {"source": source, "url": shown, "result": self.last_error})
                return None
            if self.health:
                self.last_error, self.last_retry_after = self.health.acquire(host)
                if self.last_error:
                    self.store.event(
                        "http",
                        {
                            "source": source,
                            "url": shown,
                            "result": "source_cooldown",
                            "error": self.last_error,
                            "retry_after": self.last_retry_after,
                        },
                    )
                    return None
            else:
                delay = ORDER_INTERVAL.get(host, 0.25) - (time.monotonic() - self.recent.get(host, 0))
                if delay > 0:
                    time.sleep(delay)
            self.recent[host] = time.monotonic()
            if self.shared:
                if self.shared.take() is None:
                    self.last_error = "http_budget_exhausted"
                    return None
            else:
                self.calls += 1
            record = {"source": source, "url": shown, "attempt": attempt + 1}
            try:
                started = time.monotonic()
                with self.client.stream(
                    request.method,
                    request.url,
                    headers=request.headers,
                    content=request.content,
                    follow_redirects=redirects,
                ) as response:
                    record["status"] = response.status_code
                    if (
                        validate
                        and response.status_code == 202
                        and "text/html" in response.headers.get("content-type", "")
                    ):
                        raise ValueError("access_challenge")
                    if self.health or host == GITHUB_HOST:
                        record["quota"] = {
                            key: response.headers[key]
                            for key in (
                                "x-ratelimit-remaining",
                                "x-ratelimit-limit",
                                "x-ratelimit-reset",
                                "retry-after",
                            )
                            if key in response.headers
                        }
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
                if validate:
                    try:
                        validate(data)
                    except (ValueError, UnicodeError) as error:
                        raise ValueError("parse_error") from error
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                headers = error.response.headers
                if (
                    status == 403
                    and host == GITHUB_HOST
                    and (headers.get("x-ratelimit-remaining") == "0" or headers.get("retry-after"))
                ):
                    status = 429
                self.last_error = f"http_{status}"
                if self.health:
                    header = error.response.headers.get("retry-after", "")
                    self.health.record(host, self.last_error, header)
                    self.last_retry_after = self.health.snapshot(host)["retry_after"] or retry_seconds(
                        header, time.time()
                    )
                if status == 429 and host == GITHUB_HOST:
                    now = time.time()
                    retry = retry_seconds(headers.get("retry-after", ""), now)
                    reset = headers.get("x-ratelimit-reset", "")
                    if headers.get("x-ratelimit-remaining") == "0" and reset.isdecimal() and len(reset) <= 12:
                        retry = max(retry or 0, int(reset) - now)
                    delay = max(1, retry) if retry is not None else 60
                    self.github_rate_limit = {
                        "host": host,
                        "status": error.response.status_code,
                        "headers": record["quota"],
                        "retry_at": now + delay,
                    }
                    self.last_retry_after = delay
                    self.store.put("github_rate_limit", self.github_rate_limit)
                    record["retry_at"] = self.github_rate_limit["retry_at"]
                    self.reported_cooldowns.add(host)
                    self.store.event("http", {**record, "result": self.last_error})
                    break
                self.store.event("http", {**record, "result": self.last_error})
                if status in {429, 503}:
                    retry_after = error.response.headers.get("retry-after", "")
                    wait = int(retry_after) if retry_after.isdigit() else 60
                    if status == 429 or wait > 3 and retry_after:
                        if not self.health:
                            self.cooldowns[host] = time.monotonic() + max(wait, 15)
                        break
                if status not in {408, 500, 502, 503, 504}:
                    break
            except (httpx.HTTPError, ValueError) as error:
                self.last_error = str(error) if isinstance(error, ValueError) else type(error).__name__
                if self.health:
                    self.health.record(host, self.last_error)
                    self.last_retry_after = self.health.snapshot(host)["retry_after"] or None
                self.store.event("http", {**record, "result": self.last_error})
                if pdf and self.last_error in {"body_transfer_timeout", "body_size_limit", "ReadTimeout"}:
                    self.store.put("transfer_failure:" + key, {"at": time.time(), "error": self.last_error})
                    break
                if isinstance(error, ValueError):
                    break
            else:
                if self.health:
                    self.health.record(host)
                self.last_error = ""
                digest, file = self.store.blob(data)
                fetched = timestamp()
                self.last_fetched_at = fetched
                with self.store.db:
                    self.store.db.execute(
                        "INSERT OR REPLACE INTO cache VALUES (?, ?, ?, ?)",
                        (key, file.as_posix(), final, fetched),
                    )
                if self.refresh:
                    self.refreshed.add(key)
                self.store.event(
                    "http",
                    {
                        **record,
                        "result": "downloaded",
                        "final_url": final,
                        "file": file.as_posix(),
                        "sha256": digest,
                        "fetched_at": fetched,
                    },
                )
                return Download(data, final, file.as_posix(), digest)
            if attempt == 0:
                time.sleep(1)
        return None

    def json(self, url: str, source: str, **kwargs):
        if self.health:
            kwargs.setdefault("validate", json.loads)
        reply = self.get(url, source, **kwargs)
        if reply:
            try:
                return json.loads(reply.data)
            except (ValueError, UnicodeError):
                self.last_error = "parse_error"
                self.store.event("parse_error", {"source": source, "url": reply.url, "file": reply.file})
        return None
