"""Execute one bounded, resumable relation investigation."""
from dataclasses import asdict
import json

from .binding import recover
from .claims import BEHAVIORS, findings, review, validate
from .fulltext import fallback_links, read_document, try_links
from .html_reading import public_article_urls, read_article
from .locator import Location, locate_detail
from .models import Document, Finding, normalized
from .research_state import DocumentIndex, READ_TOOLS, ResearchState, fingerprint
from .store import timestamp

STOPS = {"VERIFIED", "PARTIALLY_VERIFIED", "REFUTED", "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE",
         "ACCESS_BLOCKED", "TOOL_FAILURE", "NO_PROGRESS", "LIMIT_REACHED"}


def find_location(blocks, edge, method=""):
    if not blocks:
        return Location([], None, "no_pdf")
    return (recover(blocks, edge.target, method) if method in {"compare", "reparse"} else
            locate_detail(blocks, edge.target, expanded=True, relaxed=True))


def load_state(store, edge, document, blocks):
    previous = store.get("research_checkpoint:" + edge.evidence_id) or {}
    if previous.get("document"):
        saved = Document.model_validate(previous["document"])
        cached = read_document(saved, edge.paper, store,
                               order="geometric" if previous.get("binding") == "reorder" else "columns")
        if cached:
            document, blocks = saved, cached
    if previous.get("document") != (document.model_dump() if document else None):
        previous = {}
    state = ResearchState(edge.evidence_id)
    for key, value in previous.get("state", {}).items():
        if key == "attempts":
            value = {tuple(x) for x in value}
        if key == "observed":
            value = set(value)
        setattr(state, key, value)
    return state, document, blocks, previous.get("binding", "")


def checkpoint(store, edge, state, document, binding):
    data = asdict(state)
    data["observed"] = sorted(state.observed)
    data["attempts"] = sorted(state.attempts)
    store.put("research_checkpoint:" + edge.evidence_id, {
        "document": document.model_dump() if document else None, "binding": binding, "state": data})


def submit(model, edge, state, index, proposed, multi):
    if not isinstance(proposed, list) or not proposed:
        return [{"code": "no_claims_submitted"}], False
    records, issues = [], []
    if multi:
        for raw in proposed[:12]:
            record, errors = validate(raw, index, state, edge)
            issues.extend(errors)
            if record and record["claim_id"] not in state.claims:
                records.append(record)
        if not records:
            return issues or [{"code": "no_new_claims"}], False
        reviewed = review(model, edge, records, index, state=state)
        rows = (reviewed or {}).get("claim_reviews")
        if not isinstance(rows, list):
            return issues + [{"code": "review_unavailable"}], False
        for record in records:
            matches = [r for r in rows if isinstance(r, dict) and r.get("claim_id") == record["claim_id"]]
            check = matches[0] if len(matches) == 1 else {}
            support = check.get("evidence_id")
            excerpt = check.get("proof")
            if (check.get("verdict") != "accept" or not isinstance(support, str) or support not in record["supporting_evidence_ids"]
                    or not isinstance(excerpt, str) or len(excerpt.strip()) < 12
                    or excerpt not in index.fragments[support]["text"]
                    or check.get("actor") != record["actor"] or check.get("attribution_scope") != record["attribution_scope"]
                    or record["kind"] == "POSITIVE_EVALUATION" and check.get("beneficiary") != "target"
                    or record["kind"] == "BASELINE_RETRAINING" and support == record["anchor_id"]):
                issues.append({"code": "claim_rejected", "claim_id": record["claim_id"],
                               "issue": str(check.get("issue", ""))[:400]})
                continue
            prior = state.claims.get(record["revises"])
            if prior:
                if check.get("revision_supported") is not True or not str(check.get("issue", "")).strip():
                    issues.append({"code": "revision_not_supported", "claim_id": record["claim_id"]})
                    continue
                model.store.event("claim_revision", {"evidence_id": edge.evidence_id, "at": timestamp(),
                                  "previous": prior, "replacement": record, "review": check})
                del state.claims[prior["claim_id"]]
            record.update(verification_status="VERIFIED", review=check, accepted_step=len(state.history) + 1)
            state.claims[record["claim_id"]] = record
        return issues, any(r["claim_id"] in state.claims for r in records)
    from .research import grounded, reviewed
    valid = [c for c in proposed[:12] if isinstance(c, dict) and isinstance(c.get("span"), str)
             and grounded(c, index.bound.get(c["span"]), 5)]
    if not valid:
        return [{"code": "claim_or_quote_invalid"}], False
    accepted, issues = reviewed(model, dict(strict=True, target=edge.target.title, citing=edge.paper.title,
                                           observations=state.history[-3:]), valid, index.bound)
    if accepted is None:
        return [{"code": "review_unavailable"}], False
    before = len(state.claims)
    for item in accepted:
        span = index.bound[item["span"]]
        finding = Finding(label=BEHAVIORS[item["kind"]], span_id=span.span_id, quote=item["proof"], reason=item["reason"][:500],
                          confidence=.9, source="llm", target_contribution=item["contribution"], citing_action=item["action"])
        state.claims[finding.finding_id] = {**item, "finding_id": finding.finding_id, "page": span.page,
                                           "finding": finding.model_dump(mode="json")}
    return issues, len(state.claims) > before


