"""Only compare frozen outputs. No retrieval or model calls."""
from collections import Counter
import hashlib
from pathlib import Path
from citationscope.v7 import Paper, same_paper, read, write_csv, lines, save
from citationscope.v7_report import evaluate


def load(root, keys):
    hashes=read(root/"freeze.json")
    for file,sha in hashes.items():
        if hashlib.sha256((root/file).read_bytes()).hexdigest()!=sha:
            raise ValueError(file)
    records={}
    for key in keys:
        preview=read(root/f"{key}-preview.json")
        pool={x["id"]:x["paper"] for x in preview["pool"]}
        for path in (root/"relations").glob("*.json"):
            r=read(path)
            if r["key"]!=key:
                continue
            assert str(path.relative_to(root)) in hashes
            evaluate(r)
            ev=r.get("evidence",{})
            r["paper"]=Paper.model_validate(ev.get("citing") or pool[r["id"]])
            r["pdf"]=ev.get("document",{}).get("sha256")
            r["methods"]=[]
            records[path.stem]=r
    for key in keys:
        for m in ("M0","M1","M2","Fixed","Adaptive"):
            b=read(root/f"{key}-{m}.json")
            assert not b["pending"]
            for fp in b["initial"]+b["read"]:
                records[fp]["methods"].append(m)
    return list(records.values())


def main(version="V7.2"):
    keys=[t["key"] for t in read(Path("configs/v71.json"))]
    baseline=Path("outputs/v72-main-01")
    dest=baseline if version=="V7.2" else Path("outputs/v73-main-01")
    data={}
    totals={}
    groups=[]
    runs={"V7":Path("outputs/v7-main-01"),"V7.1":Path("outputs/v71-main-01"),"V7.2":baseline,version:dest}
    for label,root in runs.items():
        rs=data[label]=load(root,keys)
        totals[label]=dict(unique=len(rs),pdf=sum(bool(r["pdf"]) for r in rs),
            located=sum(bool(r.get("evidence",{}).get("excerpts")) for r in rs),
            accepted=sum(bool(r["claims"]) for r in rs),stops=Counter(r["stop"] for r in rs),
            B=sum(r["B"] for r in rs),A=sum(r["A"] for r in rs),
            independent_B=sum(r["B"] and r["independent"] for r in rs),
            claims=Counter(c["kind"] for r in rs for c in r["claims"]),
            linked=sum(bool(c.get("roles",{}).get("fields",{}).get("action")) for r in rs for c in r["claims"]),
            rejected=Counter(e for r in rs for s in r["steps"] for x in s.get("receipt",[])
                             if x["status"]=="rejected" for e in x["issues"]))
        table=read(root/"metrics.json")["groups"]
        for m in ("M0","M1","M2","Fixed","Adaptive"):
            g=[a for a in table if a["key"] in keys and a["method"]==m]
            assert len(g)==len(keys)
            groups.append(dict(version=label,method=m,**{k:sum(a[k] for a in g) for k in (
                "launched","pdf","located","accepted","finished","B","A","independent_B","resource","logical_model","new_B")}))
    pairs=[]
    for label in list(runs)[:-1]:
        for a in data[label]:
            hits=[b for b in data[version] if a["key"]==b["key"] and same_paper(a["paper"],b["paper"])]
            b=hits[0] if len(hits)==1 else {}
            pairs.append(dict(prior=label,key=a["key"],title=a["title"],old=a["id"],current=b.get("id"),
                same_pdf=bool(a["pdf"] and b.get("pdf")==a["pdf"]),old_B=a["B"],current_B=b.get("B"),
                old_stop=a["stop"],current_stop=b.get("stop"),old_methods=a["methods"],current_methods=b.get("methods"),
                old_kinds=[c["kind"] for c in a["claims"]],current_kinds=[c["kind"] for c in b.get("claims",[])]))
    write_csv(dest/"paired_documents.csv",pairs)
    write_csv(dest/"paired_groups.csv",groups)
    usage=lines(dest/"usage.jsonl")
    save(dest/"comparison.json",dict(totals=totals,model=Counter(x["model"] for x in usage),
         tokens=sum(x["usage"]["total_tokens"] for x in usage)))
    for label in list(runs)[:-1]:
        matched=[x for x in pairs if x["prior"]==label and x["same_pdf"]]
        print(label,len(matched),[(k,sum(x[k] for x in matched)) for k in ("old_B","current_B")])


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--version",choices=["V7.2","V7.3"],default="V7.2")
    main(parser.parse_args().version)
