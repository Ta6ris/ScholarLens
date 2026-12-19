"""Bind action and outcome separately without promoting contextual evidence."""
import re
import sys
from . import v61, v64, v65
from .v62 import initial, window, normalize

prefix = "v66:"


def context_links(visible,idx):
    anchors={r["evidence_id"]:k for k,r in visible.items()
             if r["document_id"]==idx.digest and r["evidence_id"] in idx.bound}
    return {k:anchors[r["context_of"]] for k,r in visible.items()
            if r["document_id"]==idx.digest and r.get("context_of") in anchors
            and r["evidence_id"] not in idx.bound}


def ask(model,packet,paths,st,idx,ref,edge):
    packet["context_to_anchor"]=context_links(packet["visible"],idx)
    packet["declined"] = st.get("declined",[])[-10:]
    return v65.ask(model,packet,paths,st,idx,ref,edge,prompt="facts_v66")


def attribution(kind,row,title):
    if kind not in {"ACTUAL_USE","CODE_REUSE","MODEL_REUSE","BASELINE_RETRAINING"}:
        return None
    text=row["text"]
    aliases=v61.names(title)
    named=[a for a in aliases if re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",text,re.I)]
    # A citation to the resource provider is not evidence of using the provider's model.
    resource=re.search(r"\b(?:implementation|code|repository|checkpoint|weights)\b",text,re.I)
    if resource and aliases and not named:
        return "resource:target_not_named_as_used_object"
    for obj in re.findall(r"\b(?:implementation|code|checkpoint|weights)\b[^.;]{0,40}?\b(?:of|for)\s+([\w-]+)",text,re.I):
        if v61.names(obj) and obj.casefold() not in title.casefold():
            return "resource:different_implementation_object"
    return None


def bind_outcome(source,outcome,visible,idx,*,dataset=False):
    if not isinstance(outcome,dict):
        raise ValueError("outcome:need_id_and_quote")
    k=outcome.get("id")
    quote=outcome.get("quote")
    if not isinstance(k,str) or context_links(visible,idx).get(k)!=source:
        raise ValueError("outcome:wrong_parent_or_version")
    row=visible[k]
    body=row["text"]
    anchor=visible[source]["text"]
    if (not isinstance(quote,str) or len(quote.strip())<12 or body.count(quote)!=1
            or body.count(anchor)!=1 or row.get("paragraph_id")!=visible[source].get("paragraph_id")):
        raise ValueError("outcome:need_unique_same_paragraph_quote")
    start=body.index(quote)
    end=body.index(anchor)+len(anchor)
    if start<end or len(body[end:start].strip())>2:
        raise ValueError("outcome:copy_immediately_following_sentence")
    checked=quote
    if dataset and row.get("same_block"):
        # Allow a reference only on the named training dataset, never on the model.
        m=re.fullmatch(r"We (?:re-?)?train(?:ed)? (?:it|this model) on (?:the )?[\w-]+ (\[\d+\]) (?:dataset|corpus)\.",quote,re.I)
        if m and m[1] not in anchor:
            checked=quote.replace(m[1],"")
    if (not re.search(r"[.!?]$",quote.strip()) or re.search(r"\[\d+|\bet al\.",checked,re.I)
            or re.search(r"[.!?]\s+[A-Z]",quote)):
        raise ValueError("outcome:one_complete_sentence_without_other_citations")
    return dict(id=k,parent=source,page=row["page"],offset=start,length=len(quote),quote=quote,
                evidence_id=row["evidence_id"])


def review(raw,st,visible,idx,ref,edge):
    if not isinstance(raw,dict):
        return ["fact:object_required"],{}
    item=raw.copy()
    if st.get("v88") or st.get("v89"):
        from .v88 import narrow
        item,visible=narrow(item,visible,idx)
    src=item.get("source")
    k=src.get("id") if isinstance(src,dict) else src
    if not isinstance(k,str) or k not in visible:
        return ["source:need_visible_id"],{}
    links=context_links(visible,idx)
    if k in links:
        k=links[k]
        item["source"]=dict(src,id=k) if isinstance(src,dict) else {"id":k}
    kind=item.get("kind")
    if not isinstance(kind,str):
        return ["kind:required"],{}
    issue=attribution(kind,visible[k],edge.target.title)
    if issue:
        return [issue],dict(source=k)
    outcome=None
    if "outcome" in item:
        try:
            outcome=bind_outcome(k,item.pop("outcome"),visible,idx,
                dataset=bool(st.get("contributions")) and kind=="BASELINE_RETRAINING")
        except ValueError as exc:
            return [str(exc)],dict(source=k)
        item["context"]=[outcome["id"]]
        if st.get("version")=="V7.2" and visible[outcome["id"]].get("same_block"):
            visible={**visible,k:{**visible[k],"following":outcome["quote"]}}
    elif item.get("context"):
        return ["context:provide_outcome_with_exact_quote"],dict(source=k)
    err,d=v65.review(item,st,visible,idx,ref,edge)
    if not err:
        record=list(st["records"].values())[-1]
        record["verification_method"]="v66_local"
        if outcome:
            d["outcome"]=outcome
            record["roles"]=d
    return err,d


def feedback(step,st):
    feedback_items=st.setdefault("declined",[])
    for n,(q,err) in enumerate(zip(step["proposals"],step["reviews"])):
        if err and isinstance(q,dict) and n not in step.get("recovered",[]):
            entry=[q.get("kind"),q.get("source"),err[0]]
            if entry not in feedback_items:
                feedback_items.append(entry)
    v64.feedback(step,st)


def repair(step,st,visible,idx,ref,edge,model):
    v65.repair(step,st,visible,idx,ref,edge,model,reviewer=review,prompt="facts_v66")


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
