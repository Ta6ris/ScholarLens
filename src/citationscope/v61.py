"""V6.1: relation-local tool contract, evidence linking and explicit unresolved outcomes."""
import re
from typing import Literal
from pydantic import ValidationError
from . import v6
from .claims import BEHAVIORS, findings

class Fact(v6.Fact):
    kind: Literal[tuple(BEHAVIORS)+("ACTUAL_USE","COMPONENT_TEST")]


class Action(v6.Action):
    query: str = ""


class Reply(v6.Reply):
    facts: list[Fact]
    next: Action


def norm(text):
    return " ".join(text.split())


def identify(raw, visible, version):
    value=norm(raw).strip("[]()<>*\"'“”\x60 ")
    match=re.match(r"^(S\d+)\b",value)
    key=match[1] if match else None
    if key and key not in visible:
        raise ValueError("unseen_id")
    text=value[len(key):].strip("[]()<>*\"'“”\x60 :–-") if key else value
    if not key and re.search(r"\bS\d+\b",value):
        raise ValueError("misplaced_id")
    if not text and not key:
        raise ValueError("empty")
    if text and ("..." in text or "…" in text):
        raise ValueError("ellipsis")
    if text:
        if len(text)<12:
            raise ValueError("short_quote")
        hits=[(k,m.start()) for k,r in visible.items() for m in re.finditer(re.escape(text),norm(r["text"]))]
        if key and not any(k==key for k,_ in hits):
            raise ValueError("id_text_conflict")
        if key:
            hits=[x for x in hits if x[0]==key]
        if len(hits)!=1:
            raise ValueError("ambiguous" if hits else "not_contiguous")
        k,pos=hits[0]
    else:
        k,pos=key,0
    if visible[k]["document_id"]!=version:
        raise ValueError("wrong_version")
    return dict(raw=raw,id=k,offset=pos,method=("mixed" if key else "quote") if text else
                "exact" if raw==k else "wrapped")


def names(title):
    return {x.casefold() for x in re.findall(r"[\w-]+",title) if len(x)>=3 and
            (sum(y.isupper() for y in x)>=2 or re.search(r"\d",x))}


def conflict(row,edge,ref,idx):
    known=names(edge.target.title)
    reftext=getattr(ref,"text","")
    known.update(names(reftext) & names(edge.target.title))
    for number in re.findall(r"\[(\d+)\]",row["anchor"]):
        for subject in re.findall(r"([\w-]+)\s*\["+number+r"\]",row["text"]):
            if subject.casefold() in known or subject.casefold() in edge.target.title.casefold():
                continue
            competing=re.search(re.escape(subject)+r"\s*\[(?!"+number+r"\])\d+\]",
                                " ".join(s.quote for s in idx.bound.values()),re.I)
            if competing or (known and names(subject) and subject.casefold() not in reftext.casefold()):
                return subject
    return ""