def unused_paths(index, state, action):
    if action == "read_page":
        options = [str(number) for number in index.pages]
    elif action == "read_section":
        options = index.sections
    elif action == "read_context":
        options = list(index.bound)
    elif action == "read_table":
        options = [s.span_id for s in index.bound.values() if s.location == "table"]
    else:
        return None
    return [arg for arg in options if fingerprint(action, arg, index.digest, state.subject) not in state.attempts]


def completion_result(reply):
    if not isinstance(reply, dict):
        return None
    wrapped = ("completeness_review", "completeness_evaluation", "completeness_analysis", "completeness", "completeness_eval",
               "completeness_report", "overall_assessment", "omissions", "completeness_check")
    candidates = [reply] + [reply[key] for key in wrapped if isinstance(reply.get(key), dict)]
    results = []
    for body in candidates:
        verdict = body.get("verdict", body.get("completeness_verdict", body.get("recommendation")))
        if not isinstance(verdict, str) or verdict.strip().upper() not in {"ACCEPT", "REJECT", "INVESTIGATE"}:
            continue
        normalized_body = {**body, "verdict": verdict.strip().upper()}
        if any(key in body and not isinstance(body[key], list) for key in (
                "potential_missing_claims", "unresolved_questions", "evidence_conflicts")):
            return None
        results.append(normalized_body)
    if not results or len({body["verdict"] for body in results}) != 1:
        return None
    selected = results[0].copy()
    for body in results[1:]:
        for key in ("potential_missing_claims", "unresolved_questions", "evidence_conflicts"):
            if body.get(key) and selected.get(key) and body[key] != selected[key]:
                return None
            if body.get(key):
                selected[key] = body[key]
    return selected


def completion(model, edge, state, index, reason, multi):
    if multi:
        result = review(model, edge, list(state.claims.values()), index, completeness=True, state=state)
        check = completion_result(result)
        if check is None:
            repaired = review(model, edge, list(state.claims.values()), index, completeness=True, state=state,
                              response_shape_retry=True)
            check = completion_result(repaired)
        elif "verdict" not in result:
            model.store.event("completion_envelope_recovered", {"evidence_id": edge.evidence_id,
                                                                "verdict": check["verdict"]})
        if check is None:
            return None
        questions = check.get("potential_missing_claims") or []
        if not isinstance(questions, list):
            return None
        issues = [str(q["question"])[:320] for q in questions[:6] if isinstance(q, dict) and q.get("question")
                  and (isinstance(q.get("evidence_id"), str) and q["evidence_id"] in index.fragments
                       or q.get("section") in index.sections)]
        conflicts = check.get("evidence_conflicts")
        if isinstance(conflicts, list):
            state.contradictions.extend(str(x)[:300] for x in conflicts[:6])
        return check, issues if check["verdict"] in {"INVESTIGATE", "REJECT"} else []
    check = model.ask("stop_review", dict(target=edge.target.title, citing=edge.paper.title, reason=reason,
                      passages=[dict(id=s.span_id, text=s.quote, context=s.context[:500], page=s.page)
                                for s in list(index.bound.values())[:24]]))
    if not check:
        return None
    issues = [str(check["issue"])[:320]] if (check.get("verdict") == "investigate"
              and check.get("span") in index.bound and check.get("issue")) else []
    return check, issues


