from __future__ import annotations

import re

from pydantic import BaseModel, Field, ValidationError

from .high_value import POSITIVE
from .locator import model_alias
from .llm import Model
from .models import Citation, Excerpt, Finding, Kind, Status

SUBSTANTIVE = {Kind.ADOPTION, Kind.EXTENSION, Kind.PRAISE, Kind.RESOURCE, Kind.VALIDATION}
NEEDS_DIRECT_ATTRIBUTION = SUBSTANTIVE | {Kind.NEGATIVE}
TECHNICAL = re.compile(
    r"\b(?:adopt|adapt|extend|build (?:on|upon)|employ|initializ|implement|leverage|incorporat|modif|follow|inspir|outperform|effective|improv|pioneer|(?:we|our \w+) (?:use|used|reuse)|based on|more scalable|one of the few)",
    re.I,
)
METHOD = re.compile(
    r"\b(?:method|implementation|experiment|approach|architecture|evaluation|discussion|training|model)\b",
    re.I,
)
METHOD_OBJECT = re.compile(
    r"\b(?:method|approach|model|algorithm|architecture|framework|tracker|encoder|decoder|mechanism)\b", re.I
)
CHANGE = re.compile(
    r"\b(?:(?:by|with|to)\s+(?:add\w*|introduc\w*|replac\w*|modif\w*|incorporat\w*|support\w*|enabl\w*|handl\w*|generali[sz]\w*|adapt\w*|extend\w*)|to (?:new|additional|multiple) (?:domains?|languages?|tasks?|modalities))\b",
    re.I,
)