def support(f,row,edge):
    text=row["text"]
    if row.get("location")=="table" and f.kind!="BENCHMARK_COMPARISON":
        return "body_required"
    if row.get("grouped") and not f.joint:
        if len(f.clause)<12 or f.clause not in text or not any(a and a in f.clause for a in row["anchor"].split("; ")) or re.search(r"\[\d+\s*[,\-–]|;\s*[^)]*\d{4}",f.clause):
            return "separate_clause_or_joint"
        text=f.clause
    if f.kind=="BACKGROUND_MENTION":
        return
    if f.kind not in ("POSITIVE_EVALUATION","NEGATIVE_CITATION","NEGATIVE_EVALUATION"):
        clauses=re.split(r";|\b(?:but|whereas|while)\b",text,flags=re.I)
        local=[x for x in clauses if any(a and a in x for a in row["anchor"].split("; "))]
        if len(clauses)>1 and len(local)==1:
            text=local[0]
    if f.joint and f.kind not in ("BENCHMARK_COMPARISON","NEGATIVE_CITATION"):
        return "joint_behavior_unresolved"
    if f.kind=="POSITIVE_EVALUATION":
        if f.beneficiary!="target" or len(f.advantage)<4 or f.advantage not in text:
            return "target_and_exact_advantage"
        if re.search(r"\b(we|our|proposed)\b.*(better|outperform|surpass|improv)|outperformed by",text,re.I):
            return "competing_beneficiary"
        if not re.search(r"best|strong|excel|faster|fastest|efficien|effective|improv|outperform|superior|accurate|better|robust",f.advantage,re.I):
            return "advantage_unresolved"
        return
    if f.kind in ("NEGATIVE_CITATION","NEGATIVE_EVALUATION"):
        return None if re.search(v6.CUES[f.kind],text,re.I) else "no_criticism"
    if re.search(r"\b(not|never|without|may|might|could|would|if|future|plan|intend|will|potentially)\b",text,re.I):
        return "negated_or_hypothetical"
    if not re.search(r"\b(we|our|this (work|paper|study)|following)\b|is (used|adopted)",text,re.I):
        return "current_actor_required"
    protocol=re.search(r"(same|following|evaluation|testing).{0,30}protocol",text,re.I)
    if protocol and f.kind!="PROTOCOL_REUSE":
        return "protocol_not_behavior"
    if f.kind=="BENCHMARK_COMPARISON":
        return None if re.search(r"compar|benchmark against|baseline|versus|outperform",text,re.I) else "comparison_object_missing"
    if f.kind=="BASELINE_RETRAINING":
        return None if re.search(r"\bwe (?:also )?(?:re)?train(?:ed)?\b",text,re.I) else "training_action_missing"
    if f.kind=="COMPONENT_TEST":
        return None if re.search(r"test|ablat|experiment",text,re.I) else "test_missing"
    if f.kind=="PERFORMANCE_VALIDATION":
        return None if re.search(v6.CUES[f.kind],text,re.I) else "validation_missing"
    if not re.search(r"\b(adopt|utiliz|employ|use[ds]?\b|using|follow|reus|build|implement|based on|extend|modify|incorporat|leverag|integrat|built|load)",text,re.I):
        return "use_action_missing"
    if f.kind=="ACTUAL_USE":
        return None if re.search(r"\b(to|for|as|in)\b",text,re.I) else "purpose_missing"
    if f.kind.startswith("METHOD_") and not re.search(r"architect|backbone|adopt|built|configuration|extend|derived|build on",text,re.I):
        return "inheritance_missing"
    if f.kind.endswith("_REUSE") and not re.search(v6.CUES[f.kind],text,re.I):
        return "specific_resource_missing"
    if f.kind=="METHOD_EXTENSION" and (len(f.modification)<6 or f.modification not in text or not
            re.search(r"replac|extend|modif|add|chang|introduc|reformulat|adapt",f.modification,re.I)):
        return "modification_missing"


def accept(raw,state,visible,index,ref,edge,level="behavior",*,validate=support,save=v6.persist,combine=True):
    detail={}
    try:
        f=Fact.model_validate(raw)
        detail["ids"]=[identify(k,visible,index.digest) for k in f.evidence]
    except ValidationError as exc:
        return v6.issues(exc),detail
    except ValueError as exc:
        return ["evidence:"+str(exc)],detail
    keys=list(dict.fromkeys(x["id"] for x in detail["ids"]))
    f=f.model_copy(update={"evidence":keys})
    if level=="protocol":
        return v6.admit(f.model_dump(),state,visible,index,ref,edge),detail
    bound=[k for k in sorted(keys) if visible[k]["evidence_id"] in index.bound and
           any(a and a in visible[k]["text"] for a in visible[k]["anchor"].split("; "))]
    if not ref or not bound:
        return ["binding:need_explicit_anchor"],detail
    for k in bound:
        other=conflict(visible[k],edge,ref,index)
        if other:
            detail["conflicting"]=dict(subject=other,id=k,text=visible[k]["text"])
            return ["conflicting:check_subject_"+other],detail
    rejected=[]
    for k in bound:
        ordered=[k]+sorted(set(keys)-{k})
        proposal=f.model_copy(update={"evidence":ordered})
        if level=="binding":
            problem=v6.check(proposal,visible,index,ref)
        else:
            problem=validate(f,visible[k],edge)
        qualifier=k
        if combine and problem=="modification_missing":
            for link in sorted(keys):
                extra=visible[link]["text"]
                aliases=names(edge.target.title)
                if (any(a in extra.casefold() and a in visible[k]["text"].casefold() for a in aliases)
                        and re.search(r"\b(?:we|our)\b", extra,re.I)
                        and f.modification in extra and not visible[k].get("grouped")
                        and not validate(f,{**visible[k],"text":visible[k]["text"]+" "+extra},edge)):
                    qualifier=link
                    problem=None
                    break
        if problem:
            rejected.append(problem)
            continue
        row=visible[k]
        detail.update(binding=k,behavior=k,qualifier=qualifier if f.advantage or f.modification else None,
                      original_grouped=row.get("grouped"),text=row["text"],page=row["page"])
        err=save(proposal,state,visible,index,edge)
        if not err:
            q=list(state["records"].values())[-1]
            q["roles"]=detail
            q["verification_method"]="v61_local"
        return err,detail
    return [rejected[0]],detail


