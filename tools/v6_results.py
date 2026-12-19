"""Offline recomputation; no Model, no external requests. Run from repository root."""
from collections import Counter
from statistics import median
from citationscope.v6_pair import ROOT, BRANCHES, read, save, costs, Citation
from citationscope.v6_audit import V, write_csv
from citationscope.models import Paper, Evidence, Status, Document
from citationscope.entities import reconcile, independence
from citationscope.claims import findings
from citationscope.research_state import DocumentIndex
from citationscope.high_value import collect_high_value
from citationscope.v6 import digest

def lead_audit():
    outputs = read(V/'research_evaluation.json')['active_lead_outcomes']
    matched={(x["target"],x["paper"]):x for x in outputs}
    logs=[]
    for target,group in read(V/'citation_search.json').items():
        frozen={Paper.model_validate(x['paper']).key for x in group["sample"]}
        for lead in group["active_retrieval_leads"]:
            p=Paper.model_validate(lead["paper"])
            r=matched.get((target,p.key),{})
            logs.append(dict(target=target,index=lead["index"],paper=p.key,overlap=lead["overlaps_graph"],
                             frozen=p.key in frozen,outcome=r.get("stage","unknown"),
                             id=r.get("evidence_id","unknown"),exclusion="unknown" if p.key not in frozen else ""))
    write_csv(ROOT/"lead_audit.csv",logs)
    return Counter((x["overlap"],x["frozen"],x["outcome"]) for x in logs)


def repeats(result,trace):
    """Only count observed proposal failures. Cannot infer missing raw outputs."""
    record=result["record"]
    pairs=[]
    if result["branch"]=="V6":
        for step in record["steps"]:
            pairs.append([(q,errs) for q,errs in zip(step.get("proposals",[]),step.get("reviews",[]))])
    else:
        turns=[x["output"] for x in trace if x["prompt"]=="relation_research" and x["result"]=="parsed"]
        for step,reply in zip(record["steps"],turns):
            proposed=reply.get("claims",[])
            errs=step.get("review",[])
            if not isinstance(proposed,list) or not proposed or not errs:
                continue
            # Do not multiply batch-level errors by every fact.
            pairs.append([(q,[e.get("code","")+":"+str(e.get("field","")) for e in errs
                              if isinstance(e,dict) and (len(proposed)==1 or e.get("id") and
                                                       e.get("id")==q.get("anchor_id"))])
                          for q in proposed if isinstance(q,dict)])
    seen=set()
    repeated=[]
    for batch in pairs:
        current=set()
        for q,errors in batch:
            if not isinstance(q,dict):
                continue
            ids=q.get("evidence",q.get("supporting_evidence_ids",[]))
            if not isinstance(ids,list):
                continue
            spans=sorted(str(record.get("evidence_map",{}).get(str(k),{}).get("evidence_id",k)) for k in ids)
            if not spans and q.get("anchor_id"):
                spans=[q["anchor_id"]]
            for err in errors:
                if err.startswith("blocked:"):
                    continue
                key=digest([result["id"],record["pdf"],q.get("kind"),q.get("object",""),spans,err])
                if key in seen:
                    repeated.append(key)
                current.add(key)
        seen.update(current)
    return len(set(repeated))


def total(items,field):
    return sum(x[field] for x in items) if all(isinstance(x[field],(int,float)) for x in items) else "unknown"


def project(raw, snap):
    r=raw["record"]
    edge=Citation.model_validate(snap["edge"])
    # Re-run identical high-value gate on compatible findings, without inventing identity.
    from citationscope.research_runtime import find_location
    from citationscope.fulltext import Block
    loc=find_location([Block(**b) for b in snap["blocks"]],edge)
    facts=[q for q in r["claims"] if q.get("verification_status")=="VERIFIED"]
    document=Document.model_validate(snap["document"])
    projected=findings({q["claim_id"]:q for q in facts},DocumentIndex(document,[],loc))
    e=Evidence(evidence_id=raw["id"],target=edge.target,citing=edge.paper,
               relations=edge.relations,document=document,
               excerpts=loc.excerpts,reference=loc.reference,reason=r["reason"],
               findings=projected,
               status=Status.VERIFIED if facts and loc.reference else Status.NEEDS_REVIEW)
    return e,facts,collect_high_value({raw["id"]:e},[])


