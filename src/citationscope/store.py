from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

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
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS state (
                run TEXT, key TEXT, payload TEXT, PRIMARY KEY (run, key)
            );
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY, body TEXT, final_url TEXT, fetched_at TEXT
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, run TEXT, at TEXT, kind TEXT, payload TEXT
            );
            CREATE TABLE IF NOT EXISTS evidence (
                run TEXT, id TEXT, payload TEXT, identities TEXT, PRIMARY KEY (run, id)
            );
        """)

    def close(self) -> None:
        self.db.close()

    def get(self, key: str):
        row = self.db.execute("SELECT payload FROM state WHERE run=? AND key=?", (self.run, key)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key: str, payload) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO state VALUES (?, ?, ?)",
                            (self.run, key, json.dumps(payload, ensure_ascii=False)))

    def discovery_snapshot(self, source: Store) -> None:
        with self.db:
            self.db.execute("""
                INSERT OR IGNORE INTO state (run, key, payload)
                SELECT ?, key, payload FROM state WHERE run=? AND
                (key IN ('scholar','homepage_publications','representative_ranking','representatives')
                 OR key LIKE 'candidate:%')
            """, (self.run, source.run))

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
            self.db.execute("INSERT INTO events (run, at, kind, payload) VALUES (?, ?, ?, ?)",
                            (self.run, timestamp(), kind, json.dumps(payload, ensure_ascii=False)))

    def events(self, kind: str | None = None) -> list[dict]:
        sql = "SELECT id, at, kind, payload FROM events WHERE run=?"
        args = [self.run]
        if kind:
            sql += " AND kind=?"
            args.append(kind)
        return [{"event_id": row["id"], "at": row["at"], "event": row["kind"], **json.loads(row["payload"])}
                for row in self.db.execute(sql + " ORDER BY id", args)]

    def decision(self, decision: Decision) -> None:
        self.event("decision", decision.model_dump(mode="json"))

    def save_evidence(self, evidence: Evidence, identities: list[Identity]) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO evidence VALUES (?, ?, ?, ?)", (
                self.run, evidence.evidence_id, evidence.model_dump_json(),
                json.dumps([identity.model_dump(mode="json") for identity in identities], ensure_ascii=False),
            ))

    def read_evidence(self) -> tuple[dict[str, Evidence], list[Identity]]:
        evidence, identities = {}, []
        for row in self.db.execute("SELECT * FROM evidence WHERE run=? ORDER BY id", (self.run,)):
            item = Evidence.model_validate_json(row["payload"])
            evidence[item.evidence_id] = item
            identities.extend(Identity.model_validate(record) for record in json.loads(row["identities"]))
        return evidence, identities
