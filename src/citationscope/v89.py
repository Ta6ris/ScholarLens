"""V8.7 reader with lossless field routing and separate fact/label reporting."""
from . import v87


def normalize(raw):
    if not isinstance(raw,dict) or not isinstance(raw.get("source"),dict):
        return raw,[]
    src=raw["source"].copy()
    item=dict(raw,source=src)
    moved=[]
    for key in ("joint","beneficiary","reason"):
        if key not in src:
            continue
        value=src[key]
        if (key=="joint" and type(value)!=bool or key!="joint" and not isinstance(value,str)
                or key in raw and (type(raw[key])!=type(value) or raw[key]!=value)):
            continue  # existing schema rejects unexpected or conflicting fields
        item[key]=src.pop(key)
        moved.append(key)
    return item,moved


def guide(packet,st,idx):
    v87.guide(packet,st,idx)
    packet["closing_rule"]=packet["closing_rule"].replace("continuation: only positive ",
        "For original-sentence facts a continuation can bind back to its first sentence. For linked positive ")
    packet["investigation"]["closing"]=(
        "First preserve explicit technical inheritance, concrete change and target-specific praise if present. "
        "Check actual dataset actions, split reuse, joint evaluation and retraining separately. "
        "After checking relevant leads, a background-only conclusion can be complete. "
        "Use gaps for contradictions, unresolved central attribution or material unexamined leads. "
        "Put optional details such as extra numbers or unclaimed code use in optional, not gaps. "
        "No extra read just to prove absence. Withdraw unsupported guesses with reasons. "
        "joint, beneficiary and reason are fact-level fields. Use ACTUAL_USE with joint:true and exact "
        "source.clause for joint benchmark evaluation. Training settings alone are PROTOCOL_REUSE, never inheritance.")


def disposition(r):
    # Keep downstream label, source scope and legacy metrics intact.
    facts=sorted({q["kind"] for q in r["claims"] if q["kind"]!="BACKGROUND_MENTION"})
    return dict(facts=facts,stage=r["stage"],state="classified" if r["stage"]=="classified"
                else "documented_use" if facts else "unclassified")
