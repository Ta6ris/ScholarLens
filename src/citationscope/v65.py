"""One visible source per assertion, with optional exact qualifiers."""
import sys
from . import v61, v63, v64
from .v62 import initial, window, normalize
from .v64 import feedback

prefix = "v65:"


def ask(model,packet,paths,st,idx,ref,edge,*,prompt="facts_v65"):
    used={q["anchor_id"] for q in st["records"].values()}
    remaining={k:r for k,r in packet["visible"].items()
               if r["evidence_id"] in idx.bound and r["evidence_id"] not in used}
    packet["before_finish"] = dict(
        saved_kinds=sorted({q["kind"] for q in st["records"].values()}),
        unused_independent=[k for k,r in remaining.items() if not r.get("grouped") and r.get("location")!="table"],
        unused_grouped=[k for k,r in remaining.items() if r.get("grouped") and r.get("location")!="table"],
        check="Consider distinct actions, outcomes, limitations and exceptions before finishing. Skip redundancy.")
    return v63.ask(model,packet,paths,st,idx,ref,edge,prompt=prompt)


def review(raw,st,visible,idx,ref,edge):
    if not isinstance(raw,dict):
        return ["fact:object_required"],{}
    item=raw.copy()
    source=item.pop("source",None)
    if isinstance(source,str):
        source={"id":source}
    if not isinstance(source,dict) or not isinstance(source.get("id"),str):
        return ["source:need_visible_id"],{}
    k=source["id"]
    if k not in visible or visible[k]["evidence_id"] not in idx.bound:
        return ["source:need_visible_anchor"],{}
    if set(source)-{"id","advantage","modification","object","clause"}:
        return ["source:unexpected_field"],{}
    context=item.pop("context",[])
    if (not isinstance(context,list) or any(not isinstance(i,str) or i not in visible for i in context)
            or "evidence" in item or "bindings" in item):
        return ["use_source_and_optional_context_only"],{}
    item["evidence"]=[k]+[i for i in context if i!=k]
    for field,value in source.items():
        if field=="id":
            continue
        if field in item and item[field]!=value:
            return [field+":contradictory_values"],{}
        item[field]=value
    item["bindings"]={field:k for field in ("advantage","modification","clause","object")
                      if item.get(field) and (field!="object" or item.get("kind")=="CODE_REUSE")}
    # Context can corroborate but cannot silently become the assertion's source.
    row=visible[k]
    if row["document_id"]!=idx.digest or not any(a and a in row["text"] for a in row["anchor"].split("; ")):
        return ["source:missing_marker_or_wrong_version"],{}
    if any(visible[i]["evidence_id"] in idx.bound and i!=k for i in context):
        return ["context:use_unbound_text_only"],{}
    err,d=v64.review(item,st,visible,idx,ref,edge)
    d["source"]=k
    if not err:
        list(st["records"].values())[-1]["verification_method"]="v65_local"
    return err,d


def repair(step,st,visible,idx,ref,edge,model,*,reviewer=review,prompt="facts_v65"):
    if st.get("repair_attempted") or model.calls>=model.budget:
        return
    pending={str(n):dict(fact=q,issues=e,per_anchor=d.get("per_anchor",{}))
             for n,(q,e,d) in enumerate(zip(step["proposals"],step["reviews"],step["details"]))
             if e and isinstance(q,dict) and not e[0].startswith(("conflicting","duplicate","unchanged"))}
    if not pending:
        return
    anchors={k:dict(text=r["text"],marker=r["anchor"],grouped=r.get("grouped"),page=r["page"])
             for k,r in visible.items() if r["evidence_id"] in idx.bound and r["document_id"]==idx.digest
             and r.get("location")!="table" and not v61.conflict(r,edge,ref,idx)}
    if not anchors:
        return
    st["repair_attempted"]=True
    fix=model.ask(prompt,dict(
        repair='Return {"corrections":{"index":{"source":{"id":"S1"},"joint":false}}}. '
               'Supply only source (including any required verbatim fields) and optionally joint or beneficiary. '
               'Choose a different listed source only if it proves the identical statement. '
               'Do not change kind or statement. Omit unsupported corrections.',
        pending=pending,visible=anchors,target=edge.target.title,citing=edge.paper.title,
        **(dict(unread=st["alternatives"],decision="If corrections cannot resolve a material rejection "
            "and a specific unread passage could, include next (its exact action) and question (the gap) "
            "alongside corrections. Otherwise next=finish. Unread quotes cannot support corrections.")
            if st.get("alternatives") else {})))
    step["repair"]=fix
    changes=(fix or {}).get("corrections")
    if not isinstance(changes,dict):
        return
    for n,item in pending.items():
        patch=changes.get(n)
        if not isinstance(patch,dict) or set(patch)-{"source","joint","beneficiary"}:
            continue
        src=patch.get("source")
        if not isinstance(src,dict) or not isinstance(src.get("id"),str) or src["id"] not in anchors:
            continue
        raw=item["fact"]
        corrected={k:raw[k] for k in ("kind","statement","beneficiary","joint","revises") if k in raw}
        if prompt in {"facts_v66","facts_v67"} and "outcome" in raw:
            corrected["outcome"]=raw["outcome"]
        corrected.update(patch)
        err,d=reviewer(corrected,st,visible,idx,ref,edge)
        step["details"][int(n)]["repair_result"]=[err,d]
        if not err:
            step.setdefault("recovered",[]).append(int(n))


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
