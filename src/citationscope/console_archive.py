"""Project frozen V8.7 relation files into the standard console response."""
import json
from collections import Counter
from datetime import datetime, timezone, timedelta


def result(path):
    def read(name):
        return json.loads((path / name).read_text("utf8"))

    sel = read("selection.json")
    notes = read("review-notes.txt") if (path / "review-notes.txt").exists() else {}
    rows = {(r["key"], r["id"]): r for r in (read(f.relative_to(path)) for f in path.glob("relations/*.json"))}
    evidence, cases, people, claims, traces, events, works = [], [], [], [], [], [], []
    labels = Counter()
    start = json.loads((path / "requests.jsonl").read_text("utf8").splitlines()[0])["at"]
    for key, group in sel["targets"].items():
        snap = read(key+"-snapshot.json")
        ranked = read(key+"-ranked.json")
        selected = group["selected"]
        assert selected == [x["id"] for x in ranked[:len(selected)]]
        batch = [rows[key, cid] for cid in selected]
        work = dict(title=batch[0]["evidence"]["target"]["title"], key=key,
                    status=Counter(r["evidence"]["status"] for r in batch),
                    candidates=len(batch), attempted=len(batch), body_located=len(batch),
                    raw=len(snap["raw"]), pool=len(snap["pool"]), ranked=len(ranked),
                    compared=group["compared"], sources=snap["notes"], query=snap["query"],
                    start=snap["start"], until=snap["until"], picks=[])
        works.append(work)
        for pos, r in enumerate(batch):
            x = ranked[pos]
            eid = r["eid"]
            note = notes.get(key+"/"+r["id"], "")
            e = r["evidence"]
            code=f"E{pos+1:02d}"
            e.update(code=code,assessment=r.get("assessment",{}),candidate=r["id"], note=note, stop=r["stop"], independence=r["status"])
            evidence.append(e)
            labels.update(set(e["labels"]))
            cases.extend(r["cases"])
            people.extend(r["profiles"])
            claims.extend(dict(q,evidence_id=eid,role="第 %s 页" % q["page"],action=q["statement"],
                               evidence_fragments=q.get("evidence_fragments",[])[1:]) for q in r["claims"])
            work["picks"].append(dict(id=eid,title=r["title"],cid=code+" · "+r["id"],why=x["lead"]["why"],
                                      sources=x["sources"],grade="A" if r["A"] else "B" if r["B"] else ""))
            steps = r["steps"]
            spans = {key: {k: item.get(k) for k in ("page", "text", "section")}
                     for key, item in r.get("map", {}).items()}
            traces.append(dict(evidence_id=eid,stop=r["stop"],spans=spans,reason=steps[-1].get("question"),
                               steps=[dict(s,arg=s.get("where"),result=s.get("receipt")) for s in steps]))
            for i,s in enumerate(steps):
                received = [str(q.get("kind"))+" · "+q["status"] for q in s.get("receipt",[])]
                events.append(dict(action=f'{key} {code} {r["id"]} · 第 {i+1} 轮 · {s["action"]}',
                    tool=s.get("where") or s["action"],at=r["title"],evidence_ids=[eid],
                    observation=s.get("question"),result=" / ".join(received+s["errors"]) or s["progress"],
                    decision=" / ".join(a.get("reason","") for a in s.get("resolved",{}).values())
                             or (steps[i+1]["action"] if i+1<len(steps) else r["stop"])))
    count = len(evidence)
    b = sum(r["B"] for r in rows.values())
    return dict(frozen=True,version=sel["config"]["version"],manifest=dict(scope=dict(scholar="Kai Yu",scholar_zh="俞凯",
        institution_zh="上海交通大学",from_year=sel["config"]["years"][0],to_year=sel["config"]["years"][1]),
        started_at=datetime.fromtimestamp(start, timezone(timedelta(hours=8))).isoformat()),
        coverage=dict(per_work=works,attempted=count,candidates=count,pdf_obtained=count,body_located=count,
                      verified_labels=labels,status=Counter(e["status"] for e in evidence),
                      high_value=dict(distinct_papers=b,b_papers=b,a_papers=sum(r["A"] for r in rows.values()))),
        evidence=evidence,high_value_evidence=cases,important_people=people,important_teams=[],
        agent=events,research_traces=traces,impact_claims=claims,ecosystem=[],summary=read("summary.json"))


def combined(root):
    """Serve both immutable batches together without copying or changing their records."""
    main = result(root / "v89-main-01")
    state = result(root / "v89-state-01")
    for field in ("agent","research_traces","impact_claims","evidence","high_value_evidence","important_people"):
        state[field].extend(main[field])
    state["summary"].update(main["summary"])
    c, other = state["coverage"], main["coverage"]
    c["per_work"].extend(other["per_work"])
    for field in ("candidates","attempted","pdf_obtained","body_located"):
        c[field] += other[field]
    for field in ("status","verified_labels"):
        c[field].update(other[field])
    for field in c["high_value"]:
        c["high_value"][field] += other["high_value"][field]
    state["manifest"]["started_at"] = main["manifest"]["started_at"]
    return state