def schema(visible,paths):
    s=Reply.model_json_schema()
    items=s["$defs"]["Fact"]["properties"]["evidence"]["items"]
    if visible:
        items["enum"]=list(visible)
    else:
        s["properties"]["facts"]["maxItems"]=0
    s["$defs"]["Action"]["properties"]["where"]["enum"]=[""]+list(paths)
    return s


def command(action,paths,used):
    a=Action.model_validate(action)
    if a.op=="finish":
        return "finish",""
    if not a.question.strip() or a.where not in paths:
        raise ValueError("need_question_and_listed_path")
    tool,arg=paths[a.where]
    if (tool in {"compare","reparse"})!=(a.op=="resolve"):
        raise ValueError("wrong_operation")
    if tool=="search_document":
        arg=norm(a.query)
        if arg.lower() in {"","keyword","query","search term","...","keywords","placeholder"}:
            raise ValueError("real_query_required")
    if [tool,norm(str(arg)).casefold()] in used:
        raise ValueError("exhausted_path")
    return tool,arg


def investigate(edge,scholarly,model,document,blocks,tried,contribution,*,adapter=None):
    store=model.store
    loc=v6.find_location(blocks,edge)
    handoff=getattr(model,"preview_handoff",None)
    if handoff is not None:
        from .v68 import alternate_location
        if getattr(model,"recover_numbered",False):
            from .v71 import rebound as alternate_location
        loc=alternate_location(store,blocks,edge.target,loc)
    if hasattr(adapter,"alternate_location"):
        loc=adapter.alternate_location(store,blocks,edge.target,loc)
    if getattr(model,"restored",False):
        from .v85 import appendix,resolve
        blocks=appendix(blocks)
        loc,_=resolve(blocks,edge.target)
    enhanced=getattr(model,"v87",False)
    if enhanced:
        from . import v87
        extra=v87.expand(loc,blocks,edge)
    idx=v6.DocumentIndex(document,blocks,loc)
    key=getattr(adapter,"prefix","v62:" if adapter else "v61:")+v6.digest([edge.model_dump(),idx.digest,contribution,model.settings.openai_model,list(idx.bound)])
    st=store.get(key) or dict(records={},revisions=[],rejected=[],steps=[],pool={},used=[],stop="",binding="",gaps=[],pin=[])
    if st["binding"]:
        loc=v6.find_location(blocks,edge,st["binding"])
        idx=v6.DocumentIndex(document,blocks,loc)
    if getattr(model,"link_actions",False):
        from .v72 import attach
        st["version"]="V7.2"
        if getattr(model,"society_check",False):
            st["semantic_review"]=True
        if getattr(model,"global_order",False):
            st["direct_inheritance"]=True
            if getattr(model,"close_review",False):
                st["close_review"]=True
                if getattr(model,"contributions",None):
                    st["contributions"]=model.contributions
                    if getattr(model,"evidence_chain",False):
                        st["evidence_chain"]=True
        attach(idx,blocks)
    if enhanced:
        st["v87"]=True
        st["v89"]=getattr(model,"v89",False)
        st["v88"]=getattr(model,"v88",False)
        for span in extra:
            idx.fragments[span.span_id]["link"]=span.probe_source
    pool=st["pool"]
    def add(rows):
        seen={r["evidence_id"] for r in pool.values()}
        new=[]
        for row in rows:
            if row["evidence_id"] not in seen:
                k="S"+str(len(pool)+1)
                pool[k]=row
                new.append(k)
                seen.add(row["evidence_id"])
        return new
    if not pool:
        if handoff is None:
            add(adapter.initial(idx) if adapter else v6.initial(idx))
        else:
            from .v7 import first_screen
            if st.get("direct_inheritance"):
                from .v82 import screen as choose
                screen=choose(idx,handoff,edge.target)
            else:
                screen=first_screen(idx,handoff)
            if enhanced:
                screen=[r for r in screen if not r.get("link")]
            add(screen)
            if enhanced:
                add([idx.fragments[s.span_id] for s in extra])
            if st.get("version")=="V7.2":
                add([idx.neighbors[r["evidence_id"]] for r in screen if r["evidence_id"] in idx.neighbors][:(5 if st.get("close_review") else 3)])
    for turn in range(len(st["steps"]),min(8,model.settings.research_steps)):
        if st["stop"]:
            break
        before=list(st["records"])
        shown=list(dict.fromkeys(st["pin"][-4:]+list(pool)[-7:]+list(pool)[:4]))
        if adapter:
            shown=adapter.window(pool,shown,idx)
        visible={k:pool[k] for k in shown}
        seen={r["evidence_id"] for r in pool.values()}
        paths={}
        for name,options in [("read_page",idx.pages),("read_section",idx.sections),
                             ("read_context",[k for k,r in visible.items() if r["evidence_id"] in idx.bound]),
                             ("read_table",[k for k,r in visible.items() if r.get("location")=="table"]),
                             ("redisplay",[k for k in pool if k not in shown])]:
            for option in options:
                paths[name+":"+str(option)]=(name,str(option))
        paths.update({"anchor:"+str(n):("anchor",i) for n,i in enumerate(idx.bound,1) if i not in seen})
        if blocks and not idx.bound:
            paths.update({x:(x,"") for x in ["compare","reparse"]})
        paths={k:v for k,v in paths.items() if [v[0],norm(v[1]).casefold()] not in st["used"]}
        if blocks:
            paths["search_document"]=("search_document","")
        packet=dict(target=edge.target.title,citing=edge.paper.title,contribution=contribution[:1400],version=idx.digest,
            reference=loc.reference.model_dump() if loc.reference else None,visible=visible,schema=schema(visible,paths),
            saved={k:q["statement"] for k,q in st["records"].items()},remaining=8-turn,unresolved=st["gaps"][-6:],
            exhausted=st["used"],available=list(paths),resolve=[k for k in paths if k in ("compare","reparse")])
        if handoff is not None:
            packet["submit_ids"]=[k for k,r in visible.items() if r["evidence_id"] in idx.bound]
            packet["submission_rule"]="Only submit_ids are direct sources. Other text is context. Resolve missing references before a claim, or finish with a gap."
        reply=adapter.ask(model,packet,paths,st,idx,loc.reference,edge) if adapter else model.ask("facts_v61",packet)
        step=dict(visible=shown,before=before,errors=[],added=[],reviews=[],proposals=[],executed=False,action="invalid")
        st["steps"].append(step)
        if reply is None:
            st["stop"]="BUDGET" if model.calls>=model.budget else "TECHNICAL"
            store.put(key,st)
            break
        facts=reply.get("facts",[])
        if isinstance(facts,dict):
            facts=[facts]
        if not isinstance(facts,list) or "facts" not in reply:
            step["errors"].append("facts:list_required")
            facts=[]
        if st.get("v89"):
            from .v89 import normalize
            fixed=[normalize(q) for q in facts]
            step["field_moves"]=[dict(index=i,fields=m,raw=facts[i]) for i,(_,m) in enumerate(fixed) if m]
            facts=[q for q,_ in fixed]
            step["optional"]=reply.get("optional",[])
        step["proposals"]=facts
        details=[]
        for raw in facts:
            err,d=(adapter.review if adapter else accept)(raw,st,visible,idx,loc.reference,edge)
            details.append(d)
            step["reviews"].append(err)
        step["details"]=details
        action=reply.get("next")
        if adapter:
            action=adapter.normalize(action,reply,paths,step)
        if not isinstance(action,dict):
            action={}
        step.update(action=action.get("op","invalid"),question=action.get("question",""),where=action.get("where",""))
        bad={str(n):facts[n] for n,e in enumerate(step["reviews"]) if e and e[0].startswith("evidence:")}
        bad={n:q for n,q in bad.items() if step["reviews"][int(n)][0] not in
             {"evidence:id_text_conflict","evidence:wrong_version","evidence:unseen_id","evidence:ambiguous"}}
        if not adapter and bad and action.get("op")=="finish" and model.calls<model.budget:
            store.put(key,st)
            fix=model.ask("facts_v61",dict(repair="Return {corrections:{index:[visible IDs]}} for the same quotes only. Skip ambiguous cases.",
                    bad=bad,visible=visible,target=edge.target.title))
            step["repair"]=fix
            for n,original in bad.items():
                changes=(fix or {}).get("corrections")
                if not isinstance(changes,dict) or n not in changes:
                    continue
                proposed=changes[n]
                if not isinstance(proposed,list) or len(proposed)!=len(original["evidence"]):
                    continue
                if any(re.search(r"\bS\d+\b",old) and re.search(r"\bS\d+\b",old)[0]!=new
                       for old,new in zip(original["evidence"],proposed)):
                    continue
                updated={**original,"evidence":proposed}
                err,d=accept(updated,st,visible,idx,loc.reference,edge)
                details[int(n)]["repair_result"]=[err,d]
                if not err:
                    step.setdefault("recovered",[]).append(int(n))
        if st.get("contributions") and action.get("op")=="finish":
            from .v84 import review_close
            if review_close(st,step,min(8,model.settings.research_steps)-turn,model):
                if enhanced:
                    st["pending"]={f"P{turn+1}.{n}":dict(kind=q.get("kind"),source=q.get("source"),
                        statement=q.get("statement"),error=e[0]) for n,(q,e) in enumerate(zip(facts,step["reviews"]))
                        if e and e[0]!="duplicate_fact" and isinstance(q,dict)}
                    step["pending"]=st["pending"]
                action={"op":"review"}
        elif action.get("op")=="finish" and hasattr(adapter,"repair"):
            adapter.repair(step,st,visible,idx,loc.reference,edge,model)
        for n,errors in enumerate(step["reviews"]):
            if n not in step.get("recovered",[]):
                step["errors"].extend(errors)
                if errors:
                    st["pin"].extend(x["id"] for x in details[n].get("ids",[]))
        if st.get("close_review") and action.get("op")=="finish":
            from .v83 import reconsider
            action=reconsider(step,st,paths) or action
        try:
            tool,arg=("review","") if step.get("review_close") else command(action,paths,st["used"])
        except ValueError as exc:
            step["errors"].append("next:"+str(exc)[:120])
        else:
            step["executed"]=True
            if step.get("review_close"):
                step["action"]="review"
            elif tool=="finish":
                if st.get("pending_kinds"):
                    accepted={r["kind"] for cid,r in st["records"].items() if cid not in st["before_review"]}
                    if set(st["pending_kinds"])-accepted:
                        step["errors"].append("unresolved_at_close")
                if enhanced:
                    step["legacy_errors"]=list(step["errors"])
                    if st.get("pending") and "unresolved_at_close" in step["errors"]:
                        step["errors"].remove("unresolved_at_close")
                    if st.get("v88"):
                        from .v88 import settle
                        settle(st,step,reply)
                    else:
                        v87.settle(st,step,reply)
                if st["records"]:
                    st["stop"]="PARTIAL" if step["errors"] else "FINISHED"
                else:
                    st["stop"]="REJECTED" if any(x["proposals"] for x in st["steps"]) else "ABSTAIN"
            else:
                st["used"].append([tool,norm(str(arg)).casefold()])
                if tool in ("read_context","read_table"):
                    arg=pool[arg]["evidence_id"]
                step["actual"]=[tool,arg]
                if tool=="redisplay":
                    st["pin"].append(arg)
                    step["redisplayed"]=arg
                elif tool=="anchor":
                    step["added"]=add([idx.fragments[arg]])
                    if st.get("close_review") and arg in idx.neighbors:
                        step["added"]+=add([idx.neighbors[arg]])
                elif tool in ("compare","reparse"):
                    candidate=v6.find_location(blocks,edge,tool)
                    if candidate.excerpts:
                        st["binding"]=tool
                        loc=candidate
                        idx=v6.DocumentIndex(document,blocks,loc)
                        step["added"]=add(adapter.initial(idx) if adapter else v6.initial(idx))
                else:
                    step["added"]=add(idx.read(tool,arg,seen))
        if adapter:
            adapter.feedback(step,st)
        step["after"]=list(st["records"])
        step["new"]=sorted(set(step["after"])-set(before))
        step["revised"]=sorted(set(before)-set(step["after"]))
        step["related"]=[k for k in step["added"] if pool[k]["evidence_id"] in idx.bound]
        step["progress"]="FACT" if step["new"] else "ANCHOR" if step["related"] else "TEXT" if step["added"] else "NONE"
        st["gaps"]=(st["gaps"]+step["errors"]+([step["question"]] if not step["new"] and step["question"] else []))[-6:]
        step["unresolved"]=st["gaps"][:]
        if not adapter and not st["stop"] and turn and all(not x["executed"] and not x.get("new") for x in st["steps"][-2:]):
            st["stop"]="NO_PROGRESS"
        store.put(key,st)
    compatible={k:q for k,q in st["records"].items() if q["kind"] in BEHAVIORS}
    combined=findings(compatible,idx)
    stop=st["stop"] or "LIMIT_REACHED"
    record=dict(evidence_id=edge.evidence_id,level=5,initial=loc.reason,stop=stop,reason=stop,steps=st["steps"],
                claims=list(st["records"].values()),issues=st["gaps"],pdf=idx.digest,source=document.url if document else "",
                identity="unknown",independence="unknown",evidence_map=pool,revisions=st["revisions"],review_returns=0,
                review_return_step=0,reached_step_limit=len(st["steps"])>=8)
    if hasattr(adapter,"finalize"):
        adapter.finalize(record)
    store.put("research:"+edge.evidence_id,record)
    store.event("research_result",record)
    return document,loc.excerpts,loc.reference,combined,stop
