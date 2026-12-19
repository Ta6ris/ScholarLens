"""Single decision-maker. Immutable version-local evidence and independent fact admission."""
import hashlib
import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from .claims import BEHAVIORS, findings, anchored_quote
from .research_runtime import find_location
from .research_state import DocumentIndex


class Fact(BaseModel, extra="forbid"):
    kind: Literal[tuple(BEHAVIORS)]
    evidence: list[str] = Field(min_length=1)
    statement: str = Field(min_length=6, max_length=500)
    beneficiary: Literal["target", "citing", "other"] | None = None
    advantage: str = ""
    modification: str = ""
    clause: str = ""
    joint: bool = False
    revises: str = ""
    object: str = ""


class Action(BaseModel, extra="forbid"):
    op: Literal["read", "resolve", "finish"]
    where: str = ""
    question: str = ""


class Reply(BaseModel):
    facts: list[Fact]
    next: Action


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# Conservative admissibility checks; these are evidence requirements, not a classifier.
CUES = {
    "PROTOCOL_REUSE": r"protocol|following|same (?:evaluation|setting|procedure)",
    "CODE_REUSE": r"code|implementation|repository",
    "MODEL_REUSE": r"model|checkpoint|pre.?trained|weights",
    "DATASET_REUSE": r"dataset|corpus|data\b|benchmark",
    "COMPONENT_REUSE": r"module|component|encoder|decoder|backbone",
    "BENCHMARK_COMPARISON": r"baseline|compar|evaluat|versus|outperform|better|results|benchmark",
    "BASELINE_RETRAINING": r"(?:we|our).{0,55}\b(?:re)?train",
    "PERFORMANCE_VALIDATION": r"replicat|reproduc|validat|confirm",
    "NEGATIVE_EVALUATION": r"limit|poor|fail|lack|weak|inferior|unreliable|worse|struggl",
    "NEGATIVE_CITATION": r"limit|poor|fail|lack|weak|inferior|unreliable|worse|struggl",
}


def check(f, visible, index, reference):
    if not reference:
        return "reference:unmatched"
    if any(k not in visible or visible[k]["document_id"] != index.digest for k in f.evidence):
        return "evidence:unseen_or_version"
    first = visible[f.evidence[0]]
    span = index.bound.get(first["evidence_id"])
    if not span or not span.anchor or not any(a and a in span.quote for a in span.anchor.split("; ")):
        return "evidence:first_id_requires_bound_marker"
    if span.location != "body" and f.kind != "BENCHMARK_COMPARISON":
        return "evidence:need_body"
    text = anchored_quote(span)
    if not text:
        return "evidence:missing_anchored_quote"
    if span.marker_grouped and not f.joint:
        if len(f.clause)<12 or f.clause not in text or not any(
                a and a in f.clause for a in span.anchor.split("; ")) or re.search(
                    r"\[\d+\s*[,\-–]|;\s*[^)]*\d{4}", f.clause):
            return "clause:need_separable_target_and_marker_or_joint"
        text = f.clause
    if f.kind == "POSITIVE_EVALUATION":
        if f.beneficiary != "target":
            return "beneficiary:target_required"
        if len(f.advantage.strip()) < 4 or f.advantage not in text:
            return "advantage:exact_target_advantage_required"
        if re.search(r"\b(?:our|we|proposed)\b.{0,80}(?:better|outperform|improv|surpass)|outperformed by", text, re.I):
            return "beneficiary:competing_system"
        if not re.search(r"best|strong|excel|superior|faster|fastest|effective|improv|robust|accurate|efficient|better|outperform|state.of.the.art", f.advantage, re.I):
            return "advantage:explicit_evaluation_required"
    if f.kind in CUES and not re.search(CUES[f.kind], text, re.I):
        return "kind:missing_behavior_support"
    if f.kind.endswith("_REUSE") or f.kind.startswith("METHOD_"):
        if not re.search(r"\b(?:we|our|this (?:paper|work|study)|following|using)\b|is (?:used|adopted)", text, re.I):
            return "actor:need_current_paper"
        if not re.search(r"\b(?:adopt|utiliz|employ|use[ds]?\b|using|follow|reus|build|implement|based on|extend|modify|incorporat|leverag|integrat)", text, re.I):
            return "kind:comparison_is_not_use"
        if re.search(r"\b(?:not|never|without)\s+(?:use|using|adopt|employ)",text,re.I):
            return "kind:negated_use"
        if f.kind.startswith("METHOD_") and re.search(r"same (?:evaluation )?protocol",text,re.I):
            return "kind:protocol_only"
    if f.kind=="METHOD_EXTENSION" and (len(f.modification)<6 or not any(
            f.modification in visible[k]["text"] for k in f.evidence) or not re.search(
                r"replac|extend|modif|add|chang|introduc|reformulat|adapt",f.modification,re.I)):
        return "modification:need_exact_change_else_record_supported_adoption"


