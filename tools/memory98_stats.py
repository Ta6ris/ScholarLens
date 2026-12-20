"""Matched post-hoc diagnostics, never read by the investigator."""
import csv
import json
import sqlite3
from collections import Counter
from pathlib import Path
from citationscope.v92 import digest

root=Path("outputs/benchmark98")
def read(path):
    return json.loads(path.read_bytes())

with (root/"details.csv").open(encoding="utf-8-sig") as f:
    rows={(r["arm"],r["id"]):r for r in csv.DictReader(f)}
out=[]
for arm in ("paired","memory"):
    folder=root/arm
    db=sqlite3.connect((folder/"cache/citationscope.sqlite3").resolve().as_uri()+"?mode=ro",uri=True)
    calls=[json.loads(r[0]) for r in db.execute("select payload from events where kind='llm'")]
    print(arm,len(calls),len({r["digest"] for r in calls}),Counter(r["result"] for r in calls))
    db.close()
    for path in sorted((folder/"results").glob("*.json")):
        q=read(path)
        row=rows["98"+arm,path.stem]
        votes=read(root/"assessment"/"votes"/(row["key"]+".json"))
        actions=[(t["action"],str(t["query"]).lower().strip()) for t in q["trace"] if t["action"] in ("page","search")]
        multi=sum(len({str(e["page"]) for e in f["evidence"]})>1 and all(votes[digest(f)[:16]][:3]) for f in q["facts"])
        out.append(dict(arm=arm,id=path.stem,H=int(row["H"]),cross_page_strict=multi,
            read=len(actions),repeated=len(actions)-len(set(actions)),
            empty=sum(not t["visible"] for t in q["trace"]),limit=int(len(q["trace"])==8),
            no_facts=int(not q["facts"]),initial_lost=int(not set(q["trace"][0]["visible"])<=set(q["trace"][-1]["visible"]))))
    part=[r for r in out if r["arm"]==arm]
    print({k:sum(r[k] for r in part) for k in list(part[0])[2:]})
    print("cross_page_papers",sum(bool(r["cross_page_strict"]) for r in part))
assert len(out)==120
print(Counter((a["H"],b["H"]) for a,b in zip(out[:60],out[60:])))
with (root/"memory_diagnostics.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=out[0])
    w.writeheader()
    w.writerows(out)
