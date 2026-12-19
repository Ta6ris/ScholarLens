"""One investigator. A rejected submission may be corrected once at finish."""
import re
import sys
from . import v6, v61, v62
from .v62 import initial, window, normalize

prefix = "v63:"


def ask(model, packet, paths, st, idx, ref, edge, *, prompt="facts_v63"):
    stale = 0
    for step in reversed(st["steps"]):
        if step.get("new") or step.get("related"):
            break
        stale += 1
    seen = {r["evidence_id"] for r in st["pool"].values()}
    packet["coverage"] = dict(anchors_seen=len(seen.intersection(idx.bound)), total=len(idx.bound),
                              pages_seen=sorted({str(r["page"]) for r in st["pool"].values()}),
                              steps_without_new_anchor_or_fact=stale,
                              last_question=st["steps"][-1].get("question","") if st["steps"] else "")
    return v62.ask(model,packet,paths,st,idx,ref,edge,prompt=prompt)


def support(f,row,edge):
    text = row["text"]
    if f.kind=="CODE_REUSE":
        if (len(f.object)<3 or f.object not in text or
                not re.search(r"(?<!\w)"+re.escape(f.object)+r"(?!\w)",edge.target.title,re.I)):
            return "object:need_exact_target_name_in_code_sentence"
    problem = v62.support(f,row,edge)
    if f.kind not in ("METHOD_ADOPTION","METHOD_EXTENSION") or problem not in {
            "use_action_missing","inheritance_missing","modification_missing"}:
        return problem
    # Only reinterpret a missing lexical cue on an independent, complete actor-target clause.
    if (row.get("grouped") or f.clause!=text or not any(a in text.casefold() for a in v61.names(edge.target.title))
            or not re.search(r"\b(we|our)\b",text,re.I)
            or re.search(r"\b(but|while|whereas|not|without|may|might|will|would|if|could|never)\b|;",text,re.I)
            or not re.search(r"\b(derived from|designed .*following|adopted as|built .*following|based on)\b",text,re.I)):
        return problem
    if f.kind=="METHOD_EXTENSION" and (len(f.modification.split())<3 or f.modification not in text
                                       or not re.search(r"modif|reformulat|adapt|replac|extend|chang|introduc|add",f.modification,re.I)):
        return "modification_missing"
    return None


def fingerprint(raw):
    if not isinstance(raw,dict):
        return v6.digest(raw)
    return v6.digest([raw.get(k) for k in ("kind","evidence","clause","joint","modification",
                                           "advantage","beneficiary","object","revises")])


def review(raw,st,visible,idx,ref,edge):
    key = fingerprint(raw)
    if key in st["rejected"]:
        return ["unchanged_rejection"],{}
    err,d = v62.review(raw,st,visible,idx,ref,edge,validate=support)
    if err:
        st["rejected"].append(key)
        d["locations"] = {x["id"]:visible[x["id"]]["page"] for x in d.get("ids",[])}
    else:
        list(st["records"].values())[-1]["verification_method"]="v63_local"
    return err,d


def feedback(step,st):
    v62.feedback(step,st)
    for item in st["feedback"]:
        if isinstance(item,dict):
            item["pages"] = {k:st["pool"][k]["page"] for k in item["ids"]}


def repair(step,st,visible,idx,ref,edge,model, *, reviewer=review, prompt="facts_v63"):
    if st.get("repair_attempted") or model.calls>=model.budget:
        return
    pending = {str(n):dict(fact=step["proposals"][n],issues=e,locations=d["locations"])
               for n,(e,d) in enumerate(zip(step["reviews"],step["details"]))
               if e and d.get("locations") and not e[0].startswith(("conflicting","duplicate_fact"))}
    if not pending:
        return
    st["repair_attempted"] = True
    ids = {k for item in pending.values() for k in item["locations"]}
    if prompt=="facts_v64":
        for n,item in pending.items():
            item["per_anchor"]=step["details"][int(n)].get("per_anchor",{})
    reply = model.ask(prompt,dict(
        repair='Return {"corrections":{"index": complete corrected fact}} or {"corrections":{}} to abstain. '
               'Keep kind, statement and evidence unchanged. Fill only missing grounded fields. '
               'For grouped comparison set joint:true only if explicitly compared. For methods copy the '
               'full clause and exact modification for extension. Never invent missing support.',
        target=edge.target.title,citing=edge.paper.title,pending=pending,
        visible={k:visible[k] for k in sorted(ids)}))
    changes = (reply or {}).get("corrections")
    step["repair"] = reply
    if not isinstance(changes,dict):
        return
    for n,item in pending.items():
        updated = changes.get(n)
        raw = item["fact"]
        if not isinstance(updated,dict):
            continue
        if any(raw.get(k)!=updated.get(k) for k in ("kind","statement","evidence","revises")):
            continue
        err,d = reviewer(updated,st,visible,idx,ref,edge)
        step["details"][int(n)]["repair_result"] = [err,d]
        if not err:
            step.setdefault("recovered",[]).append(int(n))


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