def initial(index):
    chosen = []
    pool = list(index.bound.values())
    while pool and len(chosen)<4:
        s = max(pool,key=lambda x:(x.section not in {a.section for a in chosen},
                                    bool(re.search("method|experiment|result|evaluation",x.section,re.I)),
                                    x.location not in {a.location for a in chosen}))
        chosen.append(s)
        pool = [x for x in pool if x.block != s.block and x.quote not in s.quote and s.quote not in x.quote]
    return [index.fragments[x.span_id] for x in chosen]


def issues(exc):
    return [".".join(map(str,e["loc"]))+":"+e["msg"] for e in exc.errors()[:4]]


def admit(raw, state, visible, index, ref, edge):
    try:
        f = Fact.model_validate(raw)
    except ValidationError as exc:
        return issues(exc)
    problem = check(f, visible, index, ref)
    if problem:
        key = digest([edge.evidence_id,index.digest,f.kind,f.object,sorted(f.evidence),problem])
        if key in state["rejected"]:
            return [problem, "blocked:read_new_evidence_or_leave_unknown"]
        state["rejected"].append(key)
        return [problem]
    return persist(f,state,visible,index,edge)


def persist(f,state,visible,index,edge):
    fragments = [visible[k] for k in dict.fromkeys(f.evidence)]
    ids = [x["evidence_id"] for x in fragments]
    anchor = fragments[0]
    scope = "joint" if f.joint else "decomposed" if anchor.get("grouped") else "unique"
    cid = "C-"+digest([edge.evidence_id,index.digest,f.kind,f.object,sorted(ids),scope])[:20]
    records = state["records"]
    if cid in records:
        return ["duplicate_fact"]
    if f.revises:
        old = records.get(f.revises)
        if not old or not set(ids)-set(old["supporting_evidence_ids"]):
            return ["revises:need_prior_and_new_evidence"]
        state["revisions"].append(dict(previous=old, replacement=cid, reason=f.statement, evidence=ids))
        del records[f.revises]
    records[cid] = dict(**f.model_dump(),claim_id=cid,anchor_id=ids[0],proof=anchored_quote(index.bound[ids[0]]),
        page=anchor["page"], supporting_evidence_ids=ids, evidence_fragments=fragments,
        attribution_scope=scope, reason=f.statement, action=f.statement, contribution=f.statement,
        limitations=[], verification_status="VERIFIED", verification_method="single_agent_local_checks",
        target_work_id=edge.target.key,citing_work_id=edge.paper.key)
    return []


