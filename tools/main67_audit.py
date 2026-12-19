"""Read-only comparison of the archived main studies. No network or model calls."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from citationscope.models import Paper, same_paper
from citationscope.v6_audit import read, save, write_csv

names={"H5":"kaiyu-deepseek-h5","V5":"kaiyu-v5-top5-all-20261217","V6.7":"kaiyu-v67-main-3"}
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--v68",action="store_true",help="Compare V6.8 against the archived H5, V5 and V6.7 runs")
if parser.parse_args().v68:
    names["V6.8"]="kaiyu-v68-main-3"
current=list(names)[-1]
root=Path("outputs")/names[current]
out=root/"comparison"
out.mkdir(exist_ok=True)
def lines(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines() if line.strip()]

def load(name):
    p=Path("outputs")/name
    ev=read(p/"evidence.json")
    strict=defaultdict(list)
    for x in read(p/"high_value_evidence.json"):
        if x["evidence_type"]=="SUBSTANTIVE_POSITIVE_IMPACT":
            strict[x["evidence_id"]].append(x)
    check=read(p/"validation.json")
    assert check["valid"] and check["checked_evidence"]==len(ev)
    for x in ev:
        x["t"]=Paper.model_validate(x["target"])
        x["c"]=Paper.model_validate(x["citing"])
        x["cases"]=strict.get(x["evidence_id"],[])
    return ev, read(p/"coverage.json"),[Paper.model_validate(x["paper"]) for x in read(p/"representatives.json")]

def metrics(rows):
    return dict(attempted=len(rows),pdf=sum(bool(x["document"]) for x in rows),
                located=sum(bool(x["excerpts"]) for x in rows),
                verified=sum(x["status"]=="VERIFIED" for x in rows),
                substantive=sum(any(k not in ("背景引用","无法判断") for k in x["labels"]) for x in rows),
                high_relations=sum(bool(x["cases"]) for x in rows),
                high_spans=sum(len(x["cases"]) for x in rows))

def matches(a,b):
    return same_paper(a["t"],b["t"]) and same_paper(a["c"],b["c"])

datasets={k:load(v) for k,v in names.items()}
new,counts,targets=datasets[current]
cohorts=read(root/"citation_search.json")
pilot={x["key"]:x["probes"] for x in read(root/"pilot.json")} if (root/"pilot.json").exists() else {}
sample={x["evidence_id"]:x for x in lines(root/"candidates.jsonl")}
def contains(rows,c):
    return any(same_paper(c,Paper.model_validate(row["paper"])) for row in rows)
for x in new:
    row=sample[x["evidence_id"]]
    x["source"]="active" if row["sample_reason"].startswith("主动检索") else "graph"
    x["pilot"]=any(z["paper"]==x["c"].title for z in pilot.get(x["t"].key,[]))
traces={r["evidence_id"]:r for r in lines(root/"research_traces.jsonl")}
summary={}
by_target=[]
pairs=[]
missed=[]
for version,(rows,coverage,works) in datasets.items():
    summary[version]=dict(**metrics(rows),candidates=coverage["candidates"],stages=coverage["stages"],
                          high=coverage["high_value"],people=coverage["important_people_verified"],
                          teams=coverage["important_teams_verified"])
    for t in works:
        by_target.append(dict(version=version,title=t.title,**metrics([x for x in rows if same_paper(x["t"],t)])))
    if version==current:
        continue
    shared=[x for x in rows if any(same_paper(x["t"],t) for t in targets)]
    overlap=[]
    for old in shared:
        hits=[x for x in new if matches(old,x)]
        if len(hits)==1:
            x=hits[0]
            overlap.append((old,x))
            pairs.append(dict(version=version,title=x["c"].title,target=x["t"].title,prior_id=old["evidence_id"],
                              current_id=x["evidence_id"],prior_stage=old["stage"],current_stage=x["stage"],
                              prior_labels=old["labels"],current_labels=x["labels"],
                              old_high=bool(old["cases"]),new_high=bool(x["cases"]),
                              same_pdf=bool(x["document"] and old["document"] and
                                            x["document"]["sha256"]==old["document"]["sha256"])))
        if old["cases"]:
            cohort=cohorts[next(t.key for t in targets if same_paper(t,old["t"]))]
            seen=contains(cohort["pool"]+cohort["active_retrieval_leads"],old["c"])
            state=("outside_sample" if not hits else "ambiguous_match" if len(hits)>1 else
                   "retained" if hits[0]["cases"] else hits[0]["stage"])
            selected=contains(cohort["sample"],old["c"])
            if not hits:
                state="unconfirmed_lead" if selected else "not_selected" if seen else "not_retrieved"
            missed.append(dict(version=version,target=old["t"].title,title=old["c"].title,
                prior_id=old["evidence_id"],prior_labels=old["labels"],state=state,retrieved=seen,offered=contains(cohort["active_retrieval_leads"][:120],old["c"]) if current=="V6.8" else None,selected=selected,
                current_id=hits[0]["evidence_id"] if len(hits)==1 else "",
                current_labels=hits[0]["labels"] if len(hits)==1 else [],old_quote=old["cases"][0]["evidence_span"]))
    identical=[(x,y) for x,y in overlap if x["document"] and y["document"] and x["document"]["sha256"]==y["document"]["sha256"]]
    summary[version].update(same_pdf_old=metrics([x for x,y in identical]),same_pdf_new=metrics([y for x,y in identical]),
                            shared_targets=metrics(shared),paired_old=metrics([x for x,y in overlap]),
                            paired_new=metrics([y for x,y in overlap]),
                            high_outcomes=Counter(x["state"] for x in missed if x["version"]==version))
for label in ("V6.7","V6.8"):
    if label not in names:
        continue
    folder=Path("outputs")/names[label]
    records={x["evidence_id"]:x for x in lines(folder/"research_traces.jsonl")}
    cases=datasets[label][0]
    summary[label]["investigation"]=dict(
        stop=Counter(x["stop"] for x in records.values()),
        initial=Counter(x["initial"] or "located" for x in records.values()),
        finalized_high=sum(bool(x["cases"]) and records[x["evidence_id"]]["stop"]=="FINISHED" for x in cases),
        errors=Counter(err for x in records.values() for step in x["steps"] for err in step.get("errors",[])),
        version_match=sum((x.get("reference") or {}).get("method","").startswith("version:") for x in cases),
        claims=Counter(x["kind"] for x in lines(folder/"impact_claims.jsonl")))
summary["sources"]={k:metrics([x for x in new if x["source"]==k]) for k in ["graph","active"]}
summary["pilot_overlap"]=metrics([x for x in new if x["pilot"]])
details=[]
for x in new:
    r=traces.get(x["evidence_id"],{})
    claims=r.get("claims",[])
    details.append(dict(id=x["evidence_id"],target=x["t"].title,citing=x["c"].title,stage=x["stage"],
        overlap=x["author_overlap"],status=x["status"],labels=x["labels"],high=len(x["cases"]),
        agent_stop=r.get("stop"),steps=len(r.get("steps",[])),claims=[q["kind"] for q in claims],
        source=x["source"],pilot=x["pilot"],reason=x["reason"],proofs=[q.get("proof") for q in claims],
        strict_quotes=[q["evidence_span"] for q in x["cases"]],url=x["document"]["url"] if x["document"] else ""))
for e in lines(root/"events.jsonl"):
    if e["event"]=="active_lead_outcome" and not e["confirmed"]:
        key=e["evidence_id"]
        row=sample[key]
        r=traces[key]
        details.append(dict(id=key,target=row["target"]["title"],citing=row["paper"]["title"],
                            stage=e["stage"],status="unconfirmed_lead",source="active",
                            agent_stop=r["stop"],steps=len(r["steps"]),reason=r["initial"]))
assert len(details)==len(sample)==len(traces)
summary["scheduled"]=dict(total=len(details),stop=Counter(x["agent_stop"] for x in details),
                          stages=Counter(x["stage"] for x in details),source=Counter(x["source"] for x in details))
write_csv(out/"by_work.csv",by_target)
write_csv(out/"matched_relations.csv",pairs)
write_csv(out/"historical_high.csv",missed)
write_csv(out/"main_relations.csv",details)
save(out/"summary.json",summary)
print(json.dumps(summary,ensure_ascii=False,indent=2))
