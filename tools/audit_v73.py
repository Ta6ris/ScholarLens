"""Offline evidence utilization audit after freezing. No API access."""
from pathlib import Path
from collections import Counter
from citationscope.v7 import read, save, write_csv, lines, Store


def audit(root):
    assert (root/"freeze.json").exists()
    db=Store(Path("data"),root.name)
    evidence,_=db.read_evidence()
    results=[]
    for path in sorted((root/"relations").glob("*.json")):
        r=read(path)
        if "evidence" in r:
            assert evidence[r["eid"]].model_dump(mode="json")==r["evidence"]
        steps=r["steps"]
        anchors={x["span_id"] for x in r.get("evidence",{}).get("excerpts",[])}
        opened={r["map"][k]["evidence_id"] for s in steps for k in s["visible"]}
        direct=[s for s in steps if s.get("actual",[""])[0]=="anchor"]
        fetched={s["actual"][1] for s in direct}
        accepted={q["anchor_id"] for q in r["claims"]}
        results.append(dict(target=r["key"],id=r["id"],paper=r["title"],anchors=len(anchors),
            first=len(anchors.intersection(r["shown"])),seen=len(anchors & opened),steps=len(steps),
            anchor_reads=len(direct),used_new=len(fetched & accepted),accepted_after_first=len(accepted-set(r["shown"])),
            strict=r["B"],stop=r["stop"],facts=[q["kind"] for q in r["claims"]],
            rejected=[e for s in steps for q in s.get("receipt",[]) if q["status"]=="rejected" for e in q["issues"]]))
    return results,dict(**{k:sum(r[k] for r in results) for k in
        ("anchors","first","seen","steps","anchor_reads","used_new","accepted_after_first")},
        outcomes=Counter(x["result"] for x in db.events("llm")),models=Counter(x["model"] for x in lines(root/"usage.jsonl")))


if __name__=="__main__":
    dest=Path("outputs/v73-main-01")
    totals={}
    for root in [Path("outputs/v71-main-01"),Path("outputs/v72-main-01"),dest]:
        rows,totals[root.name]=audit(root)
        if root==dest:
            write_csv(dest/"utilization.csv",rows)
    save(dest/"utilization.json",totals)
    print(totals)
