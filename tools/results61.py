"""Read-only metrics over final records; no model calls."""
import json
from collections import Counter
from statistics import median
from citationscope.v6_audit import read,save,write_csv
from citationscope.v6_pair import costs
from replay61 import OLD,ROOT
from pathlib import Path

m=read(ROOT/"manifest.json")
data=[]
changes=[]
metrics={}
logs={}
lines=[]
for version,folder in [('V6',OLD),('V6.1',ROOT)]:
    calls=[x for x in costs(folder) if x['arm'].startswith(version+'/')]
    ids=[s["id"] for s in m["samples"]]
    assert all(x["status"]!="reserved" for x in calls)
    counts=Counter()
    reasons=Counter()
    kinds=Counter()
    scopes=Counter()
    works=set()
    numbers=[]
    for i in ids:
        arm=folder/version/i
        raw=read(arm/'result.json')
        trace=read(arm/'trace.json')
        r=raw["record"]
        assert r["pdf"]==next(s["pdf"] for s in m["samples"] if s["id"]==i)
        requests=[x for x in calls if x["arm"]==version+'/'+i]
        assert len(requests)==len(trace)
        numbers.append(len(requests))
        counts['repair_calls']+=sum(bool(x.get('input',{}).get('repair')) for x in trace)
        counts['seconds']+=raw['elapsed']
        counts['located']+=bool(read(OLD/'inputs'/(i+'.json'))["anchors"])
        counts["judged"]+=bool(r["claims"])
        counts["unknown"]+=not r["claims"]
        counts["substantive"]+=any(q["kind"]!="BACKGROUND_MENTION" for q in r["claims"])
        counts["strict"]+=bool(raw["cases"])
        counts["extended"]+=bool(raw["cases"]) or any(q["kind"].endswith("_REUSE") or q["kind"]=="ACTUAL_USE" for q in r["claims"])
        works.update(x["citing_paper_id"] for x in raw["cases"])
        counts["facts"]+=len(r["claims"])
        counts["mapped"]+=len(raw["native"])
        counts["steps"]+=len(r["steps"])
        counts["with_errors"]+=sum(bool(s["errors"]) for s in r["steps"])
        counts["empty_finish"]+=r["stop"] in ("FINISHED","ABSTAIN","REJECTED") and not r["claims"]
        counts["stop_"+r["stop"]]+=1
        kinds.update(q["kind"] for q in r["claims"])
        scopes.update(q["attribution_scope"] for q in r["claims"])
        seen=set()
        actual=set()
        logs[i,version]=[]
        errors=[]
        added=[]
        for n,s in enumerate(r["steps"],1):
            action=s.get("actual")
            if version=="V6" and s.get("executed") and s.get("action")=="read":
                action=s["where"].split(":",1)
            if action:
                token=str(action).casefold()
                counts["repeat_calls"]+=token in actual
                actual.add(token)
            counts["unavailable"]+=not s["executed"]
            counts["proposals"]+=len(s.get('proposals',[]))
            facts=[]
            for pos,(q,e) in enumerate(zip(s.get("proposals",[]),s.get("reviews",[]))):
                if not isinstance(q,dict):
                    q={}
                det=s.get("details",[{}]*len(s["proposals"]))[pos]
                counts["normalized_ids"]+=sum(x['method']!='exact' for x in det.get('ids',[]))
                counts["repair_success"]+=pos in s.get("recovered",[])
                if e:
                    counts["rejected"]+=1
                    reasons[e[0]]+=1
                    errors.append(e[0])
                    key=(q.get("kind"),q.get("object"),tuple(sorted(map(str,q.get("evidence",[])))),e[0])
                    counts["repeat_rejected"]+=key in seen
                    seen.add(key)
                facts.append(str(q.get("kind"))+" "+str(q.get("evidence"))[:65]+" → "+(";".join(e) or "接纳"))
            delta=set(s.get("after",[]))-set(s["before"])
            added.append(len(delta))
            counts["late_added"]+=len(delta) if n>4 else 0
            logs[i,version].append([n,",".join(s["visible"]),s.get("action")+" "+str(s.get("where","")),action or "—",
                 s.get("question","")," / ".join(facts),"; ".join(s["errors"])[:300],
                 str(len(s["before"]))+"→"+str(len(s.get("after",s["before"]))),
                 s.get("progress"),str(s.get("unresolved","旧版无此字段"))[:240]])
        counts["relations_with_rejection"]+=bool(errors)
        data.append(dict(id=i,version=version,requests=len(requests),seconds=round(raw["elapsed"],2),stop=r["stop"],
            steps=len(r["steps"]),delta=added,proposals=sum(len(s.get("proposals",[])) for s in r["steps"]),
            rejected=len(errors),first_errors=errors,claims=len(r["claims"]),kinds=[q["kind"] for q in r["claims"]],strict=len(raw["cases"])))
        for q in r["claims"]:
            changes.append(dict(id=i,version=version,kind=q['kind'],page=q["page"],scope=q["attribution_scope"],
              anchor=q['anchor_id'],object=q.get('object') or '未单列',statement=q['statement'],proof=q['proof'],
              finding=q.get("finding_id","—"),strict=any(q.get("finding_id") in x["supporting_finding_ids"] for x in raw["cases"])))
    counts["strict_works"]=len(works)
    counts["seconds"]=round(counts["seconds"],2)
    metrics[version]=dict(**counts,kinds=kinds,scopes=scopes,reasons=reasons,requests=len(calls),
        median=median(numbers),maximum=max(numbers),wall_span=round(max(x['at']+x['elapsed'] for x in calls)-min(x['at'] for x in calls),2),
        tokens_in=sum(x["tokens_in"] or 0 for x in calls),tokens_out=sum(x["tokens_out"] or 0 for x in calls),
        missing_usage=sum(x["tokens_in"] is None for x in calls))
for q in changes:
    q["change"]="同锚点同类" if any(z["id"]==q["id"] and z["anchor"]==q["anchor"] and z["kind"]==q["kind"] and z["version"]!=q["version"] for z in changes) else ("旧有未复现" if q["version"]=="V6" else "新增或改类")
write_csv(ROOT/"paired_results.csv",data)
write_csv(ROOT/"claim_changes.csv",changes)
save(ROOT/"metrics.json",metrics)
print(metrics)
