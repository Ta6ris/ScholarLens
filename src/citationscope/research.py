"""Bounded researcher with PDF-grounded claims and independent review."""
from .binding import recover
from .fulltext import clean, fallback_links, try_links
from .locator import entries, locate_detail, Location
from .models import Decision, Finding, Kind

KINDS = {k.function:k for k in Kind if k != Kind.UNKNOWN}
DIRECT = {Kind.ADOPTION, Kind.EXTENSION, Kind.VALIDATION, Kind.RESOURCE}


def grounded(c, span, level):
    if not span or not all(isinstance(v,str) for v in c.values()):
        return False
    k = KINDS.get(c.get("kind"))
    quote = c.get("proof", "")
    if level>=5:
        if k==Kind.PRAISE and (c.get("actor")!="current" or c.get("role")!="discussion"
                               or c.get("beneficiary")!="target" or not c.get("attribute","").strip()):
            return False
        if c.get("role")=="retraining" and (len(c.get("support","").strip())<12
                                              or c["support"] not in span.context):
            return False
    return bool(k and 12 <= len(quote.strip()) <= len(quote) <= 300 and quote in span.quote
                and any(a and a in quote for a in span.anchor.split("; "))
                and (span.location=="body" or k==Kind.BASELINE)
                and not (span.marker_grouped and k not in {Kind.BASELINE,Kind.BACKGROUND})
                and c.get("actor") in {"current","other"}
                and c.get("object") in {"method","model","dataset","code","theory","protocol"}
                and c.get("role") in {"backbone","extension","evaluation","retraining","comparison","discussion"}
                and (k not in DIRECT or c["actor"]=="current" and c["role"] not in {"discussion","comparison","retraining"})
                and (c["role"]!="retraining" or k==Kind.BASELINE and c["actor"]=="current")
                and all(c.get(a,"").strip() for a in ["reason","action","contribution"])
                and (level<3 or c.get("alternative","").strip()))


def read(blocks, spans, tool, arg):
    if tool=="context":
        s = spans.get(arg)
        return [{"page":s.page,"text":s.context[:2400]}] if s else []
    hits = []
    for b in blocks:
        text = clean(b.text)
        pos = text.casefold().find(arg.casefold())
        if ((tool=="page" and str(b.page)==arg) or (tool=="section" and arg.casefold() in b.section.casefold())
                or (tool=="search" and pos>=0)) and arg:
            hits.append(dict(page=b.page,section=b.section,text=text[max(0,pos-260):max(0,pos-260)+750]))
    return hits[:7]


def reviewed(model, state, valid, spans):
    packet = dict(target=state["target"], citing=state["citing"], observations=state["observations"],countercheck=state.get("countercheck",[]),
                  claims=[dict(index=i,kind=c["kind"],proof=c["proof"],role=c["role"],actor=c["actor"],
                               object=c["object"],support=c.get("support",""),attribute=c.get("attribute",""),context=spans[c["span"]].context[:1600]) for i,c in enumerate(valid)])
    result = model.ask("research_review",packet)
    rows = (result or {}).get("reviews")
    if not isinstance(rows,list):
        return None, ["review_unavailable"]
    if state.get("strict") and any(
            c["kind"]=="POSITIVE_EVALUATION" and any(isinstance(x,dict) and x.get("index")==i
            and x.get("verdict")=="accept" and not x.get("beneficiary") for x in rows)
            for i,c in enumerate(valid)):
        # A missing attribution field is a schema failure, not a negative verdict.
        retry = model.ask("research_review",{**packet,"schema_error":
          "每个评价的 reviews 对象必须显式包含 beneficiary 字段，只能是 target 或 other。请独立复核。"})
        if isinstance((retry or {}).get("reviews"),list):
            rows = retry["reviews"]
    accepted, issues = [], []
    for i,c in enumerate(valid):
        matches = [v for v in rows if isinstance(v,dict) and v.get("index")==i]
        check = matches[0] if len(matches)==1 else {}
        proof = check.get("proof")
        if (check.get("verdict")=="accept" and isinstance(proof,str)
                and len(proof.strip())>=12 and (proof in c["proof"] or (
                    c["role"]=="retraining" and proof in c.get("support","")
                    and c["support"] in spans[c["span"]].context))):
            if state.get("strict") and c["kind"]=="POSITIVE_EVALUATION" and check.get("beneficiary")!="target":
                issues.append(dict(span=c["span"],kind=c["kind"],verdict="reject",issue="评价对象未独立核实"))
                continue
            accepted.append(c)
        else:
            issues.append(dict(span=c["span"],kind=c["kind"],verdict=check.get("verdict"),
                               issue=str(check.get("issue","无有效复核依据"))[:350]))
    return accepted, issues


