from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from .models import Decision, Evidence, Identity


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, directory: Path, run: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.directory = directory
        self.run = run
        self.db = sqlite3.connect(directory / "citationscope.sqlite3", timeout=30)
        self.db.row_factory = sqlite3.Row
        deadline = time.monotonic() + 10
        while True:
            try:
                if self.db.execute("PRAGMA journal_mode").fetchone()[0] != "wal":
                    self.db.execute("PRAGMA journal_mode=WAL")
                break
            except sqlite3.OperationalError as error:
                if "locked" not in str(error).casefold() or time.monotonic() >= deadline:
                    self.db.close()
                    raise
                time.sleep(0.05)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS state (
                run TEXT, key TEXT, payload TEXT, PRIMARY KEY (run, key)
            );
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY, body TEXT, final_url TEXT, fetched_at TEXT
            );
            CREATE TABLE IF NOT EXISTS fixed_cache (
                run TEXT, key TEXT, body TEXT, final_url TEXT, fetched_at TEXT, PRIMARY KEY(run,key)
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, run TEXT, at TEXT, kind TEXT, payload TEXT
            );
            CREATE TABLE IF NOT EXISTS evidence (
                run TEXT, id TEXT, payload TEXT, identities TEXT, PRIMARY KEY (run, id)
            );
            CREATE TABLE IF NOT EXISTS request_leases (
                key TEXT PRIMARY KEY, owner TEXT NOT NULL, expires REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS runtime_gates (
                key TEXT PRIMARY KEY, next_at REAL NOT NULL DEFAULT 0, paused_until REAL NOT NULL DEFAULT 0
            );
        """)

    def close(self) -> None:
        self.db.close()

    def get(self, key: str):
        row = self.db.execute("SELECT payload FROM state WHERE run=? AND key=?", (self.run, key)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key: str, payload) -> None:
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO state VALUES (?, ?, ?)",
                (self.run, key, json.dumps(payload, ensure_ascii=False)),
            )

    @contextmanager
    def lease(self, key: str, *, ttl=1800, wait=True, renew=False):
        owner = uuid4().hex
        while True:
            now = time.time()
            with self.db:
                changed = self.db.execute(
                    """INSERT INTO request_leases VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET owner=excluded.owner, expires=excluded.expires
                    WHERE request_leases.expires<=?""",
                    (key, owner, now + ttl, now),
                ).rowcount
            if changed:
                break
            if not wait:
                yield False
                return
            time.sleep(0.15)
        finished = Event()
        heartbeat = None
        if renew:

            def extend():
                db = sqlite3.connect(self.directory / "citationscope.sqlite3", timeout=15)
                try:
                    while not finished.wait(ttl / 3):
                        with db:
                            db.execute(
                                "UPDATE request_leases SET expires=? WHERE key=? AND owner=?",
                                (time.time() + ttl, key, owner),
                            )
                finally:
                    db.close()

            heartbeat = Thread(target=extend, daemon=True)
            heartbeat.start()
        try:
            yield True
        finally:
            finished.set()
            if heartbeat:
                heartbeat.join()
            with self.db:
                self.db.execute("DELETE FROM request_leases WHERE key=? AND owner=?", (key, owner))

    def request_slot(self, key, interval):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT next_at, paused_until FROM runtime_gates WHERE key=?", (key,)
            ).fetchone()
            now = time.time()
            if row and row["paused_until"] > now:
                return None
            at = max(now, row["next_at"] if row else now)
            self.db.execute(
                """INSERT INTO runtime_gates(key,next_at) VALUES (?,?)
                ON CONFLICT(key) DO UPDATE SET next_at=excluded.next_at""",
                (key, at + interval),
            )
        return at

    def pause_requests(self, key, delay):
        with self.db:
            self.db.execute(
                """INSERT INTO runtime_gates(key,paused_until) VALUES (?,?)
                ON CONFLICT(key) DO UPDATE SET paused_until=max(paused_until,excluded.paused_until)""",
                (key, time.time() + delay),
            )

    def delay_requests(self, key, delay):
        with self.db:
            self.db.execute(
                """INSERT INTO runtime_gates(key,next_at) VALUES (?,?)
                ON CONFLICT(key) DO UPDATE SET next_at=max(next_at,excluded.next_at)""",
                (key, time.time() + delay),
            )

    def paused(self, key):
        row = self.db.execute("SELECT paused_until FROM runtime_gates WHERE key=?", (key,)).fetchone()
        return bool(row and row["paused_until"] > time.time())

    def discovery_snapshot(self, source: Store) -> None:
        with self.db:
            self.db.execute(
                """
                INSERT OR IGNORE INTO state (run, key, payload)
                SELECT ?, key, payload FROM state WHERE run=? AND
                (key IN ('scholar','homepage_publications','representative_ranking','representatives')
                 OR key LIKE 'candidate:%')
            """,
                (self.run, source.run),
            )

    def blob(self, content: bytes) -> tuple[str, Path]:
        digest = hashlib.sha256(content).hexdigest()
        relative = Path("blobs") / digest[:2] / digest
        target = self.directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            import tempfile

            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
                handle.write(content)
                temporary = Path(handle.name)
            temporary.replace(target)
        return digest, relative

    def event(self, kind: str, payload: dict) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO events (run, at, kind, payload) VALUES (?, ?, ?, ?)",
                (self.run, timestamp(), kind, json.dumps(payload, ensure_ascii=False)),
            )

    def events(self, kind: str | None = None) -> list[dict]:
        sql = "SELECT id, at, kind, payload FROM events WHERE run=?"
        args = [self.run]
        if kind:
            sql += " AND kind=?"
            args.append(kind)
        return [
            {"event_id": row["id"], "at": row["at"], "event": row["kind"], **json.loads(row["payload"])}
            for row in self.db.execute(sql + " ORDER BY id", args)
        ]

    def decision(self, decision: Decision) -> None:
        self.event("decision", decision.model_dump(mode="json"))

    def save_evidence(self, evidence: Evidence, identities: list[Identity]) -> None:
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO evidence VALUES (?, ?, ?, ?)",
                (
                    self.run,
                    evidence.evidence_id,
                    evidence.model_dump_json(),
                    json.dumps(
                        [identity.model_dump(mode="json") for identity in identities], ensure_ascii=False
                    ),
                ),
            )

    def read_evidence(self) -> tuple[dict[str, Evidence], list[Identity]]:
        evidence, identities = {}, []
        for row in self.db.execute("SELECT * FROM evidence WHERE run=? ORDER BY id", (self.run,)):
            item = Evidence.model_validate_json(row["payload"])
            evidence[item.evidence_id] = item
            identities.extend(Identity.model_validate(record) for record in json.loads(row["identities"]))
        return evidence, identities

    def read_identities(self, evidence_id: str) -> list[Identity]:
        row = self.db.execute(
            "SELECT identities FROM evidence WHERE run=? AND id=?", (self.run, evidence_id)
        ).fetchone()
        return [Identity.model_validate(record) for record in json.loads(row[0])] if row else []
