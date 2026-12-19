"""Inspect saved model I/O without invoking either runtime."""
from collections import Counter
from citationscope.v6_audit import read, save, write_csv
from citationscope.v6_pair import ROOT, BRANCHES, costs


def export():
    data=[]
    summary={}
    m=read(ROOT/"manifest.json")
    calls=costs(ROOT)
    assert len(calls)<=192 and max(Counter(c["arm"] for c in calls).values(),default=0)<=12
    for b in BRANCHES:
        counts=Counter()
        for sample in m["samples"]:
            i=sample["id"]
            base=ROOT/b/i
            if not (base/"result.json").exists():
                continue
            raw=read(base/"result.json")
            record=raw["record"]
            assert raw["input"]==sample["input"] and record["pdf"]==sample["pdf"]
            assert len(record["steps"])<=8
            trace=read(base/"trace.json")
            if b=="V6":
                assert all(x["prompt"]=="facts_v6" for x in trace)
            decisions=[x for x in trace if x["prompt"] in ("relation_research","facts_v6") and
                       x.get("result")=="parsed" and not x["input"].get("repair")]
            counts["requests"]+=len(trace)
            counts["review_requests"]+=sum(x["prompt"]=="claim_review" for x in trace)
            counts["failed_json"]+=sum(x["result"]=="JSONDecodeError" for x in trace)
            for pos,step in enumerate(record["steps"]):
                packet=decisions[pos]["input"] if pos<len(decisions) else {}
                action=step.get("action") or "invalid"
                if b=="V6":
                    gaps=step["errors"]
                    visible=list(packet.get("visible",{}))
                    assert not packet or visible==step["visible"]
                    executed=step["executed"]
                    added=len(step.get("added",[]))
                    proposed=len(step.get("proposals",[]))
                else:
                    gaps=[str(x.get("code"))+":"+str(x.get("field","")) if isinstance(x,dict) else str(x)
                          for x in step.get("review",[])]
                    if step.get("error"):
                        gaps.append(step["error"])
                    visible=[x.get("evidence_id") for x in packet.get("evidence",[])+packet.get("relevant_memory",[])]
                    executed=not step.get("error")
                    added=len(step.get("hits",[]))
                    proposed=len(decisions[pos]["output"].get("claims") or []) if pos<len(decisions) else 0
                if action not in ("submit","finish","stop","invalid") and executed:
                    counts["reads"]+=1
                if action in ("finish","stop") and gaps:
                    counts["close_with_gaps"]+=1
                counts["steps"]+=1
                counts["steps_with_error_or_rejection"]+=bool(gaps)
                counts["proposed_items"]+=proposed
                data.append(dict(id=i,branch=b,step=pos+1,op=action,where=step.get("where",step.get("arg","")),
                      executed=executed,visible=";".join(visible),items=proposed,hits=added,
                      issues=";".join(gaps),progress=step.get("progress","unknown")))
        summary[b]=dict(counts)
    write_csv(ROOT/"actions.csv",data)
    save(ROOT/"diagnostics.json",summary)
    print(summary)


if __name__=="__main__":
    export()
