"""Compare frozen, same-target same-PDF relations and verify primary outputs."""
import hashlib
from collections import Counter
from pathlib import Path
from citationscope.v7 import read, save, write_csv, Store, lines, digest
from audit_v73 import audit

import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--v81",action="store_true")
parser.add_argument("--v83",action="store_true")
parser.add_argument("--v82",action="store_true")
parser.add_argument("--v86",action="store_true")
options=parser.parse_args()
options.v82=options.v82 or options.v83
p=Path("outputs/v86-main-01" if options.v86 else "outputs/v83-main-01" if options.v83 else "outputs/v82-main-01" if options.v82 else "outputs/v81-main-01" if options.v81 else "outputs/v8-main-01")
assert digest(read(p/"selection.json"))==read(p/"offline-evaluation.json")["selection"]
for f,h in read(p/"freeze.json").items():
    assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
rows,summary=audit(p)
write_csv(p/"utilization.csv",rows)
rs=list(map(read,(p/"relations").glob("*.json")))
def key(r):
    return r["key"],r["evidence"]["document"]["sha256"]
current={key(r):r for r in rs if r.get("evidence")}
old=p.parent/("v83-main-01" if options.v86 else "v82-main-01" if options.v83 else "v81-main-01" if options.v82 else "v8-main-01" if options.v81 else "v73-main-01")
pairs=[]
for name,h in read(old/"freeze.json").items():
    path=old/name
    if path.parent.name!="relations":
        continue
    assert hashlib.sha256(path.read_bytes()).hexdigest()==h
    a=read(path)
    if not a.get("evidence") or key(a) not in current:
        continue
    b=current[key(a)]
    pairs.append(dict(target=a["key"],title=a["title"],old=a["id"],new=b["id"],
        old_stop=a["stop"],new_stop=b["stop"],old_B=a["B"],new_B=b["B"],
        old_steps=len(a["steps"]),new_steps=len(b["steps"]),old_claims=len(a["claims"]),new_claims=len(b["claims"])))
write_csv(p/"same_pdf.csv",pairs)
summary["paired"]={k:sum(r[k] for r in pairs) for k in ("old_B","new_B","old_steps","new_steps")}
summary["paired"].update(n=len(pairs),old_finished=sum(r["old_stop"]=="FINISHED" for r in pairs),
                        new_finished=sum(r["new_stop"]=="FINISHED" for r in pairs))
requests=lines(p/"requests.jsonl")
usage=lines(p/"usage.jsonl")
by_id={x["n"]:x for x in requests}
summary.update(cost=Counter(q["kind"] for q in requests),tokens=sum(q["usage"]["total_tokens"] for q in usage),
               tokens_by_stage=Counter(),calls=Counter(q["tag"].split("/")[-1] for q in requests if q["kind"]=="model"))
for q in usage:
    summary["tokens_by_stage"][by_id[q["n"]]["tag"].split("/")[-1]]+=q["usage"]["total_tokens"]
summary["rejections"]=Counter(e for r in rows for e in r["rejected"])
summary["stops"]=Counter(r["stop"] for r in rs)
summary["targets"]={}
doc=["# 单轮调查轨迹",""]
for k in read(p/"selection.json")["targets"]:
    selected=[r for r in rs if r["key"]==k]
    summary["targets"][k]=dict(n=len(selected),B=sum(r["B"] for r in selected),
        independent_B=sum(r["B"] and r["independent"] for r in selected),
        A=sum(r["A"] for r in selected),accepted=sum(bool(r["claims"]) for r in selected),
        stops=Counter(r["stop"] for r in selected))
    for i,x in enumerate(read(p/(k+"-ranked.json"))[:len(selected)],1):
        r=next(r for r in selected if r["id"]==x["id"])
        doc.extend([f"## {k} · {i} · {r['id']} · {r['title']}","",f"{r['stop']} · B {r['B']} · {r['status']}",
                    "",x["lead"]["why"],""])
        for j,s in enumerate(r["steps"],1):
            doc.append(f"- {j}. {s.get('where') or s['action']} · {s.get('question','')} · {s['errors']}")
        for q in r["claims"]:
            doc.extend(["",f"{q['kind']} · p.{q['page']} · {q['statement']}","","> "+q["proof"]])
        doc.append("")
(p/"chains.md").write_text("\n".join(doc),"utf8")
save(p/"audit.json",summary)
print(summary)