def summarize():
    manifest=read(ROOT/"manifest.json")
    ledger=costs(ROOT)
    prior=read(ROOT/"preflight400/ledger.json") if (ROOT/"preflight400/ledger.json").exists() else []
    live=[x for x in ledger if x not in prior]
    results=[]
    claims=[]
    evidence={}
    for sample in manifest["samples"]:
        i=sample["id"]
        snap=read(ROOT/"inputs"/(i+".json"))
        for branch in BRANCHES:
            arm=branch+"/"+i
            folder=ROOT/arm
            if not (folder/"result.json").exists():
                continue
            trace=read(folder/"trace.json")
            raw=read(folder/"result.json")
            assert raw["input"]==sample["input"]==digest(snap)
            r=raw["record"]
            ev,facts,cases=project(raw,snap)
            evidence[i]=ev
            assert {x.case_id for x in cases}=={x["case_id"] for x in raw["cases"]}
            calls=[x for x in live if x["arm"]==arm]
            decision=[x for x in trace if x["prompt"] in ("facts_v6","relation_research") and x.get("result")=="parsed"]
            errors=[x for x in trace if x.get("result")!="parsed"]
            unsupported=[s for s in r["steps"] if s.get("errors") or s.get("error") or s.get("review")]
            rel=independence(Citation.model_validate(snap["edge"]),{}).get("status","UNKNOWN")
            kinds={q["kind"] for q in facts}
            for q in facts:
                claims.append(dict(branch=branch,id=i,claim=q["claim_id"],kind=q["kind"],
                    scope=q.get("attribution_scope","unknown"),object=q.get("object") or "unknown",
                    role=q.get("role","unknown"),target=ev.target.title,statement=q.get("statement",q.get("reason","unknown")),
                    anchor=q["anchor_id"],page=q.get("page"),proof=q.get("proof"),
                    finding=q.get("finding_id","unknown"),strict=any(q.get("finding_id") in x.supporting_finding_ids for x in cases)))
            results.append(dict(id=i,branch=branch,located=bool(ev.excerpts),steps=len(r["steps"]),
                requests=len(calls),input_tokens=total(calls,"tokens_in"),output_tokens=total(calls,"tokens_out"),
                seconds=round(raw["elapsed"],2),cache=raw["cached"],stop=r["stop"],
                technical=r["stop"] in {"TOOL_FAILURE","MODEL_ERROR"},budget=r["stop"]=="LIMIT_REACHED",
                decision=bool(facts),substantive=bool(kinds-{"BACKGROUND_MENTION"}),only_unknown=not facts,
                valid_facts=len(facts),mapped=sum(bool(q.get("finding_id")) for q in facts),
                strict=bool(cases),resources=any(k.endswith("_REUSE") for k in kinds),
                joint=any(q.get("attribution_scope")=="joint" for q in facts),identity="unknown",independence=rel,
                invalid_turns=len(unsupported),failed_requests=len(errors),decisions_parsed=len(decision),
                repeated_invalid=bool(repeats(raw,trace)),kinds=";".join(sorted(kinds))))
    work,_=reconcile(evidence)
    for r in results:
        r["work"]=work[r["id"]]
    write_csv(ROOT/"paired_results.csv",results)
    write_csv(ROOT/"claims.csv",claims)
    save(ROOT/"ledger.json",ledger)
    summary=dict(planned=len(manifest["samples"]),missing=manifest["missing"],replacements=[],
                 all_requests=len(ledger),preflight=len(prior),lead_counts={str(k):v for k,v in lead_audit().items()})
    for branch in BRANCHES:
        rs=[r for r in results if r["branch"]==branch]
        if not rs:
            continue
        summary[branch]={k:total(rs,k) for k in ("located","decision","substantive","only_unknown","technical","budget",
             "requests","input_tokens","output_tokens","cache","steps","valid_facts","mapped","strict","resources",
             "joint","invalid_turns","failed_requests","repeated_invalid")}
        physical=[x for x in live if x["arm"].startswith(branch+"/")]
        summary[branch].update(n=len(rs),seconds=round(sum(r["seconds"] for r in rs),2),
             reported_input=sum(x["tokens_in"] or 0 for x in physical),
             reported_output=sum(x["tokens_out"] or 0 for x in physical),
             missing_usage=sum(x["tokens_in"] is None for x in physical),
             steps_exhausted=sum(r["steps"]==8 for r in rs),
             request_median=median(r["requests"] for r in rs),request_max=max(r["requests"] for r in rs),
             strict_works=len({r["work"] for r in rs if r["strict"]}),
             independence=Counter(r["independence"] for r in rs),
             kinds=Counter(q["kind"] for q in claims if q["branch"]==branch),
             stop=Counter(r["stop"] for r in rs))
    pairs={i:{r['branch']:r for r in results if r['id']==i} for i in work}
    summary["paired"]=sum(len(pair)==2 for pair in pairs.values())
    for key in ("decision","substantive","strict"):
        counts=dict.fromkeys(["both","V5-R","V6","neither"],0)
        for pair in pairs.values():
            if len(pair)==2:
                a,b=[pair[k][key] for k in BRANCHES]
                counts["both" if a and b else "V5-R" if a else "V6" if b else "neither"]+=1
        summary[key+"_matrix"]=counts
    save(ROOT/"metrics.json",summary)
    print(summary)


if __name__=="__main__":
    summarize()
