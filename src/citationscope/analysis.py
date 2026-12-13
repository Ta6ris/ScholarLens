from __future__ import annotations

import re
from enum import StrEnum

from pydantic import ValidationError

from .discovery import load_discovery
from .fulltext import Block, fallback_links, known_links, locate, try_links
from .identity import Identities
from .llm import Model
from .models import Citation, Decision, Evidence, Excerpt, Finding, Kind, Scope, Status, same_paper
from .scholarly import Scholarly
from .store import Store

SUBSTANTIVE = {Kind.ADOPTION, Kind.EXTENSION, Kind.PRAISE, Kind.RESOURCE}


class State(StrEnum):
    FETCH = "fetch"
    ALTERNATE = "alternate"
    LOCATE = "locate"
    CLASSIFY = "classify"
    EXPAND = "expand"
    STOP = "stop"


PATTERNS = [
    (Kind.EXTENSION, r"\bwe\s+(?:further\s+)?(?:extend|modify|adapt|build (?:upon|on))\b", "后续作者明确描述对该方法的扩展或改写。"),
    (Kind.RESOURCE, r"\b(?:we|our experiments?)\b.{0,35}\b(?:use|used|evaluate|evaluated|train|trained|test|tested|conduct|conducted)\b.{0,85}\b(?:dataset|corpus|benchmark|data sets?)\b", "后续作者明确描述使用数据集或评测数据。"),
    (Kind.BASELINE, r"\b(?:compare\s+(?:our\s+\w+\s+)?(?:to|with|against)|(?:we\s+)?(?:use|used|include)\b.{0,70}\bas (?:a|the) baseline|baseline\s+(?:from|of|by))\b", "引用句明确将该作放在对照实验语境。"),
    (Kind.ADOPTION, r"\bwe\s+(?:also\s+)?(?:use|used|adopt|adopted|implement|implemented|follow|followed)\b.{0,70}\b(?:method|approach|model|algorithm|architecture|framework)\b", "后续作者明确表述采用该方法、模型或框架。"),
    (Kind.PRAISE, r"\b(?:the (?:highly )?effective|the particularly (?:effective|robust)|the elegant)\s+(?:method|model|approach|algorithm|framework)\b", "引用句以明确肯定的形容词评价目标方法或模型。"),
    (Kind.NEGATIVE, r"\b(?:the (?:known |main )?(?:limitations?|drawbacks?) of|fails? to generalize beyond)\b", "引用句指出目标论文的方法局限。"),
]


def rule_findings(spans: list[Excerpt]) -> list[Finding]:
    findings = []
    for span in spans:
        sentence = span.quote
        if len(sentence) > 300 or len(sentence) < 12:
            continue
        if span.table_comparison:
            findings.append(Finding(label=Kind.BASELINE, span_id=span.span_id, quote=sentence,
                                    reason="该论文在模型性能对照表中列出目标模型及对应测量值。", confidence=.9))
            continue
        lower = sentence.lower()
        grouped = (len(re.findall(r"\b(?:19|20)\d{2}[a-z]?\b", sentence)) > 1
                   or bool(re.search(r"\[\s*\d+\s*[,;–—-]", sentence))
                   or len(re.findall(r"\[\d+\]", sentence)) > 1)
        uncertain = re.search(r"\b(?:do not|did not|don't|cannot|could not|might|may|could|if|rather than|in contrast to)\b", lower)
        if not grouped and not uncertain:
            for label, regex, reason in PATTERNS:
                matched = re.search(regex, lower)
                if not matched:
                    continue
                # Require a nearby, single target marker rather than projecting
                # a verb onto another cited paper elsewhere in the sentence.
                anchors = span.anchor.split("; ")
                positions = [lower.find(anchor.lower()) for anchor in anchors]
                close = any(0 <= position - matched.start() <= (matched.end() - matched.start()) + 36
                            for position in positions if position >= 0)
                if not close and label in {Kind.RESOURCE, Kind.ADOPTION}:
                    close = any(0 < matched.start() - position < 55 for position in positions if position >= 0)
                    close = close and bool(re.search(r"\.\s+(?:in our experiments,?\s+)?we\b", lower)
                                           and re.search(r"\b(?:this|that|the same)\s+(?:dataset|corpus|method|approach|model)\b", lower))
                if label == Kind.EXTENSION and not re.search(r"\b(?:model|approach|method|framework|architecture)\b", lower):
                    close = False
                if close:
                    findings.append(Finding(label=label, span_id=span.span_id, quote=sentence,
                                            reason=reason, confidence=.81))
                    break
        if not any(finding.span_id == span.span_id for finding in findings):
            descriptive = re.search(r"\b(?:previous work|recent work|existing works|prior studies)\b", lower)
            in_background = re.search(r"related work|introduction|background", span.section, re.I)
            narrative = re.search(r"\b(?:propose[sd]?|introduce[sd]?|present[sed]{0,2}|has been (?:used|studied))\b", lower)
            if (descriptive or (in_background and narrative)) and not re.search(
                    r"\b(?:we|our|better|extend|adopt|reuse|limitation|however)\b", lower):
                findings.append(Finding(label=Kind.BACKGROUND, span_id=span.span_id, quote=sentence,
                                        reason="该引用句在描述既有研究时提及目标论文。", confidence=.8))
    return findings


