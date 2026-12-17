from __future__ import annotations

from .gaps import packet
import json
import os
import re
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from .discovery import domain, load_discovery
from .contributions import enrich_contributions
from .fulltext import clean, fallback_links, known_links, read_document, try_links
from .high_value import POSITIVE
from .identity import Identities
from .locator import locate_detail, model_alias
from .llm import Model
from .models import Citation, Decision, Evidence, Excerpt, Finding, Kind, Scope, Status, normalized, same_paper
from .scholarly import Scholarly
from .store import Store
from .research_profiles import ResearchProfiles

SUBSTANTIVE = {Kind.ADOPTION, Kind.EXTENSION, Kind.PRAISE, Kind.RESOURCE, Kind.VALIDATION}
RECOGNITION = {Kind.PRAISE, Kind.VALIDATION, Kind.EXTENSION}
NEEDS_DIRECT_ATTRIBUTION = SUBSTANTIVE | {Kind.NEGATIVE}
TECHNICAL = re.compile(r"\b(?:adopt|adapt|extend|build (?:on|upon)|employ|initializ|implement|leverage|incorporat|modif|follow|inspir|outperform|effective|improv|pioneer|(?:we|our \w+) (?:use|used|reuse)|based on|more scalable|one of the few)", re.I)
METHOD = re.compile(r"\b(?:method|implementation|experiment|approach|architecture|evaluation|discussion|training|model)\b", re.I)
METHOD_OBJECT = re.compile(r"\b(?:method|approach|model|algorithm|architecture|framework|tracker|encoder|decoder|mechanism)\b", re.I)
CHANGE = re.compile(r"\b(?:(?:by|with|to)\s+(?:add\w*|introduc\w*|replac\w*|modif\w*|incorporat\w*|support\w*|enabl\w*|handl\w*|generali[sz]\w*|adapt\w*|extend\w*)|to (?:new|additional|multiple) (?:domains?|languages?|tasks?|modalities))\b", re.I)


class State(StrEnum):
    FETCH = "fetch"
    ALTERNATE = "alternate"
    LOCATE = "locate"
    CLASSIFY = "classify"
    EXPAND = "expand"
    STOP = "stop"


PATTERNS = [
    (Kind.EXTENSION, r"\bwe\s+(?:further\s+)?(?:extend(?:ed)?|modif(?:y|ied)|adapt(?:ed)?|buil[dt] (?:upon|on))\b", "后续作者明确描述对该方法的扩展或改写。"),
    (Kind.RESOURCE, r"\b(?:we|our experiments?)\b.{0,35}\b(?:use|used|evaluate|evaluated|train|trained|test|tested|conduct|conducted)\b.{0,85}\b(?:dataset|corpus|benchmark|data sets?)\b", "后续作者明确描述使用数据集或评测数据。"),
    (Kind.BASELINE, r"\b(?:compare\s+(?:our\s+\w+\s+)?(?:to|with|against)|(?:we\s+)?(?:use|used|include)\b.{0,70}\bas (?:a|the) baseline|baseline\s+(?:from|of|by))\b", "引用句明确将该作放在对照实验语境。"),
    (Kind.ADOPTION, r"\bwe\s+(?:(?:also|directly|explicitly)\s+)?(?:use|used|adopt|adopted|implement|implemented|follow|followed|employ|employed|incorporate|incorporated)\b", "后续作者明确表述采用该方法、模型或框架。"),
    (Kind.PRAISE, r"\b(?:the (?:highly )?effective|the particularly (?:effective|robust)|the elegant)\s+(?:method|model|approach|algorithm|framework)\b", "引用句以明确肯定的形容词评价目标方法或模型。"),
    (Kind.NEGATIVE, r"\b(?:the (?:known |main )?(?:limitations?|drawbacks?) of|fails? to generalize beyond)\b", "引用句指出目标论文的方法局限。"),
    (Kind.VALIDATION, r"\bwe\s+(?:independently\s+)?(?:replicated|reproduced|confirmed|validated)\b.{0,65}\b(?:results?|performance|findings?)\b", "后续作者明确报告复现或验证目标方法的结果。"),
]


