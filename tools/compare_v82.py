"""Post-freeze comparison. No discovery or inference."""
import hashlib
from collections import Counter
from pathlib import Path
from citationscope import v64,v81,v82
from citationscope.v7 import read,write_csv,save,edge_for
from citationscope.v61 import Fact

import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--v83",action="store_true")
v83=parser.parse_args().v83
dest=Path("outputs/v83-main-01" if v83 else "outputs/v82-main-01")


def load(root):
    freeze=read(root/"freeze.json")
    result={}
    for name,h in freeze.items():
        f=root/name
        if f.parent.name!="relations":
            continue
        assert hashlib.sha256(f.read_bytes()).hexdigest()==h
        r=read(f)
        if r.get("evidence"):
            key=r["key"],r["evidence"]["document"]["sha256"]
            assert key not in result
            result[key]=r
    return result


def errors(r):
    return Counter(issue for s in r["steps"] for item in s.get("receipt",[])
                   if item["status"]=="rejected" for issue in item["issues"])


new=load(dest)
pairs=[]
report={}
baselines=[("V8.0","v8-main-01"),("V8.1","v81-main-01")]
if v83:
    baselines.append(("V8.2","v82-main-01"))
for label,path in baselines:
    old=load(dest.parent/path)
    shared=sorted(old.keys() & new.keys())
    stats=[]
    for side in [old,new]:
        rows=[side[k] for k in shared]
        stats.append(dict(n=len(rows),finished=sum(x["stop"]=="FINISHED" for x in rows),
            steps=sum(len(x["steps"]) for x in rows),B=sum(x["B"] for x in rows),
            A=sum(x["A"] for x in rows),accepted=sum(bool(x["claims"]) for x in rows),
            rejected=sum((errors(x) for x in rows),Counter())))
    report[label]=stats
    for k in shared:
        a,b=old[k],new[k]
        pairs.append(dict(prior=label,key=k[0],sha256=k[1],title=a["title"],old_id=a["id"],new_id=b["id"],
            old_B=a["B"],new_B=b["B"],old_A=a["A"],new_A=b["A"],old_stop=a["stop"],new_stop=b["stop"],
            old_steps=len(a["steps"]),new_steps=len(b["steps"]),old_errors=errors(a),new_errors=errors(b)))
write_csv(dest/"paired.csv",pairs)
save(dest/"paired.json",report)

if v83:
    for key,selection in read(dest/"selection.json")["targets"].items():
        assert read(dest/(key+"-global.json"))["ids"][:len(selection["selected"])]==selection["selected"]
    outcomes=[]
    for r in new.values():
        linked=[q for q in r["claims"] if q["roles"].get("outcome")]
        outcomes.append(dict(key=r["key"],id=r["id"],title=r["title"],steps=len(r["steps"]),
            stop=r["stop"],B=r["B"],linked=[q["kind"] for q in linked],
            adjacent_actions=[q["kind"] for q in linked if q["roles"].get("fields",{}).get("action")],
            reopen=sum("initial_finish" in s for s in r["steps"]),
            rejected=errors(r),last_errors=r["steps"][-1]["errors"] if r["steps"] else []))
    write_csv(dest/"decisions.csv",outcomes)
    raise SystemExit(0)

# Isolate the narrow extra check on actual accepted facts without re-running the investigator.
recovered=[]
for key in read(dest/"selection.json")["targets"]:
    d=read(dest/(key+"-snapshot.json"))
    for x in read(dest/(key+"-ranked.json"))[:20]:
        edge=edge_for(d,x)
        r=new[key,x["doc"]["sha256"]]
        for c in r["claims"]:
            if c["kind"] not in {"METHOD_ADOPTION","METHOD_EXTENSION"}:
                continue
            f=Fact.model_validate({k:c[k] for k in Fact.model_fields if k in c})
            row=c["evidence_fragments"][0]
            problem=v81.semantic(f,row,edge,v64.support(f,row,edge))
            if problem and not v82.inheritance(f,row,edge,problem):
                recovered.append(dict(key=key,id=r["id"],title=r["title"],kind=f.kind,
                                      old_issue=problem,source=row["text"],modification=f.modification))
save(dest/"semantic_replay.json",recovered)
print("Additional supported claims",[(q["key"],q["id"],q["kind"]) for q in recovered])