def investigate(edge, scholarly, model, document, blocks, tried, contribution):
    store = model.store
    loc = find_location(blocks,edge)
    index = DocumentIndex(document,blocks,loc)
    key = "v6:"+digest([edge.model_dump(),index.digest,contribution,model.settings.openai_model,
                        model.settings.research_steps,Reply.model_json_schema(),list(index.bound)])
    state = store.get(key) or dict(steps=[],records={},revisions=[],rejected=[],visible={},seen=[],
                                  feedback=[],stalled=0,repaired=False,stop="",reason="")
    if state.get("binding"):
        loc=find_location(blocks,edge,state["binding"])
        index=DocumentIndex(document,blocks,loc)
    visible = state["visible"]
    def add(rows):
        added = []
        for r in rows:
            if r["evidence_id"] not in state["seen"]:
                state["seen"].append(r["evidence_id"])
                short = "S"+str(len(visible)+1)
                visible[short] = r
                added.append(short)
        return added
    if not visible:
        add(initial(index))
    for turn in range(len(state["steps"]), min(8,model.settings.research_steps)):
        if state["stop"]:
            break
        unseen = [k for k in index.bound if k not in state["seen"]]
        options = {"read_page":index.pages,"read_section":index.sections,
                   "read_context":[k for k,r in visible.items() if r["evidence_id"] in index.bound],
                   "read_table":[k for k,r in visible.items() if r.get("location")=="table"]}
        paths = {tool+":"+str(arg):(tool,arg) for tool,values in options.items() for arg in values}
        paths.update({"anchor:"+str(n):("anchor",ident) for n,ident in enumerate(index.bound,1) if ident in unseen})
        if not index.bound and blocks:
            paths.update({a:(a,"") for a in ("compare","reparse")})
        used = {s.get("where") for s in state["steps"] if s.get("executed")}
        paths = {k:v for k,v in paths.items() if k not in used}
        window = list(visible)
        show = list(dict.fromkeys(window[:4]+window[-7:] if turn else window))
        current = {k:visible[k] for k in show}
        packet = dict(schema=Reply.model_json_schema(), target=edge.target.title, contribution=contribution[:1400],
            citing=edge.paper.title,year=edge.paper.year,version=index.digest,
            reference=loc.reference.model_dump() if loc.reference else None,gap=loc.reason,
            visible={k:{a:r.get(a) for a in ("text","page","section","anchor","grouped","location")} for k,r in current.items()},
            unread_anchors=len(unseen),options=dict(finish=True,
                read=[k for k,v in paths.items() if v[0] not in ("compare","reparse")]+(["search_document:keyword"] if blocks else []),
                resolve=[k for k in paths if k in ("compare","reparse")]),
            saved={k:q["statement"] for k,q in state["records"].items()}, feedback=state["feedback"][-6:],
            steps_left=min(8,model.settings.research_steps)-turn)
        before = set(state["records"])
        step = dict(visible=show,options=packet["options"],executed=False,errors=[],before=sorted(before),action="invalid")
        reply = model.ask("facts_v6",packet)
        if reply is None:
            state.update(stop="LIMIT_REACHED" if model.calls>=model.budget else "MODEL_ERROR",reason="request_or_parse_failure")
            step["errors"].append(state["reason"])
            state["steps"].append(step)
            store.put(key,state)
            break
        facts = reply.get("facts")
        if isinstance(facts,dict):
            facts=[facts]
        if not isinstance(facts,list):
            step["errors"].append("facts:list_required")
            facts=[]
        step["proposals"]=facts
        step["reviews"]=[admit(raw,state,current,index,loc.reference,edge) for raw in facts]
        step["errors"].extend(e for errors in step["reviews"] for e in errors)
        action = reply.get("next")
        if action=="finish":
            action={"op":"finish"}
        try:
            a=Action.model_validate(action)
        except ValidationError as exc:
            step["errors"].extend(issues(exc))
            a=None
            if not state["repaired"] and not any(x.get("attempt",1)>1 for x in store.events("llm")):
                state["repaired"]=True
                store.put(key,state)
                fix=model.ask("facts_v6",dict(repair="Only correct next syntax. Never infer missing facts.",next=action,
                                                schema=Reply.model_json_schema(),options=packet["options"]))
                try:
                    a=Action.model_validate((fix or {}).get("next"))
                except ValidationError as err:
                    step["errors"].extend(issues(err))
        gained=[]
        if a:
            step.update(action=a.op,where=a.where,question=a.question)
            if a.op=="finish":
                state.update(stop="FINISHED",reason=a.question or "finish")
                step["executed"]=True
            else:
                tool,arg=paths.get(a.where,("", ""))
                if a.where.startswith("search_document:") and a.where[16:].strip() and blocks and a.where not in used:
                    tool,arg="search_document",a.where[16:]
                if not tool or (a.op=="resolve") != (tool in ("compare","reparse")):
                    step["errors"].append("next.where:choose_unused_option")
                else:
                    step["executed"]=True
                    if tool=="anchor":
                        gained=add([index.fragments[arg]])
                    elif a.op=="resolve":
                        candidate=find_location(blocks,edge,tool)
                        if candidate.excerpts:
                            loc=candidate
                            index=DocumentIndex(document,blocks,loc)
                            state["binding"]=tool
                            gained=add(initial(index))
                    else:
                        if tool in {"read_context","read_table"}:
                            arg=visible[arg]["evidence_id"]
                        gained=add(index.read(tool,str(arg),set(state["seen"])))
        step.update(added=gained,after=sorted(state["records"]))
        progress=bool(gained or set(state["records"])-before)
        step["progress"]="FINISH" if state["stop"] else "NEW_EVIDENCE" if progress else "NO_PROGRESS"
        state["steps"].append(step)
        state["stalled"]=0 if progress else state["stalled"]+1
        state["feedback"]=step["errors"]+([] if progress or state["stop"] else ["No new evidence. Try a different path or finish."])
        if not state["stop"] and state["stalled"]>=2 and (not paths or all(
                not s["executed"] or s["where"]==step.get("where") for s in state["steps"][-2:])):
            state.update(stop="NO_PROGRESS",reason="repeated failure")
        store.put(key,state)
    combined=findings(state["records"],index)
    record=dict(evidence_id=edge.evidence_id,level=5,initial=find_location(blocks,edge).reason,
        stop=state["stop"] or "LIMIT_REACHED",reason=state["reason"] or "step_limit",
        steps=state["steps"],claims=list(state["records"].values()),issues=state["feedback"],
        pdf=index.digest,source=document.url if document else "",identity="unknown",independence="unknown",
        evidence_map=visible,revisions=state["revisions"],review_returns=0,review_return_step=0,
        reached_step_limit=len(state["steps"])>=min(8,model.settings.research_steps))
    store.put("research:"+edge.evidence_id,record)
    store.event("research_result",record)
    return document,loc.excerpts,loc.reference,combined,record["reason"]
