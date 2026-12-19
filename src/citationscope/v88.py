"""Version-local evidence scope and object checks; no additional model or decision loop."""
import re
from . import v87
from .v71 import alias


def guide(packet, st, idx):
    packet.pop("linked_action", None)
    packet["target_contributions"] = st.get("contributions")
    packet["pending"] = st.get("pending", {})
    packet["sources"] = {k: r["link"].split(":")[0] for k,r in st["pool"].items()
                         if k in packet["visible"] and r.get("link")}
    for k,r in packet["visible"].items():
        if k in packet["submit_ids"]:
            r["span"] = packet["sources"].get(k,"original")


def narrow(item, visible, idx):
    src=item.get("source")
    k=src.get("id") if isinstance(src,dict) else src
    if not isinstance(k,str) or k not in visible:
        return item,visible
    link=visible[k].get("link","")
    if not link.startswith("continuation:"):
        return item,visible
    parent=idx.fragments[link.split(":",1)[1]]
    if item.get("kind")=="POSITIVE_EVALUATION" and isinstance(src,dict):
        adv=src.get("advantage")
        if isinstance(adv,str) and adv and adv not in parent["text"]:
            return item,visible
    # Rebind to the original only if it is an exact prefix; all quotes rechecked there.
    if not visible[k]["text"].startswith(parent["text"]):
        return item,visible
    if isinstance(src,dict) and src.get("clause")==visible[k]["text"]:
        item=dict(item,source=dict(src,clause=parent["text"]))
    return item,dict(visible,**{k:parent})


def check(f,row,edge,problem,reason):
    text=row["text"]
    if f.kind.startswith("METHOD_"):
        if re.search(r"\b(?:adopt|follow|reuse|use|using|based on)\w*\s+(?:(?:the|its|their|same|original|training|experimental|evaluation|inference|testing|default|hyperparameter|dataset|data|model|protocol|[\w-]+['’]s)\s+){0,6}(?:settings?|setups?|protocols?|splits?|metrics?|hyperparameters?|configurations?)\b",text,re.I):
            if not re.search(r"\b(?:backbone|architecture|framework|built (?:on|upon)|extend(?:s|ed)?)\b",text,re.I):
                return "settings_only:use_protocol_or_baseline"
        if re.search(r"\bas (?:a |the )?baseline\b",text,re.I) and not re.search(r"\b(?:backbone|built upon|extends?)\b",text,re.I):
            return "baseline_not_inheritance"
    if f.kind=="DATASET_REUSE" and re.search(r"\b(?:effectiveness|evaluat\w*|performance) on\b",text,re.I) and not re.search(r"\b(?:splits?|samples?|training|images|annotations)\b",text,re.I):
        return "evaluation_only:use_ACTUAL_USE"
    if row.get("location")=="body" and not row.get("link") and not f.joint and not row.get("grouped"):
        name=re.escape(alias(edge.target))
        if (f.kind=="PROTOCOL_REUSE" and re.search(r"\bwe use (?:the )?"+name+r"(?: \[\d+\])? as (?:the |a )?baseline and adopt its (?:training|evaluation|inference) (?:setup|settings|protocol)\.",text,re.I)
                and not re.search(r"\b(?:not|if|might|would|could|they|and their)\b",text,re.I)
                and text.count(row["anchor"])==1 and not re.search(r"\[\d",text.replace(row["anchor"],""))):
            return None
    return v87.check(f,row,edge,problem,reason)


def settle(st,step,reply):
    v87.settle(st,step,reply)
    step["optional"]=reply.get("optional",[])
    if not isinstance(step["optional"],list) or not isinstance(reply.get("gaps"),list):
        step["errors"].append("missing_gap_decision")
    if step["optional"] and not any(q["kind"]!="BACKGROUND_MENTION" for q in st["records"].values()):
        step["errors"].append("unresolved_background_only")
