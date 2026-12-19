"""Single investigator with post-validation receipts and a read history."""
import sys
from . import v61, v62, v65, v66
from .v62 import initial, window

prefix = "v67:"


def ask(model,packet,paths,st,idx,ref,edge):
    if st.get("version")=="V7.2":
        packet["linked_action"]=(
            "For a single marked target followed immediately by an explicit We use/adopt/build on "
            "sentence repeating that exact target name, bind BOTH via source.id and outcome.id + "
            "verbatim complete outcome.quote (ACTUAL_USE or METHOD_ADOPTION). No implicit subjects, "
            "other objects, or speculative actions. Prefer a self-contained marked action when available.")
    steps=st["steps"]
    reads=[s for s in steps if s.get("actual")]
    stale=0
    for s in reversed(reads):
        if s["new"] or s["related"]:
            break
        stale+=1
    packet["context_to_anchor"]=v66.context_links(packet["visible"],idx)
    packet["declined"]=st.get("declined",[])[-10:]
    packet["last_receipt"]=steps[-1].get("receipt",[]) if steps else []
    packet["saved_outcomes"]={cid:q["roles"]["outcome"] for cid,q in st["records"].items()
                              if q.get("roles",{}).get("outcome")}
    packet["reading"]=dict(without_new_fact_or_anchor=stale,
        recent=[dict(path=s["where"],question=s.get("question",""),new_text=s["added"],
                     new_anchors=s["related"],accepted=len(s["new"])) for s in reads[-3:]])
    # Previous questions describe past decisions, not mandatory open tasks.
    packet.pop("unresolved",None)
    return v65.ask(model,packet,paths,st,idx,ref,edge,prompt="facts_v67")


def normalize(action,reply,paths,step):
    step["seen_saved"]=reply.get("seen_saved")
    return v62.normalize(action,reply,paths,step)


def review(raw,st,visible,idx,ref,edge):
    err,d=v66.review(raw,st,visible,idx,ref,edge)
    if not err:
        q=list(st["records"].values())[-1]
        q["verification_method"]="v67_local"
        d=dict(d,accepted_id=q["claim_id"])
    return err,d


def repair(step,st,visible,idx,ref,edge,model):
    v65.repair(step,st,visible,idx,ref,edge,model,reviewer=review,prompt="facts_v67")


def feedback(step,st):
    v66.feedback(step,st)
    receipt=[]
    for i,(proposal,errors,detail) in enumerate(zip(step["proposals"],step["reviews"],step["details"])):
        if "repair_result" in detail:
            errors,detail=detail["repair_result"]
        cid=detail.get("accepted_id")
        status="rejected" if errors else "saved" if cid in st["records"] else "superseded"
        receipt.append(dict(index=i,kind=proposal.get("kind") if isinstance(proposal,dict) else None,
                            source=detail.get("source"),status=status,id=cid,issues=errors))
    step["receipt"]=receipt
    step["saved_after"]=list(st["records"])
    # Keep one authoritative result for repaired proposals.
    st["feedback"]=[x for x in st["feedback"] if isinstance(x,str)]


def finalize(record):
    record["confirmed"]=[dict(id=q["claim_id"],kind=q["kind"],source=q["evidence"][0],
                              statement=q["statement"],outcome=q.get("roles",{}).get("outcome"))
                         for q in record["claims"]]
    record["unaccepted"]=[dict(turn=n,**item) for n,s in enumerate(record["steps"],1)
                          for item in s.get("receipt",[]) if item["status"]=="rejected"]


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
