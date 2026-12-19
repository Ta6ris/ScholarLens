"""Atomic quotations and per-anchor diagnostics for the single investigator."""
import re
import sys
from . import v6, v61, v62, v63
from .v62 import initial, window, normalize

prefix = "v64:"


def ask(model, packet, paths, st, idx, ref, edge):
    return v63.ask(model,packet,paths,st,idx,ref,edge,prompt="facts_v64")


def support(f,row,edge):
    problem = v63.support(f,row,edge)
    text = row["text"]
    if row.get("location")=="table" and f.kind=="BENCHMARK_COMPARISON":
        return "body_required"
    if not problem or row.get("grouped") or f.joint or row.get("location")=="table":
        return problem
    if re.search(r"\b(not|without|never|would|could|might|may|will|if|plan|future|but|whereas|while)\b|;",text,re.I):
        return problem
    # An instrumental phrase can identify an implementation even without 'use'.
    if f.kind=="CODE_REUSE" and problem=="use_action_missing":
        if (re.search(r"\bwe\b[^.;]*\b(?:train|retrain|run|evaluate|test|execute|fine-tune)(?:ed|d)?\b",text,re.I) and
                re.search(r"(?<!\w)"+re.escape(f.object)+r"(?!\w)[^.;]{0,80}\bwith (?:its |their |the )?(?:official |released |original )?(?:codes?|implementation)\b",text,re.I)):
            return None
    # Named systems may be the two comparison subjects instead of "we".
    if f.kind=="BENCHMARK_COMPARISON" and problem=="current_actor_required":
        def named(title):
            return {a for a in v61.names(title) if re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",text,re.I)}
        target=named(edge.target.title)
        citing=named(edge.paper.title)-v61.names(edge.target.title)
        if target and citing and re.search(r"\b(?:than|versus|outperforms?|compared (?:to|with))\b",text,re.I):
            return None
    return problem


def review(raw,st,visible,idx,ref,edge):
    item = raw.copy() if isinstance(raw,dict) else {}
    links = item.pop("bindings",{})
    if not isinstance(links,dict) or set(links)-{"advantage","modification","clause","object"}:
        return ["bindings:field_to_visible_id_required"],{}
    key = v6.digest([v63.fingerprint(item),links])
    if key in st["rejected"]:
        return ["unchanged_rejection"],{}
    checks = {}
    sources = {}
    def check(f,row,edge):
        k = next(k for k in f.evidence if visible[k] is row)
        errors = []
        fields = {}
        for field in ("modification","advantage","clause","object"):
            if field=="object" and f.kind!="CODE_REUSE" and field not in links:
                continue
            value = getattr(f,field)
            if not value and field not in links:
                continue
            if field in links and links[field]!=k:
                errors.append(field+":bound_elsewhere" if links[field] in f.evidence else field+":not_in_evidence")
            elif not value or value not in row["text"]:
                errors.append(field+":copy_one_contiguous_quote")
            else:
                fields[field]=dict(id=k,offset=row["text"].index(value),length=len(value))
        problem = support(f,row,edge)
        if st.get("version")=="V6.8":
            from .v68 import semantic
            problem=semantic(f,row,edge,problem)
        if problem:
            errors.append(problem)
        checks[k]=dict(page=row["page"],issues=errors)
        if not errors:
            sources.update(fields)
        return errors[0] if errors else None

    errors,d=v62.review(item,st,visible,idx,ref,edge,validate=check,combine=False)
    d.update(per_anchor=checks,fields=sources)
    if errors:
        st["rejected"].append(key)
        d["locations"]={x["id"]:visible[x["id"]]["page"] for x in d.get("ids",[])}
    else:
        record=list(st["records"].values())[-1]
        record["verification_method"]="v64_local"
        record["roles"]=d
    return errors,d


def feedback(step,st):
    v63.feedback(step,st)
    rejected=[d for d,e in zip(step["details"],step["reviews"]) if e]
    for item,d in zip(st["feedback"],rejected):
        item["per_anchor"]=d.get("per_anchor",{})


def repair(step,st,visible,idx,ref,edge,model):
    v63.repair(step,st,visible,idx,ref,edge,model,reviewer=review,prompt="facts_v64")


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
