"""Compare two frozen experiments on overlapping targets only. No inference or HTTP."""
import csv
import hashlib
from pathlib import Path
from collections import Counter
from citationscope.v7 import read,save,write_csv,lines,Paper,same_paper
from citationscope.v7_report import evaluate

old=Path("outputs/v7-main-01")
new=Path("outputs/v71-main-01")
keys={x["key"] for x in read(Path("configs/v71.json"))}
totals={}
groups=[]
rows={}
for p in [old,new]:
    for k,h in read(p/"freeze.json").items():
        assert hashlib.sha256((p/k).read_bytes()).hexdigest()==h
    label="V7" if p==old else "V7.1"
    table=[x for x in read(p/"metrics.json")["groups"] if x["key"] in keys]
    for method in ("M0","M1","M2","Fixed","Adaptive"):
        g=[x for x in table if x["method"]==method]
        assert len(g)==len(keys)
        groups.append(dict(version=label,method=method,**{k:sum(x[k] for x in g) for k in (
            "launched","pdf","located","accepted","finished","B","A","independent_B","resource","logical_model","new_B")}))
    pool={}
    for key in keys:
        d=read(p/(key+"-preview.json"))
        for x in d["pool"]:
            pool[key,x["id"]]=x
    r=[x for x in (read(f) for f in (p/"relations").glob("*.json")) if x["key"] in keys]
    for x in r:
        evaluate(x)
        item=pool.get((x["key"],x["id"]))
        x["paper"]=Paper.model_validate(x["evidence"]["citing"] if x.get("evidence") else item["paper"])
        x["source"]="graph" if item and not item["sources"][0].endswith("lead") else "search"
    rows[label]=r
    totals[label]=dict(unique=len(r),pdf=sum("evidence" in x for x in r),
        visible=sum(x.get("visible") is True for x in r),accepted=sum(bool(x["claims"]) for x in r),
        preview_located=sum(bool(x.get("spans")) for x in pool.values()),
        stops=Counter(x["stop"] for x in r),stages=Counter(x["stage"] for x in r),
        claims=Counter(c["kind"] for x in r for c in x["claims"]),B=sum(x["B"] for x in r),
        A=sum(x["A"] for x in r),independence=Counter(x["status"] for x in r),
        source=Counter(x["source"] for x in r),source_B=Counter(x["source"] for x in r if x["B"]),
        calls=sum(x["cost"].get("model",0) for x in r),
        source_requests=Counter(q["kind"] for q in lines(p/"requests.jsonl") if q["tag"].split("/")[0] in keys))
pairs=[]
for a in rows["V7"]:
    hits=[b for b in rows["V7.1"] if a["key"]==b["key"] and same_paper(a["paper"],b["paper"])]
    if len(hits)==1:
        b=hits[0]
        pairs.append(dict(target=a["key"],work=a["title"],old_id=a["id"],new_id=b["id"],
             same_pdf=bool(a.get("evidence") and b.get("evidence") and
                  a["evidence"]["document"]["sha256"]==b["evidence"]["document"]["sha256"]),
             old_stop=a["stop"],new_stop=b["stop"],old_B=a["B"],new_B=b["B"],
             old_kinds=[q["kind"] for q in a["claims"]],new_kinds=[q["kind"] for q in b["claims"]]))
write_csv(new/"paired_groups.csv",groups)
write_csv(new/"paired_documents.csv",pairs)
save(new/"versus_v7.json",totals)
print(totals)
print("matched",len(pairs),"identical",sum(x["same_pdf"] for x in pairs))