PATTERNS = [
    (
        Kind.EXTENSION,
        r"\bwe\s+(?:further\s+)?(?:extend(?:ed)?|modif(?:y|ied)|adapt(?:ed)?|buil[dt] (?:upon|on))\b",
        "后续作者明确描述对该方法的扩展或改写。",
    ),
    (
        Kind.RESOURCE,
        r"\b(?:we|our experiments?)\b.{0,35}\b(?:use|used|evaluate|evaluated|train|trained|test|tested|conduct|conducted)\b.{0,85}\b(?:dataset|corpus|benchmark|data sets?)\b",
        "后续作者明确描述使用数据集或评测数据。",
    ),
    (
        Kind.BASELINE,
        r"\b(?:compare\s+(?:our\s+\w+\s+)?(?:to|with|against)|(?:we\s+)?(?:use|used|include)\b.{0,70}\bas (?:a|the) baseline|baseline\s+(?:from|of|by))\b",
        "引用句明确将该作放在对照实验语境。",
    ),
    (
        Kind.ADOPTION,
        r"\bwe\s+(?:(?:also|directly|explicitly)\s+)?(?:use|used|adopt|adopted|implement|implemented|follow|followed|employ|employed|incorporate|incorporated)\b",
        "后续作者明确表述采用该方法、模型或框架。",
    ),
    (
        Kind.PRAISE,
        r"\b(?:the (?:highly )?effective|the particularly (?:effective|robust)|the elegant)\s+(?:method|model|approach|algorithm|framework)\b",
        "引用句以明确肯定的形容词评价目标方法或模型。",
    ),
    (
        Kind.NEGATIVE,
        r"\b(?:the (?:known |main )?(?:limitations?|drawbacks?) of|fails? to generalize beyond)\b",
        "引用句指出目标论文的方法局限。",
    ),
    (
        Kind.VALIDATION,
        r"\bwe\s+(?:independently\s+)?(?:replicated|reproduced|confirmed|validated)\b.{0,65}\b(?:results?|performance|findings?)\b",
        "后续作者明确报告复现或验证目标方法的结果。",
    ),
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
            findings.append(
                Finding(
                    label=Kind.BASELINE,
                    span_id=span.span_id,
                    quote=sentence,
                    reason="该论文在模型性能对照表中列出目标模型及对应测量值。",
                    confidence=0.93,
                    source="rules",
                )
            )
            continue
        lower = sentence.lower()
        grouped = span.marker_grouped
        positions = [lower.find(anchor.lower()) for anchor in span.anchor.split("; ")]
        position = min((pos for pos in positions if pos >= 0), default=-1)
        if position < 0:
            continue
        fragment = sentence[max(0, position - 135) : position + 165]
        alias_in = bool(alias and re.search(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", sentence))
        comparison = bool(
            alias_in
            and re.search(
                r"\b(?:baselines?|compared to|compare\b.{0,115}\b(?:against|with)|evaluate\b.{0,90}\bagainst)\b",
                span.context,
                re.I,
            )
        )
        if comparison and re.search(
            r"\b(?:include|including|compared to|evaluate|compare|baselines?|second only to)\b",
            sentence,
            re.I,
        ):
            findings.append(
                Finding(
                    label=Kind.BASELINE,
                    span_id=span.span_id,
                    quote=fragment,
                    reason="正文的实验比较语境明确列出该模型。",
                    confidence=0.87,
                    source="rules",
                )
            )
            continue
        uncertain = re.search(
            r"\b(?:not|never|cannot|could not|might|may|could|if|rather than|in contrast to)\b", lower
        )
        praise = (
            re.match(
                rf"^{re.escape(alias)}\s*\([^)]{{4,80}}\)\s+pioneers?\s+[^!?]{{12,195}}\b", sentence, re.I
            )
            if alias
            else None
        )
        if praise and not grouped and not uncertain and span.location == "body":
            short = re.split(r",\s+(?:enabling|providing|demonstrating)\b", praise[0], maxsplit=1)[0]
            findings.append(
                Finding(
                    label=Kind.PRAISE,
                    span_id=span.span_id,
                    quote=short,
                    reason="作者明确评价该目标工作开创了所述方向。",
                    target_contribution=re.split(r"\bpioneers?\s+", short, maxsplit=1, flags=re.I)[
                        -1
                    ].strip(),
                    citing_action="评价目标工作的开创性",
                    limitations="综述对研究贡献的文字评价。",
                    confidence=0.85,
                    source="rules",
                )
            )
            continue
        named_comparison = re.fullmatch(
            r"the [\w -]{3,70} (?:of|by) .{5,90} that (?:is|was) more (?:scalable|accurate|robust) (?:with|for|on) .{5,120}",
            sentence,
            re.I,
        )
        if named_comparison and contribution and not grouped and not uncertain and span.location == "body":
            findings.append(
                Finding(
                    label=Kind.PRAISE,
                    span_id=span.span_id,
                    quote=sentence,
                    reason="独立分句点名目标方法，并评价其在具体条件下的优势。",
                    target_contribution=contribution[:600],
                    citing_action=sentence,
                    limitations="引用论文给出文字评价，算例仅支持所述属性。",
                    confidence=0.84,
                    source="rules",
                )
            )
            continue
        if not grouped and not uncertain:
            for label, regex, reason in PATTERNS:
                matched = re.search(regex, lower)
                if not matched:
                    continue
                # Require a nearby, single target marker rather than projecting
                # a verb onto another cited paper elsewhere in the sentence.
                close = any(
                    0 <= position - matched.start() <= (matched.end() - matched.start()) + 36
                    for position in positions
                    if position >= 0
                )
                if not close and label in {Kind.RESOURCE, Kind.ADOPTION}:
                    close = any(
                        0 < matched.start() - position < 55 for position in positions if position >= 0
                    )
                    close = close and bool(
                        re.search(r"\.\s+(?:in our experiments,?\s+)?we\b", lower)
                        and re.search(
                            r"\b(?:this|that|the same)\s+(?:dataset|corpus|method|approach|model)\b", lower
                        )
                    )
                if label in {Kind.ADOPTION, Kind.EXTENSION}:
                    end = max((pos for pos in positions if pos >= 0), default=-1)
                    direct = sentence[matched.end() : end] if end > matched.end() else sentence
                    if not METHOD_OBJECT.search(direct) and not (alias and alias.lower() in direct.lower()):
                        continue
                    if re.search(
                        r"\bbaselines?\b|\b(?:comparison|compared|compare)\b|\b(?:datasets?|corpus|benchmark)\b",
                        lower,
                    ):
                        continue
                    close = close or 0 <= end - matched.end() <= 75
                    if label == Kind.EXTENSION and not CHANGE.search(sentence):
                        continue
                if close and len(sentence) <= 300 and span.location == "body":
                    findings.append(
                        Finding(
                            label=label,
                            span_id=span.span_id,
                            quote=sentence,
                            reason=reason,
                            confidence=0.81,
                            source="rules",
                            target_contribution=(contribution[:600] if label in POSITIVE else ""),
                            citing_action=sentence if label in POSITIVE else "",
                        )
                    )
                    break
        if not any(finding.span_id == span.span_id for finding in findings):
            descriptive = re.search(
                r"\b(?:previous (?:work|uses)|contemporaneous .{0,40}work|recent work|existing works|prior studies|concurrent works|efforts include)\b",
                lower,
            )
            in_background = re.search(r"related work|introduction|background", span.section, re.I)
            narrative = re.search(
                r"\b(?:propose[sd]?|introduce[sd]?|present[sed]{0,2}|has been (?:used|studied))\b", lower
            )
            if (descriptive or (in_background and narrative)) and not re.search(
                r"\b(?:we|our|better|extend|adopt|reuse|limitation|however)\b", lower
            ):
                findings.append(
                    Finding(
                        label=Kind.BACKGROUND,
                        span_id=span.span_id,
                        quote=fragment,
                        reason="该引用句在描述既有研究时提及目标论文。",
                        confidence=0.8,
                        source="rules",
                    )
                )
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


def interpret(
    spans: list[Excerpt],
    model: Model,
    edge: Citation,
    expanded: bool,
    *,
    contribution: str = "",
    related: list[dict] | None = None,
    feedback: str = "",
    evidence=None,
) -> tuple[list[Finding], str, str]:
    if not model.settings.llm_enabled:
        return rule_findings(spans, edge, contribution), "rules", ""
    by_function = {kind.function: kind for kind in Kind}
    accepted = []
    gaps = []
    for start in range(0, len(spans), 8):
        batch = spans[start : start + 8]
        by_id = {span.span_id: span for span in batch}
        proposal = model.ask(
            "citation_analysis",
            {
                "target": edge.target.model_dump(mode="json", include={"title", "year", "doi", "arxiv_id"}),
                "citing": edge.paper.model_dump(mode="json", include={"title", "year", "doi"}),
                "target_contribution": contribution[:2200],
                "expanded": expanded,
                **({"investigation": evidence} if evidence else {}),
                "related_sections": related or [],
                "verification_feedback": feedback,
                "excerpts": [span.model_dump(mode="json", exclude={"block", "blocks"}) for span in batch],
            },
        )
        checks = []
        action = (proposal or {}).get("action")
        if (
            not proposal
            or action not in {"accept", "review", "expand"}
            or not isinstance(proposal.get("findings"), list)
        ):
            model_reason = (proposal or {}).get("reason")
            gaps.append(
                model_reason[:250]
                if isinstance(model_reason, str) and model_reason.strip()
                else "模型未完成判定或要求扩大上下文。"
            )
            model.store.event(
                "model_validation",
                {
                    "evidence_id": edge.evidence_id,
                    "call": model.calls,
                    "action": action,
                    "checks": [],
                    "result": "missing_or_invalid_response",
                },
            )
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
            if item.ambiguity or item.verification_status != Status.VERIFIED or item.confidence < 0.75:
                failures.append("model_abstention_or_confidence")
            if span and item.evidence_span not in span.quote:
                failures.append("non_verbatim")
            if span and not any(anchor in item.evidence_span for anchor in span.anchor.split("; ")):
                failures.append("missing_anchor")
            if span and (
                (span.location == "table" and kind != Kind.BASELINE)
                or (span.marker_grouped and kind in NEEDS_DIRECT_ATTRIBUTION)
            ):
                failures.append("invalid_attribution")
            if kind in POSITIVE and (
                not item.target_contribution.strip()
                or not item.citing_action.strip()
                or not span
                or item.evidence_location.get("page") != span.page
                or item.evidence_location.get("section") != span.section
            ):
                failures.append("missing_positive_support")
            checks.append(
                {
                    "span_id": item.span_id,
                    "kind": item.citation_function,
                    "result": "rejected" if failures else "accepted",
                    "reasons": failures,
                }
            )
            if failures:
                gaps.append(f"{item.span_id} 校验未通过：{', '.join(failures)}。")
                continue
            accepted.append(
                Finding(
                    label=kind,
                    span_id=item.span_id,
                    quote=item.evidence_span,
                    reason=item.reasoning,
                    confidence=item.confidence,
                    source="llm",
                    target_contribution=item.target_contribution,
                    citing_action=item.citing_action,
                    limitations=item.limitations,
                )
            )
        model.store.event(
            "model_validation",
            {"evidence_id": edge.evidence_id, "call": model.calls, "action": action, "checks": checks},
        )
    conflicts = {finding.span_id for finding in accepted if finding.label == Kind.NEGATIVE} & {
        finding.span_id for finding in accepted if finding.label in {Kind.PRAISE, Kind.VALIDATION}
    }
    if conflicts:
        return [], "llm", "同一片段的评价分类冲突，转人工复核。"
    return accepted, "llm", " ".join(dict.fromkeys(gaps))


__all__ = ["POSITIVE"]