def rule_findings(spans: list[Excerpt], edge: Citation, contribution: str = "") -> list[Finding]:
    findings = []
    alias = model_alias(edge.target)
    for span in spans:
        sentence = span.quote
        if len(sentence) < 12:
            continue
        if span.location == "table" and not span.table_comparison:
            continue
        if span.table_comparison:
            findings.append(Finding(label=Kind.BASELINE, span_id=span.span_id, quote=sentence,
                                    reason="该论文在模型性能对照表中列出目标模型及对应测量值。", confidence=.93,
                                    source="rules"))
            continue
        lower = sentence.lower()
        grouped = span.marker_grouped
        positions = [lower.find(anchor.lower()) for anchor in span.anchor.split("; ")]
        position = min((pos for pos in positions if pos >= 0), default=-1)
        if position < 0:
            continue
        fragment = sentence[max(0, position - 135):position + 165]
        alias_in = bool(alias and re.search(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", sentence))
        comparison = bool(alias_in and re.search(r"\b(?:baselines?|compared to|compare\b.{0,115}\b(?:against|with)|evaluate\b.{0,90}\bagainst)\b",
                                                span.context, re.I))
        if comparison and re.search(r"\b(?:include|including|compared to|evaluate|compare|baselines?|second only to)\b",
                                    sentence, re.I):
            findings.append(Finding(label=Kind.BASELINE, span_id=span.span_id, quote=fragment,
                                    reason="正文的实验比较语境明确列出该模型。", confidence=.87, source="rules"))
            continue
        uncertain = re.search(r"\b(?:not|never|cannot|could not|might|may|could|if|rather than|in contrast to)\b", lower)
        praise = re.match(rf"^{re.escape(alias)}\s*\([^)]{{4,80}}\)\s+pioneers?\s+[^!?]{{12,195}}\b",
                          sentence, re.I) if alias else None
        if praise and not grouped and not uncertain and span.location == "body":
            short = re.split(r",\s+(?:enabling|providing|demonstrating)\b", praise[0], maxsplit=1)[0]
            findings.append(Finding(label=Kind.PRAISE, span_id=span.span_id, quote=short,
                                    reason="作者明确评价该目标工作开创了所述方向。",
                                    target_contribution=re.split(r"\bpioneers?\s+", short, maxsplit=1, flags=re.I)[-1].strip(),
                                    citing_action="评价目标工作的开创性", limitations="综述对研究贡献的文字评价。",
                                    confidence=.85, source="rules"))
            continue
        named_comparison = re.fullmatch(
            r"the [\w -]{3,70} (?:of|by) .{5,90} that (?:is|was) more (?:scalable|accurate|robust) (?:with|for|on) .{5,120}",
            sentence, re.I,
        )
        if named_comparison and contribution and not grouped and not uncertain and span.location == "body":
            findings.append(Finding(label=Kind.PRAISE, span_id=span.span_id, quote=sentence,
                                    reason="独立分句点名目标方法，并评价其在具体条件下的优势。",
                                    target_contribution=contribution[:600], citing_action=sentence,
                                    limitations="引用论文给出文字评价，算例仅支持所述属性。",
                                    confidence=.84, source="rules"))
            continue
        if not grouped and not uncertain:
            for label, regex, reason in PATTERNS:
                matched = re.search(regex, lower)
                if not matched:
                    continue
                # Require a nearby, single target marker rather than projecting
                # a verb onto another cited paper elsewhere in the sentence.
                close = any(0 <= position - matched.start() <= (matched.end() - matched.start()) + 36
                            for position in positions if position >= 0)
                if not close and label in {Kind.RESOURCE, Kind.ADOPTION}:
                    close = any(0 < matched.start() - position < 55 for position in positions if position >= 0)
                    close = close and bool(re.search(r"\.\s+(?:in our experiments,?\s+)?we\b", lower)
                                           and re.search(r"\b(?:this|that|the same)\s+(?:dataset|corpus|method|approach|model)\b", lower))
                if label in {Kind.ADOPTION, Kind.EXTENSION}:
                    end = max((pos for pos in positions if pos >= 0), default=-1)
                    direct = sentence[matched.end():end] if end > matched.end() else sentence
                    if not METHOD_OBJECT.search(direct) and not (alias and alias.lower() in direct.lower()):
                        continue
                    if re.search(r"\bbaselines?\b|\b(?:comparison|compared|compare)\b|\b(?:datasets?|corpus|benchmark)\b", lower):
                        continue
                    close = close or 0 <= end - matched.end() <= 75
                    if label == Kind.EXTENSION and not CHANGE.search(sentence):
                        continue
                if close and len(sentence) <= 300 and span.location == "body":
                    findings.append(Finding(label=label, span_id=span.span_id, quote=sentence,
                                            reason=reason, confidence=.81, source="rules",
                                            target_contribution=(contribution[:600] if label in POSITIVE else ""),
                                            citing_action=sentence if label in POSITIVE else ""))
                    break
        if not any(finding.span_id == span.span_id for finding in findings):
            descriptive = re.search(r"\b(?:previous (?:work|uses)|contemporaneous .{0,40}work|recent work|existing works|prior studies|concurrent works|efforts include)\b", lower)
            in_background = re.search(r"related work|introduction|background", span.section, re.I)
            narrative = re.search(r"\b(?:propose[sd]?|introduce[sd]?|present[sed]{0,2}|has been (?:used|studied))\b", lower)
            if (descriptive or (in_background and narrative)) and not re.search(
                    r"\b(?:we|our|better|extend|adopt|reuse|limitation|however)\b", lower):
                findings.append(Finding(label=Kind.BACKGROUND, span_id=span.span_id, quote=fragment,
                                        reason="该引用句在描述既有研究时提及目标论文。", confidence=.8, source="rules"))
    return findings


class ModelFinding(BaseModel):
    citation_function: str
    span_id: str
    evidence_span: str = Field(min_length=12, max_length=300)
    reasoning: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)
    ambiguity: bool
    verification_status: Status
    target_contribution: str = Field(default="", max_length=600)
    citing_action: str = Field(default="", max_length=600)
    limitations: str = Field(default="", max_length=600)
    evidence_location: dict = Field(default_factory=dict)


def context_sections(blocks, spans: list[Excerpt], edge: Citation, *, broader=False) -> list[dict]:
    sections = {span.section for span in spans}
    span_blocks = {number for span in spans for number in span.blocks}
    alias = model_alias(edge.target)
    choices = []
    for block in blocks:
        in_section = block.section in sections
        if block.reference or block.number in span_blocks or not (broader or in_section or METHOD.search(block.section)):
            continue
        paragraph = clean(block.text)
        if len(paragraph) < 65:
            continue
        named = bool(alias and re.search(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", paragraph, re.I))
        nearby = any(abs(block.number - number) <= 4 for number in span_blocks)
        if broader and not (in_section or named or METHOD.search(block.section)):
            continue
        if not broader and not (in_section and nearby):
            continue
        score = 4 * named + 2 * in_section + 2 * nearby + bool(TECHNICAL.search(paragraph))
        if score >= 2:
            choices.append((score, block))
    return [{"page": block.page, "section": block.section, "text": clean(block.text)[:1500]}
            for _, block in sorted(choices, key=lambda item: (-item[0], item[1].number))[:(5 if broader else 3)]]


def interpret(spans: list[Excerpt], model: Model, edge: Citation, expanded: bool,
              *, contribution: str = "", related: list[dict] | None = None, feedback: str = "", evidence=None) -> tuple[list[Finding], str, str]:
    if not model.settings.llm_enabled:
        return rule_findings(spans, edge, contribution), "rules", ""
    by_function = {kind.function: kind for kind in Kind}
    accepted = []
    gaps = []
    for start in range(0, len(spans), 8):
        batch = spans[start:start + 8]
        by_id = {span.span_id: span for span in batch}
        proposal = model.ask("citation_analysis", {
            "target": edge.target.model_dump(mode="json", include={"title", "year", "doi", "arxiv_id"}),
            "citing": edge.paper.model_dump(mode="json", include={"title", "year", "doi"}),
            "target_contribution": contribution[:2200], "expanded": expanded,
            **({"investigation": evidence} if evidence else {}), "related_sections": related or [], "verification_feedback": feedback,
            "excerpts": [span.model_dump(mode="json", exclude={"block", "blocks"}) for span in batch],
        })
        checks = []
        action = (proposal or {}).get("action")
        if not proposal or action not in {"accept", "review", "expand"} or not isinstance(proposal.get("findings"), list):
            model_reason = (proposal or {}).get("reason")
            gaps.append(model_reason[:250] if isinstance(model_reason, str) and model_reason.strip()
                        else "模型未完成判定或要求扩大上下文。")
            model.store.event("model_validation", {"evidence_id": edge.evidence_id, "call": model.calls,
                                                   "action": action, "checks": [], "result": "missing_or_invalid_response"})
            continue
        if action in {"expand", "review"}:
            gaps.append("模型请求扩读或复核部分语义。")
        for entry in proposal["findings"][:32]:
            try:
                item = ModelFinding.model_validate(entry)
            except ValidationError as exc:
                gaps.append("模型输出未通过结构校验。")
                checks.append({"result": "schema", "fields": [list(error["loc"]) for error in exc.errors()]})
                continue
            span, kind = by_id.get(item.span_id), by_function.get(item.citation_function)
            failures = []
            if not span or not kind or kind == Kind.UNKNOWN:
                failures.append("unknown_span_or_kind")
            if item.ambiguity or item.verification_status != Status.VERIFIED or item.confidence < .75:
                failures.append("model_abstention_or_confidence")
            if span and item.evidence_span not in span.quote:
                failures.append("non_verbatim")
            if span and not any(anchor in item.evidence_span for anchor in span.anchor.split("; ")):
                failures.append("missing_anchor")
            if span and ((span.location == "table" and kind != Kind.BASELINE)
                         or (span.marker_grouped and kind in NEEDS_DIRECT_ATTRIBUTION)):
                failures.append("invalid_attribution")
            if kind in POSITIVE and (not item.target_contribution.strip() or not item.citing_action.strip()
                                     or not span or item.evidence_location.get("page") != span.page
                                     or item.evidence_location.get("section") != span.section):
                failures.append("missing_positive_support")
            checks.append({"span_id": item.span_id, "kind": item.citation_function,
                           "result": "rejected" if failures else "accepted", "reasons": failures})
            if failures:
                gaps.append(f"{item.span_id} 校验未通过：{', '.join(failures)}。")
                continue
            accepted.append(Finding(label=kind, span_id=item.span_id, quote=item.evidence_span,
                                    reason=item.reasoning, confidence=item.confidence, source="llm",
                                    target_contribution=item.target_contribution, citing_action=item.citing_action,
                                    limitations=item.limitations))
        model.store.event("model_validation", {"evidence_id": edge.evidence_id, "call": model.calls,
                                               "action": action, "checks": checks})
    conflicts = {finding.span_id for finding in accepted if finding.label == Kind.NEGATIVE} & {
        finding.span_id for finding in accepted if finding.label in {Kind.PRAISE, Kind.VALIDATION}
    }
    if conflicts:
        return [], "llm", "同一片段的评价分类冲突，转人工复核。"
    return accepted, "llm", " ".join(dict.fromkeys(gaps))


def inspect(edge: Citation, scholarly: Scholarly, model: Model, previous: Evidence | None, contribution="") -> Evidence:
    store = scholarly.web.store
    state = State.FETCH
    tried: dict[str, str] = {}
    document, blocks, spans, findings, reference = None, [], [], [], None
    reason = ""
    classifier = ""
    status = Status.UNVERIFIABLE

    def decision(trigger: str, observation: str, action: str, tool: str, result: str, outcome: str) -> None:
        store.decision(Decision(trigger=trigger, observation=observation, action=action, tool=tool,
                                result=result, decision=outcome, evidence_ids=[edge.evidence_id]))

    while state != State.STOP:
        store.event("task_state", {"evidence_id": edge.evidence_id, "state": state.value})
        if state == State.FETCH:
            if previous and previous.document:
                blocks = read_document(previous.document, edge.paper, store)
                if blocks:
                    document = previous.document
                    store.event("document_reused", {"evidence_id": edge.evidence_id, "sha256": document.sha256,
                                                    "url": document.url, "file": document.file})
            if not document:
                document, blocks = try_links(edge.paper, known_links(edge.paper), scholarly, tried)
            if getattr(model.settings, "research_level", 0) and model.settings.llm_enabled:
                from .research import investigate
                document, spans, reference, findings, reason = investigate(
                    edge, scholarly, model, document, blocks, tried, contribution)
                classifier = "llm"
                state = State.STOP
            else:
                state = State.LOCATE if document else State.ALTERNATE
        elif state == State.ALTERNATE:
            first = len(tried)
            document, blocks = try_links(edge.paper, fallback_links(edge.paper, scholarly), scholarly, tried)
            result = "，".join(f"{key}: {value}" for key, value in tried.items())
            decision("pdf_missing", f"已有 {first} 个公开直链尝试，未取得匹配全文。",
                     "查找并验证替代公开版本", "ISCA、Unpaywall、OpenAlex、arXiv、公开落地页",
                     result or "未发现可尝试的公开 PDF。",
                     "继续定位正文引用。" if document else "保留引文关系，停止判断用途。")
            if not document:
                reason = "公开 PDF 获取或版本校验失败。"
            state = State.LOCATE if document else State.STOP
        elif state == State.LOCATE:
            location = locate_detail(blocks, edge.target)
            spans, reference = location.excerpts, location.reference
            if not spans:
                observation = location.reason
                location = locate_detail(blocks, edge.target, expanded=True, relaxed=True)
                spans, reference = location.excerpts, location.reference
                reason = ("已匹配参考文献，暂未定位对应正文章节或表格。" if reference else
                          "参考文献归属存在歧义。" if location.reason == "reference_ambiguous" else "未可靠匹配目标参考文献。")
                decision("anchor_unresolved", observation, "核对缩略标题、作者年份、已绑定模型名及附录引用",
                         "PyMuPDF / structured bibliography",
                         f"回查定位 {len(spans)} 个片段，参考文献依据 {reference.method if reference else '未确定'}。",
                         "继续语义分析。" if spans else "转人工复核。")
                status = Status.NEEDS_REVIEW
            state = State.CLASSIFY if spans else State.STOP
        elif state == State.CLASSIFY:
            findings = rule_findings(spans, edge, contribution)
            known_spans = {item.span_id for item in findings
                           if item.label not in POSITIVE and (item.label != Kind.BACKGROUND or
                              not any(span.span_id == item.span_id and TECHNICAL.search(span.quote) for span in spans))}
            unresolved = [span for span in spans if span.span_id not in known_spans and span.location == "body"]
            classifier = "rules"
            state = State.EXPAND if unresolved else State.STOP
        elif state == State.EXPAND:
            extended = locate_detail(blocks, edge.target, expanded=True, relaxed=True).excerpts
            known = {finding.span_id for finding in findings if finding.label not in POSITIVE | {Kind.BACKGROUND}}
            expanded_rules = rule_findings(extended, edge, contribution)
            known.update(finding.span_id for finding in expanded_rules if finding.label not in POSITIVE | {Kind.BACKGROUND})
            focused = [span for span in (extended or spans)
                       if span.span_id not in known and span.location == "body"]
            focused.sort(key=lambda span: (span.marker_grouped, not bool(TECHNICAL.search(span.quote)),
                                           not bool(METHOD.search(span.section)), span.page))
            checked, explanation = expanded_rules, ""
            if focused and model.settings.llm_enabled:
                first = focused
                evidence = packet(edge, reference, first)
                store.event("gap_plan", {"evidence_id":edge.evidence_id, **evidence})
                decision("gap_plan", "正文已定位", "、".join(evidence["actions"]), "参考条目与正文",
                         evidence["binding"].get("identifier") or "无唯一标识", "逐片段核对归属")
                modeled, gaps = [], []
                for start in range(0,len(first),8):
                    batch = first[start:start+8]
                    # Short excerpts and mixed citations require a document-wide search.
                    broad = any(s.marker_grouped or len(s.quote)<100 for s in batch)
                    context = context_sections(blocks,batch,edge,broader=broad)
                    store.event("gap_tool", {"evidence_id":edge.evidence_id,
                                "tool":"full_document" if broad else "nearby_paragraphs",
                                "pages":[x["page"] for x in context]})
                    hits, _, gap = interpret(batch, model, edge, True, contribution=contribution,
                                             related=context, evidence=packet(edge,reference,batch))
                    modeled.extend(hits)
                    if gap:
                        gaps.append(gap)
                explanation = " ".join(gaps)
                checked += modeled
                covered = {finding.span_id for finding in modeled}
                unresolved = [span for span in focused if span.span_id not in covered]
                deeper = []
                if unresolved and not model.blocked and model.calls < model.budget:
                    extra, details = [], []
                    for start in range(0,len(unresolved),8):
                        batch = unresolved[start:start+8]
                        feedback = explanation[:600] or "仍未归属，复查上下文。"
                        context = context_sections(blocks,batch,edge,broader=True)
                        deeper.extend(context)
                        store.event("gap_tool", {"evidence_id":edge.evidence_id,"tool":"feedback_review",
                                                "pages":[x["page"] for x in context],"feedback":feedback})
                        hits, _, gap = interpret(batch, model, edge, True, contribution=contribution, related=context,
                                                 feedback=feedback, evidence=packet(edge,reference,batch,feedback))
                        extra.extend(hits)
                        if gap:
                            details.append(gap)
                    detail = " ".join(details)
                    checked += extra
                    explanation = detail or explanation
                    decision("technical_section_followup", "段落研判后仍有技术引用待确认。",
                             "对照相关方法、实验或讨论小节", "PDF 与模型",
                             f"补读 {len(deeper)} 段，确认 {len(extra)} 项判定。",
                             "合并可归属的原文证据。" if extra else "保留原有判定及待复核线索。")
            previous_labels = {(finding.span_id, finding.label) for finding in findings}
            new_labels = {(finding.span_id, finding.label) for finding in checked}
            conflicting = {span_id for span_id, label in previous_labels for newer_id, newer_label in new_labels
                           if span_id == newer_id and label != newer_label and {label, newer_label} & {Kind.NEGATIVE}}
            findings = list({(item.span_id, item.label): item for item in findings + checked
                             if item.span_id not in conflicting}.values())
            modes = {item.source for item in findings}
            classifier = "mixed" if len(modes) > 1 else next(iter(modes), "llm" if focused and model.settings.llm_enabled else "rules")
            spans = list({span.span_id: span for span in spans + extended}.values())
            reason = explanation or reason
            if conflicting:
                reason = "扩读前后对同一片段的判断冲突。"
            decision("positive_context_expansion", "初读后仍有正文片段用途未定。",
                     "补读段落并检索相关方法、实验和讨论小节", "PyMuPDF 与 " + classifier,
                     f"扩读 {len(extended)} 处引用，{len(focused)} 处满足技术线索条件，保留 {len(findings)} 条标签。",
                     "保留可核查分类。" if findings else "证据不足，转人工复核。")
            state = State.STOP

    labels = list(dict.fromkeys(finding.label for finding in findings))
    support = {label: list(dict.fromkeys(finding.span_id for finding in findings if finding.label == label))
               for label in labels}
    if findings:
        status = Status.VERIFIED
        reason = " ".join(dict.fromkeys(finding.reason for finding in findings))
    elif document:
        status = Status.NEEDS_REVIEW
        reason = reason or "引用用途未达到可归属及可复查的判定阈值。"
    kind = next((label for label in labels if label in SUBSTANTIVE), labels[0] if labels else Kind.UNKNOWN)
    return Evidence(
        evidence_id=edge.evidence_id, target=edge.target, citing=edge.paper, relations=edge.relations,
        document=document, excerpts=spans, kind=kind, labels=labels, support=support, status=status,
        reason=reason, confidence=max((finding.confidence for finding in findings), default=0),
        classifier=classifier, author_overlap=edge.author_overlap, findings=findings, reference=reference,
        stage=("classified" if findings else "located_unknown" if spans else "reference_only" if reference
               else "reference_unresolved" if document else "fulltext_unavailable"),
    )


def priority(edge, archived=False, profile=None):
    has_pdf = archived or bool(known_links(edge.paper))
    profile = profile or {}
    identity_signal = bool(profile.get("verified_people") or profile.get("verified_teams"))
    description = f"{edge.paper.title} {edge.paper.abstract[:1500]}"
    technique = bool(TECHNICAL.search(description))
    title_words = normalized(edge.target.title).split()
    alias = normalized(model_alias(edge.target))
    title_phrases = {" ".join(title_words[index:index + 3]) for index in range(len(title_words) - 2)}
    description_words = f" {normalized(description)} "
    contribution_link = bool(alias and f" {alias} " in description_words) or any(
        f" {phrase} " in description_words for phrase in title_phrases
    )
    related = domain(edge.target) != "其他" and domain(edge.target) == domain(edge.paper)
    score = (2 * has_pdf + 2 * identity_signal + technique + .35 * related
             + 2 * contribution_link + 2 * (edge.sample_reason == "试查行为线索")
             - 1.5 * (edge.author_overlap == "标识符确认作者重合"))
    return score, f"入口={has_pdf}，身份={identity_signal}，技术={technique}，名称={contribution_link}"


def freeze(edges, initial, limit, prior):
    plan = list(prior)
    papers = []
    for edge in edges:
        if edge.evidence_id in plan and not any(same_paper(edge.paper,p) for p in papers):
            papers.append(edge.paper)
    for edge in sorted(edges, key=lambda e: (-initial[e.evidence_id]["score"],e.evidence_id)):
        if edge.evidence_id in plan:
            continue
        if not any(same_paper(edge.paper,p) for p in papers):
            if len(papers)>=limit:
                continue
            papers.append(edge.paper)
        plan.append(edge.evidence_id)
    return plan


def inspect_worker(directory, run, edge, contribution):
    # Processes keep PyMuPDF and SQLite handles local. The caller commits in frozen order.
    from .http import Web
    from .models import Settings
    db = Store(directory, run)
    settings = Settings()
    web = Web(db, 18, settings.scholarly_email)
    model = Model(settings, db, 10)
    try:
        item = inspect(edge, Scholarly(web,settings),model,None,contribution)
        return item, web.calls, model.calls
    finally:
        web.client.close()
        db.close()


def analyze(store: Store, scholarly: Scholarly, model: Model, scope: Scope,
            *, source: Store | None = None, fixed=False) -> None:
    representatives, _, edges = load_discovery(store)
    enrich_contributions(scholarly, representatives)
    index = {edge.evidence_id: edge for edge in edges}
    completed, _ = store.read_evidence()
    archived, archived_people = source.read_evidence() if source else ({}, [])
    old_people: dict[str, list] = {}
    for person in archived_people:
        old_people.setdefault(person.evidence_id, []).append(person)
    identity = Identities(scholarly, scope.author_followups)
    hints_path = Path(scope.research_sources or "configs/kaiyu_public_sources.json")
    hints = (json.loads(hints_path.read_text(encoding="utf-8"))
             if (scope.research_sources or scope.scholar == "Kai Yu") and hints_path.is_file() else {})
    profiles = ResearchProfiles(scholarly, source).scan(edges, identity, hints, model=model)
    priorities = profiles["priorities"]
    initial = {}
    for edge in edges:
        signals = priorities.get(edge.evidence_id, {})
        score, reason = priority(edge, bool(archived.get(edge.evidence_id) and archived[edge.evidence_id].document), signals)
        initial[edge.evidence_id] = {"citing_paper": edge.paper.title, "score": round(score, 3),
                                     "signals": reason, **signals}
    store.put("initial_candidate_priorities", initial)
    plan = store.get("analysis_plan") or []
    if not fixed and not store.get("frozen_order"):
        plan = freeze(edges, initial, scope.fulltext_limit, plan)
        store.put("analysis_plan", plan)
        store.put("frozen_order", True)
        store.event("fixed_plan", {"relations":len(plan)})
    workers = int(os.getenv("SCHOLAR_WORKERS","1")) if not source and not scholarly.web.cache_only and os.getenv("SCHOLAR_BATCH") else 1
    if model.settings.research_level:
        workers = 1  # share one model and one request budget across investigations
    if workers == 1 and scope.pilot_works and not source and not store.get("prefetched"):
        from .prefetch import prefetch
        prefetch(scholarly.web, [index[k].paper for k in plan if k in index])
        store.put("prefetched", True)
    remaining = {key: edge for key, edge in index.items() if key not in completed}
    attempted = []
    for key in plan:
        if key in index and not any(same_paper(index[key].paper, paper) for paper in attempted):
            attempted.append(index[key].paper)

    futures = {}
    if workers>1:
        from concurrent.futures import ProcessPoolExecutor
        executor = ProcessPoolExecutor(workers)
        contributions = {r.paper.key:r.contribution for r in representatives}
        for key in plan:
            if key in remaining:
                edge = remaining[key]
                futures[key] = executor.submit(inspect_worker,store.directory,store.run,edge,contributions.get(edge.target.key,""))
        executor.shutdown(wait=False)
    for key in plan:
        if key not in remaining:
            continue
        if model.settings.research_level and (model.blocked or model.calls>=model.budget):
            store.event("budget_stop",{"evidence_id":key,"reason":"model_blocked_or_exhausted"})
            return
        previous = archived.get(key)
        edge = remaining[key]
        if not previous or not previous.document:
            previous = next((item for item in completed.values()
                             if item.document and same_paper(item.citing, edge.paper)), None)
        if scholarly.web.calls >= scholarly.web.budget and not previous:
            store.event("budget_stop", {"evidence_id": key, "reason": "http_budget_exhausted"})
            return
        representative = next((rep for rep in representatives if rep.paper.key == edge.target.key), None)
        contribution = representative.contribution if representative else ""
        store.put("active_task", {"id": key, "title": edge.paper.title})
        if key in futures:
            evidence, calls, requests = futures.pop(key).result()
            scholarly.web.calls += calls
            model.calls += requests
            if not evidence.document and previous and previous.document:
                evidence = inspect(edge, scholarly, model, previous, contribution)
        else:
            evidence = inspect(edge, scholarly, model, previous, contribution)
        if model.settings.research_level:
            trace = store.get("research:"+key) or {}
            if trace.get("stop")=="TOOL_FAILURE" or (trace.get("stop")=="LIMIT_REACHED" and model.calls>=model.budget):
                store.event("research_interrupted",{"evidence_id":key,"reason":trace.get("reason")})
                return  # replay cached steps on resume; never mark interrupted work complete
        authors = old_people.get(key) if key in archived and archived[key].citing.authors == edge.paper.authors else None
        if authors is None:
            authors = identity.verify(evidence)
        store.save_evidence(evidence, authors)
        store.put("active_task", None)
        completed[key] = evidence
        remaining.pop(key)
        store.event("analysis", {"evidence_id": key, "status": evidence.status, "labels": evidence.labels,
                                 "stage": evidence.stage, "citing": edge.paper.title})
    if model.settings.llm_enabled and not model.settings.research_level:
        from .audit import audit
        audit(store, model)
    store.event("analysis_stop", {"reason": "frozen_comparison_complete" if fixed else
                                 "fulltext_limit" if remaining else "candidate_pool_exhausted",
                                 "unattempted_relations": len(remaining), "distinct_attempted": len(attempted)})
