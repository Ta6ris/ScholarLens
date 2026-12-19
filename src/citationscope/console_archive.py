"""Project frozen V8.7 relation files into the standard console response."""
import json
from collections import Counter
from datetime import datetime, timezone, timedelta


def result(path):
    def read(name):
        return json.loads((path / name).read_text("utf8"))

    sel = read("selection.json")
    notes = read("review-notes.txt")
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
            e.update(candidate=r["id"], note=note, stop=r["stop"], independence=r["status"])
            evidence.append(e)
            labels.update(set(e["labels"]))
            cases.extend(r["cases"])
            people.extend(r["profiles"])
            claims.extend(dict(q,evidence_id=eid,role="第 %s 页" % q["page"],action=q["statement"],
                               evidence_fragments=[]) for q in r["claims"])
            work["picks"].append(dict(id=eid,title=r["title"],cid=r["id"],why=x["lead"]["why"],
                                      sources=x["sources"],grade="A" if r["A"] else "B" if r["B"] else ""))
            steps = r["steps"]
            traces.append(dict(evidence_id=eid,stop=r["stop"],reason=steps[-1].get("question"),
                               steps=[dict(s,arg=s.get("where"),result=s.get("receipt")) for s in steps]))
            for i,s in enumerate(steps):
                received = [str(q.get("kind"))+" · "+q["status"] for q in s.get("receipt",[])]
                events.append(dict(action=f'{key} {r["id"]} · 第 {i+1} 轮 · {s["action"]}',
                    tool=s.get("where") or s["action"],at=r["title"],evidence_ids=[eid],
                    observation=s.get("question"),result=" / ".join(received+s["errors"]) or s["progress"],
                    decision=" / ".join(a.get("reason","") for a in s.get("resolved",{}).values())
                             or (steps[i+1]["action"] if i+1<len(steps) else r["stop"])))
    count = len(evidence)
    b = sum(r["B"] for r in rows.values())
    return dict(frozen=True,manifest=dict(scope=dict(scholar="Kai Yu",scholar_zh="俞凯",
        institution_zh="上海交通大学",from_year=sel["config"]["years"][0],to_year=sel["config"]["years"][1]),
        started_at=datetime.fromtimestamp(start, timezone(timedelta(hours=8))).isoformat()),
        coverage=dict(per_work=works,attempted=count,candidates=count,pdf_obtained=count,body_located=count,
                      verified_labels=labels,status=Counter(e["status"] for e in evidence),
                      high_value=dict(distinct_papers=b,b_papers=b,a_papers=sum(r["A"] for r in rows.values()))),
        evidence=evidence,high_value_evidence=cases,important_people=people,important_teams=[],
        agent=events,research_traces=traces,impact_claims=claims,ecosystem=[],summary=read("summary.json"))
