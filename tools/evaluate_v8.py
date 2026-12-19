"""Offline coverage only. No import from the live investigator into past outputs."""
import csv
import hashlib
from collections import Counter
from pathlib import Path
from citationscope.v7 import read,write_csv,save,digest,Paper,same_paper,lines
from citationscope.v7_report import evaluate
from v7_reference_audit import norm

import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--v81",action="store_true")
parser.add_argument("--reference",type=Path)
parser.add_argument("--v83",action="store_true")
parser.add_argument("--v82",action="store_true")
parser.add_argument("--coverage-only",action="store_true")
parser.add_argument("--v84",action="store_true")
parser.add_argument("--v85",action="store_true")
parser.add_argument("--v86",action="store_true")
options=parser.parse_args()
options.v85=options.v85 or options.v86
options.v84=options.v84 or options.v85
options.v83=options.v83 or options.v84
options.v82=options.v82 or options.v83
root=Path("outputs/v86-main-01" if options.v86 else "outputs/v85-select-01" if options.v85 else "outputs/v84-select-01" if options.v84 else "outputs/v83-main-01" if options.v83 else "outputs/v82-main-01" if options.v82 else "outputs/v81-main-01" if options.v81 else "outputs/v8-main-01")
sel=read(root/"selection.json")
cfg=sel["config"]
keys=sel["targets"]
current={}
for key,freeze in keys.items():
    d=read(root/(key+"-snapshot.json"))
    rows=read(root/(key+"-ranked.json"))
    assert digest(rows)==freeze["ranking"] and digest(d)==freeze["snapshot"]
    current[key]=(d,rows)
relations={}
for f in ([] if options.coverage_only else (root/"relations").glob("*.json")):
    r=read(f)
    evaluate(r)
    relations[r["key"],r["id"]]=r

refs=[]
for label,folder in [("V7","v7-main-01"),("V7.1","v71-main-01"),("V7.2","v72-main-01"),("V7.3","v73-main-01")]+([("V8.0","v8-main-01")] if options.v81 or options.v82 else [])+([("V8.1","v81-main-01")] if options.v82 else [])+([("V8.2","v82-main-01")] if options.v83 else [])+([("V8.3","v83-main-01")] if options.v84 else []):
    old=root.parent/folder
    for file,h in read(old/"freeze.json").items():
        path=old/file
        if path.parent.name!="relations":
            continue
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h
        r=read(path)
        if r["B"] and r["key"] in keys:
            refs.append((label,r["key"],r["title"],Paper.model_validate(r["evidence"]["citing"])))
for label,folder in [("H5","kaiyu-deepseek-h5"),("V6.7","kaiyu-v67-main-3"),("V6.8","kaiyu-v68-main-3")]:
    old=root.parent/folder
    valid={x["evidence_id"] for x in read(old/"high_value_evidence.json")
           if x["evidence_type"]=="SUBSTANTIVE_POSITIVE_IMPACT"}
    for x in read(old/"evidence.json"):
        if x["evidence_id"] in valid:
            for key,(d,_) in current.items():
                if same_paper(Paper.model_validate(x["target"]),Paper.model_validate(d["target"])):
                    refs.append((label,key,x["citing"]["title"],Paper.model_validate(x["citing"])))
with (root.parent/"v73-main-01"/"named_references.csv").open(encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["target"] in keys:
            refs.append(("External",row["target"],row["title"],None))
if options.reference:
    import re
    original=options.reference.read_text("utf-8-sig")
    external=[]
    for section in re.split(r"(?m)^### P\d+ — ",original)[1:]:
        key=section.splitlines()[0].strip()
        if key in keys:
            external.extend(("External",key,title.strip(),None) for title in
                re.findall(r"(?m)^#### E\d+ — ([^（\n]+)",section))
    assert external
    refs=[r for r in refs if r[0]!="External"]+external
out=[]
for label,k,title,paper in refs:
    d,rows=current[k]
    hits=[x for x in d["pool"] if (same_paper(paper,Paper.model_validate(x["paper"])) if paper
                                   else norm(title)==norm(x["paper"]["title"]))]
    ident=hits[0]["id"] if len(hits)==1 else ""
    rank=next((n for n,x in enumerate(rows,1) if x["id"]==ident),None)
    rel=relations.get((k,ident),{})
    out.append(dict(prior=label,target=k,title=title,source_hits=len(hits),id=ident,rank=("outside" if options.v82 and rank and rank>cfg["investigate"] else rank),
        bound=bool(rank and rows[rank-1]["spans"]),selected=ident in keys[k]["selected"],
        positive=rel.get("B"),stop=rel.get("stop")))
summary=[]
for label in dict.fromkeys(x["prior"] for x in out):
    subset=[x for x in out if x["prior"]==label]
    summary.append(dict(reference=label,total=len(subset),retrieved=sum(bool(x["id"]) for x in subset),
        screened=sum(bool(x["rank"]) for x in subset),bound=sum(x["bound"] for x in subset),
        **{f"top{n}":sum(bool(isinstance(x["rank"],int) and x["rank"]<=n) for x in subset) for n in cfg["cutoffs"]},
        recovered=sum(bool(x["positive"]) for x in subset) if relations else ""))
    print(summary[-1])
stage="final" if relations else "coverage"
write_csv(root/(stage+".csv"),summary)
write_csv(root/(stage+"-detail.csv"),out)
if not relations:
    save(root/"offline-evaluation.json",dict(selection=digest(sel),summary=summary))
else:
    assert set(relations)=={(k,i) for k in keys for i in keys[k]["selected"]}
    details=[]
    for key,(d,rows) in current.items():
        for n,x in enumerate(rows[:cfg["investigate"]],1):
            r=relations[key,x["id"]]
            details.append(dict(key=key,rank=n,id=r["id"],title=r["title"],route=x["lead"]["route"],
                reason=x["lead"]["why"],stop=r["stop"],steps=len(r["steps"]),accepted=len(r["claims"]),
                B=r["B"],A=r["A"],independence=r["status"],claims=[q["kind"] for q in r["claims"]],
                issues=r["steps"][-1]["errors"] if r["steps"] else r["issues"],
                quotes=[q["evidence_span"] for q in r["cases"]],file="relations/"+r["fp"]+".json"))
    write_csv(root/"investigation.csv",details)
    print(Counter(r["stop"] for r in details))
    save(root/"freeze.json",{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
        for f in [root/"selection.json",root/"manifest.json",*root.glob("*-ranked.json"),*root.glob("*-snapshot.json"),
                  *(root/"relations").glob("*.json")]})
