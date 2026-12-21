"""SQLite-backed host pacing and circuit state shared across runs and workers."""

from contextlib import contextmanager
from datetime import timezone
from email.utils import parsedate_to_datetime
from enum import StrEnum
import time

from pydantic import BaseModel, Field


class ToolStatus(StrEnum):
    SUCCESS = "SUCCESS"
    EMPTY = "EMPTY"
    RATE_LIMITED = "RATE_LIMITED"
    TIMEOUT = "TIMEOUT"
    ACCESS_DENIED = "ACCESS_DENIED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    PARTIAL = "PARTIAL"
    PARSE_ERROR = "PARSE_ERROR"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    INVALID_INPUT = "INVALID_INPUT"


class ToolResult(BaseModel):
    status: ToolStatus
    source: str
    query: str
    results: list[dict] = Field(default_factory=list)
    provenance: list[dict] = Field(default_factory=list)
    failure_detail: dict = Field(default_factory=dict)
    retry_after: float | None = None
    coverage: dict = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)


def retry_seconds(header: str, now: float) -> float | None:
    if header.isdecimal():
        return float(header)
    try:
        value = parsedate_to_datetime(header)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return max(0, value.timestamp() - now)
    except (ValueError, TypeError, OverflowError):
        return None


def error_status(error: str) -> ToolStatus:
    if "timeout" in error.casefold() or error == "http_408":
        return ToolStatus.TIMEOUT
    return {
        "http_429": ToolStatus.RATE_LIMITED,
        "source_cooldown": ToolStatus.RATE_LIMITED,
        "http_401": ToolStatus.AUTH_REQUIRED,
        "http_403": ToolStatus.ACCESS_DENIED,
        "access_challenge": ToolStatus.ACCESS_DENIED,
        "http_400": ToolStatus.INVALID_INPUT,
        "http_422": ToolStatus.INVALID_INPUT,
        "unsupported_url": ToolStatus.INVALID_INPUT,
        "parse_error": ToolStatus.PARSE_ERROR,
    }.get(error, ToolStatus.SOURCE_UNAVAILABLE)


class SourceHealth:
    def __init__(self, store, openalex_rpm, *, clock=time.time, sleep=time.sleep):
        self.db = store.db
        self.clock, self.sleep = clock, sleep
        self.intervals = {
            "api.openalex.org": 60 / openalex_rpm,
            "api.semanticscholar.org": 1.1,
            "export.arxiv.org": 3,
            "api.opencitations.net": 0.6,
        }
        self.db.execute("""CREATE TABLE IF NOT EXISTS source_health (
            host TEXT PRIMARY KEY, slot REAL DEFAULT 0, until REAL DEFAULT 0,
            enquires INTEGER DEFAULT 0, successes INTEGER DEFAULT 0, consecutive INTEGER DEFAULT 0,
            last_success REAL, status TEXT DEFAULT '', last_error TEXT DEFAULT '')""")

    @contextmanager
    def transaction(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            yield

    def snapshot(self, host):
        now = self.clock()
        row = self.db.execute("SELECT * FROM source_health WHERE host=?", (host,)).fetchone()
        if not row:
            return {"available": True, "requests": 0}
        return dict(
            available=row["until"] <= now,
            requests=row["enquires"],
            success_rate=row["successes"] / row["enquires"] if row["enquires"] else None,
            consecutive_failures=row["consecutive"],
            last_success=row["last_success"],
            status=row["status"],
            error=row["last_error"],
            cooldown_until=row["until"],
            retry_after=max(0, row["until"] - now),
        )

    def acquire(self, host):
        while True:
            with self.transaction():
                self.db.execute("INSERT OR IGNORE INTO source_health(host) VALUES (?)", (host,))
                row = self.db.execute(
                    "SELECT slot, until, last_error FROM source_health WHERE host=?", (host,)
                ).fetchone()
                now = self.clock()
                if row["until"] > now:
                    return row["last_error"], row["until"] - now
                wait = row["slot"] - now
                if wait <= 0:
                    self.db.execute(
                        "UPDATE source_health SET slot=? WHERE host=?",
                        (now + self.intervals.get(host, 0.25), host),
                    )
                    return "", None
            self.sleep(wait)

    def record(self, host, error="", header=""):
        status = error_status(error)
        now = self.clock()
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO source_health(host) VALUES (?)", (host,))
            if not error:
                self.db.execute(
                    """UPDATE source_health SET enquires=enquires+1, successes=successes+1,
                    consecutive=0, last_success=?, status='SUCCESS', last_error='' WHERE host=? AND until<=?""",
                    (now, host, now),
                )
                # An in-flight success cannot release another worker's cooldown.
                self.db.execute(
                    """UPDATE source_health SET enquires=enquires+1, successes=successes+1,
                    last_success=? WHERE host=? AND until>?""",
                    (now, host, now),
                )
                return
            failures = (
                self.db.execute("SELECT consecutive FROM source_health WHERE host=?", (host,)).fetchone()[0]
                + 1
            )
            delay = 0
            if status == ToolStatus.RATE_LIMITED:
                retry = retry_seconds(header, now)
                delay = max(1, retry if retry is not None else 60)
            elif status == ToolStatus.AUTH_REQUIRED:
                delay = 120
            elif error == "access_challenge":
                delay = 300
            elif status == ToolStatus.ACCESS_DENIED and host.startswith("api."):
                delay = 60
            elif error == "http_503" and header:
                delay = retry_seconds(header, now) or 15
            elif failures >= 2 and (
                status in {ToolStatus.TIMEOUT, ToolStatus.PARSE_ERROR} or error.startswith("http_5")
            ):
                delay = min(60, 2 ** min(failures, 6))
            self.db.execute(
                """UPDATE source_health SET enquires=enquires+1, consecutive=?,
                status=CASE WHEN until>? THEN status ELSE ? END,
                last_error=CASE WHEN until>? THEN last_error ELSE ? END, until=max(until,?) WHERE host=?""",
                (failures, now, status, now, error, now + delay if delay else 0, host),
            )