def interpret(spans: list[Excerpt], model: Model, edge: Citation, expanded: bool) -> tuple[list[Finding], str, str]:
    proposal = model.ask("citation_analysis", {
        "target": edge.target.title, "citing": edge.paper.title, "expanded": expanded,
        "excerpts": [span.model_dump(mode="json", exclude={"block"}) for span in spans[:12]],
    })
    if proposal is None:
        return rule_findings(spans), "rules", ""
    if proposal.get("action") != "accept":
        reason = proposal.get("reason")
        return [], "llm", reason[:300] if isinstance(reason, str) else "模型未接受当前证据。"
    by_id = {span.span_id: span for span in spans[:12]}
    accepted = []
    entries = proposal.get("findings")
    if not isinstance(entries, list):
        return [], "llm", "模型输出缺少可回查的分类证据。"
    for entry in entries[:24]:
        try:
            finding = Finding.model_validate(entry)
        except ValidationError:
            continue
        span = by_id.get(finding.span_id)
        if span and finding.label != Kind.UNKNOWN and finding.confidence >= .75 and finding.quote in span.quote:
            accepted.append(finding)
    if not accepted:
        return [], "llm", "模型输出未通过逐字原文、片段 ID 或置信度校验。"
    return accepted, "llm", ""


def inspect(edge: Citation, scholarly: Scholarly, model: Model, previous: Evidence | None) -> Evidence:
    store = scholarly.web.store
    state = State.FETCH
    tried: dict[str, str] = {}
    document, blocks, spans, findings = None, [], [], []
    reason = ""
    classifier = ""
    status = Status.UNVERIFIABLE

    def decision(trigger: str, observation: str, action: str, tool: str, result: str, outcome: str) -> None:
        store.decision(Decision(trigger=trigger, observation=observation, action=action, tool=tool,
                                result=result, decision=outcome, evidence_ids=[edge.evidence_id]))

    while state != State.STOP:
        if state == State.FETCH:
            if previous and previous.document:
                data = store.get(f"document_text:{previous.document.sha256}")
                if data:
                    document = previous.document
                    blocks = [Block(**record) for record in data["blocks"]]
            if not document:
                document, blocks = try_links(edge.paper, known_links(edge.paper), scholarly, tried)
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
            spans, reference = locate(blocks, edge.target)
            if not spans:
                reason = "匹配到参考文献，未可靠定位正文引用锚点。" if reference else "未可靠匹配目标参考文献。"
                decision("anchor_unresolved", reason, "核对参考文献和正文全部章节", "PyMuPDF",
                         "没有可归属到目标论文的精确正文锚点。", "转人工复核。")
                status = Status.NEEDS_REVIEW
                state = State.STOP
            else:
                state = State.CLASSIFY
        elif state == State.CLASSIFY:
            findings, classifier, reason = interpret(spans, model, edge, False)
            state = State.STOP if any(finding.label in SUBSTANTIVE for finding in findings) else State.EXPAND
        elif state == State.EXPAND:
            extended, _ = locate(blocks, edge.target, expanded=True)
            checked, classifier, explanation = interpret(extended, model, edge, True)
            findings = checked
            spans = extended
            reason = explanation or reason
            decision("citation_context_insufficient", "初始引用句尚未提供明确的正向或实质性用法。",
                     "读取相邻文本并重新评估所有已定位章节", "PyMuPDF 与 " + classifier,
                     f"复查 {len(spans)} 处正文引用，得到 {len(findings)} 条满足条件的分类。",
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
        classifier=classifier, author_overlap=edge.author_overlap, findings=findings,
    )


def analysis_plan(store: Store, scope: Scope) -> list[str]:
    saved = store.get("analysis_plan")
    if saved is not None:
        return saved
    works, _, edges = load_discovery(store)
    if not edges:
        return []
    groups = []
    for work in works:
        group = [edge for edge in edges if edge.target.key == work.paper.key]
        group.sort(key=lambda edge: (
            bool(edge.paper.pdf_links or edge.paper.arxiv_id or edge.paper.doi.startswith(("10.18653/", "10.21437/"))),
            edge.sample_reason == "高被引候选",
        ), reverse=True)
        groups.append(group)
    ordered = [group[index] for index in range(max(map(len, groups), default=0))
               for group in groups if index < len(group)]
    unique = []
    for edge in ordered:
        if not any(same_paper(paper, edge.paper) for paper in unique):
            unique.append(edge.paper)
        if len(unique) >= scope.fulltext_limit:
            break
    plan = [edge.evidence_id for edge in ordered if any(same_paper(edge.paper, item) for item in unique)]
    store.put("analysis_plan", plan)
    return plan


def analyze(store: Store, scholarly: Scholarly, model: Model, scope: Scope) -> None:
    _, _, edges = load_discovery(store)
    index = {edge.evidence_id: edge for edge in edges}
    completed, _ = store.read_evidence()
    identity = Identities(scholarly, scope.author_followups)
    for evidence_id in analysis_plan(store, scope):
        if evidence_id in completed or evidence_id not in index:
            continue
        if scholarly.web.calls >= scholarly.web.budget:
            store.event("budget_stop", {"evidence_id": evidence_id, "reason": "http_budget_exhausted"})
            break
        edge = index[evidence_id]
        previous = next((item for item in completed.values()
                         if item.document and same_paper(item.citing, edge.paper)), None)
        evidence = inspect(edge, scholarly, model, previous)
        authors = identity.verify(evidence)
        store.save_evidence(evidence, authors)
        completed[evidence_id] = evidence
        store.event("analysis", {"evidence_id": evidence_id, "status": evidence.status, "labels": evidence.labels,
                                 "citing": edge.paper.title})
