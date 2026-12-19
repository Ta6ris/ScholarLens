"""Single investigator with a live action menu and anchored evidence feedback."""
import re
import sys
from . import v6, v61


def initial(idx):
    # Keep overlapping independent and grouped spans distinct.
    rows = [idx.fragments[i] for i in idx.bound]
    return sorted(rows, key=lambda r: (r.get("location") == "table", bool(r.get("grouped"))))[:24]


def window(pool, shown, idx):
    return list(dict.fromkeys(shown + [k for k,r in pool.items()
                                      if r["evidence_id"] in idx.bound][:24]))


def ask(model, packet, paths, st, idx, ref, edge, *, prompt="facts_v62"):
    packet.pop("schema")
    packet.pop("resolve")
    packet["kinds"] = v61.Fact.model_json_schema()["properties"]["kind"]["enum"]
    packet["visible"] = {
        k: dict(text=r["text"], page=r["page"], section=r.get("section"),
                marker=r["anchor"] if r["evidence_id"] in idx.bound else "",
                grouped=bool(r.get("grouped")), location=r.get("location"),
                check_subject=v61.conflict(r,edge,ref,idx) if r["evidence_id"] in idx.bound else "")
        for k,r in packet["visible"].items()}
    packet["available"] = ["finish", *paths]
    packet["previous"] = st.get("feedback", [])
    packet["saved"] = {k:[q["kind"],q["statement"],q["evidence"]] for k,q in st["records"].items()}
    packet["remaining"] = min(8,model.settings.research_steps)-len(st["steps"])
    packet["unseen"] = {k:idx.fragments[arg]["text"][:140] for k,(op,arg) in paths.items() if op=="anchor"}
    if st.get("v88"):
        from .v88 import guide
        guide(packet,st,idx)
        prompt="facts_v88"
    elif getattr(model,"evidence_guide",False):
        from .v73 import guide
        guide(packet,paths,idx)
        if getattr(model,"portfolio",False):
            from .v8 import focus
            focus(packet,st)
            if getattr(model,'society_check',False):
                from .v81 import before_finish
                before_finish(packet,idx,paths)
                if st.get("direct_inheritance"):
                    from .v82 import check_gaps
                    check_gaps(packet,idx,paths,edge)
                    if st.get("close_review"):
                        from .v83 import guide as close_guide
                        close_guide(packet,st)
                        if st.get("contributions"):
                            from .v84 import guide as grounded_guide
                            grounded_guide(packet,st)
                            if st.get("evidence_chain"):
                                from .v85 import guide as chain_guide
                                chain_guide(packet,st)
    if st.get("v87") and not st.get("v88"):
        if st.get("v89"):
            from .v89 import guide
        else:
            from .v87 import guide
        guide(packet,st,idx)
    reply = model.ask(prompt,packet)
    if reply is None:
        return None
    action = normalize(reply.get("next"),reply,paths,{})
    try:
        v61.command(action,paths,st["used"])
    except ValueError as err:
        if model.calls < model.budget:
            fix = model.ask(prompt,dict(
                repair="Correct only next and query. Do not submit facts.",
                available=packet["available"], exhausted=st["used"],
                previous_action=reply.get("next"), question=reply.get("question"),
                error=str(err)[:120]))
            if fix:
                reply = dict(reply,next=fix.get("next"),query=fix.get("query",""),
                             menu_repair=[reply.get("next"),fix.get("next")])
    return reply


def normalize(action, reply, paths, step):
    if "menu_repair" in reply:
        step["menu_repair"] = reply["menu_repair"]
    obj = action if isinstance(action,dict) else {}
    token = action if isinstance(action,str) else obj.get("where") or obj.get("op")
    query = obj.get("query", reply.get("query",""))
    question = obj.get("question",reply.get("question",""))
    if not isinstance(token,str):
        return {}
    token = token.strip()
    if token.startswith("search_document:") and not query:
        token,query = token.split(":",1)
    if token=="finish":
        return dict(op="finish",question=question if isinstance(question,str) else "")
    if token not in paths:
        matches = [k for k,(op,arg) in paths.items() if arg==token and token and op!="anchor"]
        if len(matches)!=1:
            return {}
        token = matches[0]
    op = "resolve" if paths[token][0] in {"compare","reparse"} else "read"
    step["menu_key"] = token
    return dict(op=op,where=token,query=query,question=question or token)


def support(f,row,edge):
    text = row["text"]
    if row.get("grouped") and not f.joint:
        # A sub-string of a citation list cannot establish individual attribution.
        if (not f.clause or re.search(r"\[\d+\]\s*[,–-]\s*\[|\[\d+\s*[,–-]",text)
                or re.search(r"\[\d+\]|\b(?:19|20)\d\d\b",
                             f.clause.replace(row["anchor"],""))):
            return "need_independent_anchor_or_joint"
    problem = v61.support(f,row,edge)
    if problem=="advantage_unresolved":
        # Require an exact explicit subject and a complete evaluative clause,
        # not a word from a positive adjective list.
        clause = f.clause
        aliases = v61.names(edge.target.title)
        if (not row.get("grouped") and clause in text and len(clause)>=20
                and any(a in clause for a in row["anchor"].split("; ") if a)
                and any(a in clause.casefold() for a in aliases)
                and re.search(r"\b(?:gains?|reduces?|reduc(?:tion|ed)|surpasses?|leading|highest|lowest|state.of.the.art|saves?|speedup|excels?|enhances?)\b",f.advantage,re.I)
                and len(f.advantage.split())>=3 and f.advantage in clause
                and not re.search(r"\b(no|not|never|might|could|would|may|our|we|worse|fails?|lack\w*)\b",clause,re.I)):
            return None
    return problem


def persist(f,state,visible,index,edge):
    ids = {visible[k]["evidence_id"] for k in f.evidence}
    for old in state["records"].values():
        if (old["kind"]==f.kind and old["joint"]==f.joint
                and (ids==set(old["supporting_evidence_ids"]) or
                     (old["anchor_id"]==visible[f.evidence[0]]["evidence_id"] and not f.revises))):
            return ["duplicate_fact"]
    return v6.persist(f,state,visible,index,edge)


def review(raw,state,visible,index,ref,edge,*,validate=support,combine=True):
    repairs = []
    if isinstance(raw,dict):
        raw = raw.copy()
        if isinstance(raw.get("evidence"),str):
            raw["evidence"] = [raw["evidence"]]
            repairs.append("singleton")
        ev = raw.get("evidence")
        if (raw.get("kind")=="BACKGROUND_MENTION" and isinstance(ev,list) and ev
                and all(isinstance(k,str) and visible.get(k,{}).get("grouped") for k in ev)
                and not raw.get("joint") and not raw.get("clause")):
            raw["joint"] = True
            repairs.append("restrict_to_joint")
    errors,d = v61.accept(raw,state,visible,index,ref,edge,validate=validate,save=persist,combine=combine)
    d["normalizations"] = repairs
    if not errors:
        list(state["records"].values())[-1]["verification_method"]="v62_local"
    return errors,d


def feedback(step,st):
    st["feedback"] = [dict(kind=f.get("kind") if isinstance(f,dict) else None,
                           ids=[x["id"] for x in d.get("ids",[])],issues=e)
                      for f,d,e in zip(step["proposals"],step["details"],step["reviews"]) if e]
    if not step["executed"]:
        st["feedback"].append("Choose one literal available key, or finish.")
    elif step.get("actual") and not step["added"]:
        st["feedback"].append("No new text from this action.")


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