def normalize_reply(reply):
    """Recover explicit unwrapped proposals without bypassing the claim validator."""
    if "action" in reply:
        return reply
    if isinstance(reply.get("claims"), list) and reply["claims"]:
        return {**reply, "action": "submit"}
    stop = reply.get("stop", reply)
    if (isinstance(stop, dict) and isinstance(stop.get("reason"), str)
            and isinstance(stop.get("status"), str) and stop["status"] in STOPS):
        return {**stop, "action": "stop"}
    return reply


def investigate(edge, scholarly, model, document, blocks, tried, contribution):
    store, settings = model.store, model.settings
    multi = settings.mechanism("claims")
    progress_enabled = settings.mechanism("progress")
    state, document, blocks, binding = load_state(store, edge, document, blocks)
    if state.history and state.history[-1].get("terminal") == "TOOL_FAILURE":
        state.history.pop()
    fixed = store.get("fixed_document:" + edge.evidence_id)
    loc = find_location(blocks, edge, binding)
    initial = loc.reason
    index = DocumentIndex(document, blocks, loc)
    article_urls = [] if fixed else public_article_urls(edge.paper)
    context_keys = {x[1] for x in state.attempts if x[0] == "read_context"}
    for anchor in index.bound:
        if normalized(anchor) in context_keys:
            index.read("read_context", anchor, set())
    stop, reason = "LIMIT_REACHED", "达到调查步数上限"
    terminal = state.history[-1] if state.history and state.history[-1].get("terminal") else None
    if terminal:
        stop, reason = terminal["terminal"], terminal["stop_reason"]
    remaining_steps = len(state.history) if terminal else settings.research_steps
    for step in range(len(state.history), remaining_steps):
        allowed = ["stop"]
        if index.bound:
            allowed.extend(["submit", "read_context"])
            if any(s.location == "table" for s in index.bound.values()):
                allowed.append("read_table")
        if blocks:
            allowed.extend(["search_document", "read_page"])
            if index.sections:
                allowed.append("read_section")
            if not index.bound:
                allowed.extend(["compare", "reparse", "reorder"])
        if not state.claims and not fixed:
            allowed.append("alternate")
        articles = [url for url in article_urls if fingerprint("read_html", url, index.digest, state.subject) not in state.attempts]
        if articles:
            allowed.append("read_html")
        taken = {item[0] for item in state.attempts if item[2] == index.digest and not item[1]}
        parameters = {tool: options for tool in allowed if (options := unused_paths(index, state, tool)) is not None}
        allowed = [tool for tool in allowed if tool not in taken and parameters.get(tool, True)]
        packet = index.context(state, allowed, "核实当前论文对目标工作的实际研究行为", edge.target.title,
                               edge.paper.title, settings.research_steps - step, loc.reason)
        if not progress_enabled:
            packet.pop("progress")
            packet.pop("hypotheses")
            packet["relevant_memory"] = []
            packet["recent_observations"] = state.history[-2:]
        packet.update(contribution=contribution[:1600], html_options=articles, available_parameters=parameters,
                      multi_claims=multi, behaviors=list(BEHAVIORS) if multi else
                      [kind for kind in BEHAVIORS if kind not in {"NEGATIVE_EVALUATION", "BASELINE_RETRAINING",
                                                                  "COMPONENT_REUSE", "MODEL_REUSE", "PROTOCOL_REUSE", "CODE_REUSE"}])
        reply = model.ask("relation_research", packet)
        if not reply:
            stop = "LIMIT_REACHED" if model.calls >= model.budget else "TOOL_FAILURE"
            reason = "模型请求未完成"
            break
        raw_reply = reply
        reply = normalize_reply(reply)
        action = str(reply.get("action", ""))[:80]
        argument = str(reply.get("arg", ""))[:(800 if action == "read_html" else 120)].strip()
        question = str(reply.get("question", ""))[:280].strip()
        obs = dict(action=action, arg=argument, question=question)
        if raw_reply is not reply:
            obs["response_envelope_recovered"] = True
        if progress_enabled and question and len(state.questions) < 12:
            state.questions.setdefault(question, "unresolved")
        hypothesis = str(reply.get("hypothesis", ""))[:280].strip()
        if progress_enabled and hypothesis and hypothesis not in state.hypotheses and len(state.hypotheses) < 12:
            state.hypotheses.append(hypothesis)
        normalized_arg = argument if action in READ_TOOLS | {"read_html"} else ""
        token = fingerprint(action, normalized_arg, index.digest, state.subject)
        progress = False
        if action not in {"stop", "submit"} and token in state.attempts:
            obs["error"] = "duplicate_action"
        elif action not in allowed:
            obs["error"] = "unavailable_tool"
            obs["expected"] = "Return one JSON object with an action from available_tools."
        elif action == "stop":
            reason = str(reply.get("reason", "")).strip()[:500]
            if not reason:
                obs["error"] = "stop_requires_reason"
            else:
                stop = str(reply.get("status", "INSUFFICIENT_EVIDENCE"))
                if stop not in STOPS:
                    stop = "INSUFFICIENT_EVIDENCE"
                if index.bound and not state.completed_review:
                    result = completion(model, edge, state, index, reason, multi)
                    if result is None:
                        stop, reason = "TOOL_FAILURE", "完成性复审未完成"
                        break
                    check, missing = result
                    obs["completion_review"] = check
                    state.completed_review = True
                    if missing:
                        state.review_returns += 1
                        state.review_return_step = len(state.history) + 1
                        state.feedback = missing
                        for issue in missing:
                            if len(state.questions) < 16:
                                state.questions.setdefault(issue, "review_requested")
                        state.observe(obs)
                        checkpoint(store, edge, state, document, binding)
                        if step + 1 == settings.research_steps:
                            stop, reason = "LIMIT_REACHED", "完成性复审仍有待调查问题，已达到步数上限"
                        continue
                blocked = any(v.startswith(("http_4", "http_5", "source_", "not_in_cache", "http_budget"))
                              or "timeout" in v.casefold() or v.endswith("Error") for v in tried.values())
                blocked = blocked or any(s.get("status") in {"TIMEOUT", "SOURCE_UNAVAILABLE", "RATE_LIMITED",
                        "AUTH_REQUIRED", "ACCESS_DENIED", "PARSE_ERROR"} for s in state.history)
                if not blocks:
                    stop = "ACCESS_BLOCKED" if blocked else "INSUFFICIENT_EVIDENCE"
                elif not index.bound and blocked and stop == "INSUFFICIENT_EVIDENCE":
                    stop = "TOOL_FAILURE"
                elif not state.claims and stop in {"VERIFIED", "PARTIALLY_VERIFIED", "REFUTED"}:
                    stop = "INSUFFICIENT_EVIDENCE"
                elif state.claims and (stop != "VERIFIED" or state.review_returns and not any(
                        s.get("progress") == "NEW_EVIDENCE" for s in state.history[
                            max((i for i, s in enumerate(state.history) if "completion_review" in s), default=-1) + 1:])):
                    stop = "PARTIALLY_VERIFIED"
                obs["stop_reason"] = reason
                obs["terminal"] = stop
                state.observe(obs)
                break
        elif action == "submit":
            signature = json.dumps(reply.get("claims"), sort_keys=True, ensure_ascii=False)
            token = fingerprint(action, signature, index.digest, state.subject)
            if token in state.attempts:
                obs["error"] = "duplicate_submission"
            else:
                state.attempts.add(token)
                state.feedback, progress = submit(model, edge, state, index, reply.get("claims"), multi)
                obs["review"] = state.feedback
                if progress_enabled and progress and question:
                    state.questions[question] = "supported"
                if any(isinstance(issue, dict) and issue.get("code") == "review_unavailable" for issue in state.feedback):
                    state.attempts.discard(token)
                    stop, reason = "TOOL_FAILURE", "主张复审未完成"
                    break
                if progress and not multi:
                    stop, reason = "VERIFIED", "主张经独立审查"
                    obs.update(terminal=stop, stop_reason=reason)
                    state.observe(obs, True)
                    break
        elif action == "read_html":
            if argument in articles:
                state.attempts.add(token)
                obs.update(read_article(scholarly.web, edge.paper, argument))
                progress = obs["status"] in {"SUCCESS", "PARTIAL"} and bool(obs.get("provenance"))
            else:
                obs["error"] = "unknown_or_previously_read_html_url"
        elif action in {"compare", "reparse", "reorder", "alternate"}:
            state.attempts.add(token)
            before = (index.digest, loc.reference, set(index.bound))
            if action == "alternate":
                fresh, content = try_links(edge.paper, fallback_links(edge.paper, scholarly), scholarly, tried)
                if fresh:
                    document, blocks, binding = fresh, content, ""
                    loc = find_location(blocks, edge)
                elif scholarly.web.last_error:
                    from .source_health import error_status
                    obs["status"] = error_status(scholarly.web.last_error)
            elif action == "reorder":
                reordered = read_document(document, edge.paper, store, order="geometric")
                candidate = find_location(reordered, edge)
                obs["binding_result"] = candidate.reason or "located"
                if candidate.excerpts or candidate.reference and not loc.reference:
                    blocks, loc, binding = reordered, candidate, "reorder"
            else:
                candidate = recover(blocks, edge.target, action)
                obs["binding_result"] = candidate.reason or "located"
                if candidate.reference and (candidate.excerpts or not loc.reference):
                    loc, binding = candidate, action
            updated = DocumentIndex(document, blocks, loc)
            if index.digest == updated.digest:
                updated.fragments.update({k: v for k, v in index.fragments.items() if v.get("context_of")})
            index = updated
            progress = before != (index.digest, loc.reference, set(index.bound))
            obs["result"] = loc.reason or "located"
            obs["document"] = index.digest
        else:
            state.attempts.add(token)
            rows = index.read(action, argument, state.observed)
            ids = {r["evidence_id"] for r in rows}
            progress = bool(ids - state.observed)
            state.observed.update(ids)
            obs.update(hits=rows, status="SUCCESS" if rows else "EMPTY")
        state.observe(obs, progress)
        checkpoint(store, edge, state, document, binding)
    if state.claims and stop == "LIMIT_REACHED" and model.calls < model.budget:
        stop = "PARTIALLY_VERIFIED"
    checkpoint(store, edge, state, document, binding)
    combined = findings(state.claims, index) if multi else [
        Finding.model_validate(c["finding"]) for c in state.claims.values()]
    record = dict(evidence_id=edge.evidence_id, level=settings.research_level, initial=initial, stop=stop, reason=reason,
                  steps=state.history, claims=list(state.claims.values()), issues=state.feedback, questions=state.questions,
                  hypotheses=state.hypotheses, independence=edge.author_overlap, pdf=index.digest,
                  source=document.url if document else "", diagnostics=index.diagnostics,
                  review_returns=state.review_returns, reached_step_limit=len(state.history) >= settings.research_steps,
                  review_return_step=state.review_return_step, documents_attempted=tried,
                  contradictions=state.contradictions, reading_order=binding)
    store.put("research:" + edge.evidence_id, record)
    store.event("research_result", record)
    return document, loc.excerpts, loc.reference, combined, reason
