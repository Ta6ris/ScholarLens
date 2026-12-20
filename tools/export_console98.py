"""Build the portable console view from completed runs without model calls."""
import csv
import hashlib
import json
from pathlib import Path

import pymupdf
from citationscope.reader96 import index_pages


def export(base=Path("outputs/benchmark98")):
    main = base / "main"

    def read(name):
        return json.loads((main / (name + ".json")).read_bytes())

    def rows(name):
        with (base / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    data = {name: read(name) for name in (
        "coverage", "manifest", "evidence", "high_value_evidence", "important_people",
        "important_teams", "impact_claims", "research_traces", "agent", "ecosystem")}
    report = {name: rows(name) for name in ("metrics", "works", "retention", "usage")}
    details = rows("details")
    report["targets"] = {a: list(dict.fromkeys(r["target"] for r in details if r["arm"] == a))
                         for a in ("98direct", "react", "planner", "98full", "full")}
    data.update(frozen=True, version=data["manifest"]["version"], benchmark=report)
    for w in data["coverage"]["per_work"]:
        focus = read("focus-" + w["key"])
        w["direction"] = focus["focus"]
        w["shortlist"] = [dict(title=r["paper"]["title"], score=r.get("priority"),
                               reason=r.get("model_reason", "")) for r in focus["rows"]]
        w["sources"] = [s for s in w["sources"] if s.get("source")]
    traces = {r["evidence_id"]: r for r in data["research_traces"]}
    summaries = {r["id"]: r for r in read("summary")}
    for e in data["evidence"]:
        code = e["code"]
        result = read("results/" + code)
        summary = summaries[code]
        assert summary["title"] == e["citing"]["title"]
        e.update(candidate=result["cid"], independence=summary["independence"] or "未确认",
                 grade=summary["grade"])
        checks = read("identities/" + code)
        if checks["pdf"] != e["document"]["sha256"]:
            raise ValueError("Identity record PDF mismatch")
        e["pending"] = [dict(name=c["name"], roster=c["roster"])
                        for c in checks["checks"] if c.get("roster") and not c.get("verified")]
        t = traces[e["evidence_id"]]
        doc = e["document"]
        path = main / "cache" / doc["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == doc["sha256"]
        with pymupdf.open(path) as pdf:
            spans = index_pages({str(i+1): p.get_text() for i, p in enumerate(pdf)})
        t["spans"] = {}
        t["accepted"] = summary["accepted"]
        t["submitted"] = summary["submitted"]
        for step, raw in zip(t["steps"], result["trace"], strict=True):
            step.update(visible=raw["visible"], errors=raw["errors"], arg=raw["query"],
                        gained=raw["added"], question=raw["gap"] or raw["coverage"])
            for key in raw["visible"]:
                t["spans"][key] = dict(page=spans[key]["page"], text=spans[key]["quote"])
    m = next(r for r in report["metrics"] if r["arm"] == "98full")
    assert len(traces) == len(data["evidence"]) == int(m["N"])
    assert sum(bool(e["grade"]) for e in data["evidence"]) == int(m["H"])
    assert len(data["impact_claims"]) == int(m["strict"])
    path = base / "console.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    temp.replace(path)


if __name__ == "__main__":
    export()