def investigate(edge, scholarly, model, document, blocks, tried, contribution):
    store, level = model.store, model.settings.research_level
    key = edge.evidence_id
    loc = locate_detail(blocks,edge.target,expanded=True,relaxed=True) if document else Location([],None,"no_pdf")
    initial = loc.reason
    seen, history, issues, accepted = set(), [], [], []
    stop, reason = "LIMIT_REACHED","达到调查保护上限"
    state = dict(strict=level>=5, target=edge.target.title, citing=edge.paper.title, contribution=contribution[:800],
                 kinds=list(KINDS), observations=history)
    for step in range(model.settings.research_steps):
        spans = {s.span_id:s for s in loc.excerpts}
        order = sorted(spans.values(),key=lambda s:(s.location!="body",s.marker_grouped,len(s.quote)>500))
        tools = ["stop"]
        if blocks and (loc.reference or level<2):
            tools += ["search","page","section"]
        if spans:
            tools += ["context","submit"]
        if level>=2 and not spans:
            state["binding_required"] = "没有绑定片段。必须先选择 compare 或 reparse 核对参考文献，不能用搜索材料替代原文。"
            if not store.get("fixed_document:" + key):
                tools += ["alternate"]
            if blocks:
                tools += ["compare","reparse"]
        if step==model.settings.research_steps-1 or ("stalled","") in seen:
            tools = ["submit","stop"] if spans else ["stop"]
        if level>=3 and spans:
            state["countercheck"] = [dict(page=b.page,section=b.section,text=clean(b.text)[:500])
                for b in blocks if not b.reference and len(b.text)>90 and
                any(w in clean(b.text).lower() for w in ("we collected","we train","we follow","we evaluate",
                  "we use","in this study","data source","our dataset","our experiments"))][:9]
        if spans:
            state.pop("binding_required",None)
        state.update(remaining=model.settings.research_steps-step, verified=[(x["kind"],x["span"]) for x in accepted],tools=tools, problem=loc.reason,ref_count=len(entries(blocks)),feedback=issues,
                     sections=list(dict.fromkeys(b.section for b in blocks))[:35],
                     passages=[dict(id=s.span_id,text=s.quote[:800],anchors=s.anchor,page=s.page,
                                    grouped=s.marker_grouped,context=s.context[:650] if level>=5 else "") for s in order[:32]])
        reply = model.ask("research",state)
        if not reply:
            stop = "LIMIT_REACHED" if model.calls>=model.budget else "TOOL_FAILURE"
            reason = "模型请求未完成"
            break
        action, arg = str(reply.get("action","")),str(reply.get("arg","")).strip()[:130]
        obs = dict(action=action,arg=arg,question=str(reply.get("question",""))[:250])
        token = (action,arg.casefold() if action in {"search","section","page","context"} else "")
        if action not in tools or (token in seen and action not in {"submit","stop"}):
            obs["error"] = "不可用或重复动作，请尝试其他路径或停止"
        elif action=="stop":
            why = str(reply.get("reason","")).strip()
            if why and (seen or not blocks and level==1):
                if (level>=5 and spans and not accepted and step+1<model.settings.research_steps
                        and ("stop_review","") not in seen):
                    seen.add(("stop_review",""))
                    check = model.ask("stop_review",dict(target=state["target"],citing=state["citing"],
                                      reason=why[:750],passages=state["passages"]))
                    if (check and check.get("verdict")=="investigate"
                            and str(check.get("span")) in spans and check.get("issue")):
                        issues = [dict(span=check["span"], issue=str(check["issue"])[:380])]
                        history.append(dict(action="stop_review",reason=why[:450],feedback=issues))
                        continue
                stop = str(reply.get("status"))
                if stop not in {"CONFLICTING_EVIDENCE","INSUFFICIENT_EVIDENCE","ACCESS_BLOCKED"}:
                    stop = "INSUFFICIENT_EVIDENCE"
                reason = why[:500]
                break
            obs["error"] = "请先尝试可行补救，并说明缺失材料"
        elif action=="submit":
            claims = reply.get("claims")
            valid = [c for c in claims[:12] if isinstance(c,dict) and isinstance(c.get("span"),str)
                     and grounded(c,spans.get(c["span"]),level)] if isinstance(claims,list) else []
            if not valid:
                issues = ["没有通过字段或原文校验的主张，请核查 id、逐字引文、标记、主体和竞争性解释"]
                obs["error"] = issues[0]
            else:
                checked, issues = reviewed(model,state,valid,spans) if level>=4 else (valid,[])
                store.event("research_review",dict(evidence_id=key,claims=valid,issues=issues))
                if checked is None:
                    stop,reason = "TOOL_FAILURE","复核未完成"
                    break
                accepted.extend(checked)
                obs["review"] = issues
                if accepted and not any(v.get("verdict")!="reject" for v in issues):
                    stop,reason = "VERIFIED","主张经核查"
                    break
        elif action=="alternate":
            doc, fresh = try_links(edge.paper,fallback_links(edge.paper,scholarly),scholarly,tried)
            if doc:
                document, blocks = doc, fresh
                loc = locate_detail(blocks,edge.target,expanded=True,relaxed=True)
            obs["result"] = loc.reason or "located"
        elif action in {"compare","reparse"}:
            trial = recover(blocks,edge.target,action)
            if trial.reference:
                loc = trial
            obs["result"] = trial.reason or "located"
            if trial.reference:
                obs["binding"] = trial.reference.text[:400]
        else:
            obs["hits"] = read(blocks,spans,action,arg)
        if action in tools and action not in {"stop","submit"}:
            seen.add(token)
        if level>=5 and len(history)>0 and obs.get("error") and history[-1].get("error"):
            issues = ["连续无进展，请提交已有证据或说明不足"]
            seen.add(("stalled",""))
        history.append(obs)
        store.decision(Decision(trigger="research_step",observation=obs["question"] or loc.reason or "核实引用",
                       action=action or "invalid",tool=action or "invalid",result=str(obs)[:450],
                       decision="依据工具结果继续调查",evidence_ids=[key]))
    if accepted and stop!="VERIFIED":
        reason = "部分主张通过，其余调查未完成。" + reason
    findings, ledger = [], []
    for c in accepted:
        s = spans[c["span"]]
        f = Finding(label=KINDS[c["kind"]],span_id=s.span_id,quote=c["proof"],reason=c["reason"][:500],
                    confidence=.8 if level<4 else .9,source="llm",target_contribution=c["contribution"][:600],
                    citing_action=c["action"][:600])
        if f.finding_id not in {x.finding_id for x in findings}:
            findings.append(f)
            ledger.append({**c,"page":s.page,"finding_id":f.finding_id})
    record = dict(evidence_id=key,level=level,initial=initial,stop=stop,reason=reason,
                  steps=history,claims=ledger,issues=issues,independence=edge.author_overlap,
                  pdf=document.sha256 if document else "",source=document.url if document else "")
    store.decision(Decision(trigger="research_stop",observation=initial or "正文引用已定位",action="结束本次调查",
                   tool="research",result=reason,decision=stop,evidence_ids=[key]))
    store.put("research:"+key,record)
    store.event("research_result",record)
    return document,loc.excerpts,loc.reference,findings,reason

