"""Structured claim admission and compatibility projection for H5 reports."""
from hashlib import sha256
import json
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, ValidationError

from .models import Finding, Kind

BEHAVIORS = {kind.function: kind for kind in Kind if kind != Kind.UNKNOWN}
BEHAVIORS.update(COMPONENT_REUSE=None, MODEL_REUSE=None, CODE_REUSE=None, PROTOCOL_REUSE=None,
                 BASELINE_RETRAINING=Kind.BASELINE, NEGATIVE_EVALUATION=Kind.NEGATIVE)
DIRECT = {"METHOD_ADOPTION", "METHOD_EXTENSION", "COMPONENT_REUSE", "MODEL_REUSE", "CODE_REUSE",
          "DATASET_REUSE", "PROTOCOL_REUSE", "BASELINE_RETRAINING", "PERFORMANCE_VALIDATION"}
OBJECTS = {
    "METHOD_ADOPTION": {"method", "architecture"}, "METHOD_EXTENSION": {"method", "architecture", "module", "model"},
    "COMPONENT_REUSE": {"module"}, "MODEL_REUSE": {"model"}, "DATASET_REUSE": {"dataset"},
    "CODE_REUSE": {"code"}, "PROTOCOL_REUSE": {"protocol", "metric"},
}


class Proposal(BaseModel):
    kind: str
    actor: Literal["current", "target", "other", "unknown"]
    object: Literal["method", "architecture", "module", "model", "dataset", "code", "protocol", "metric", "theory"]
    role: Literal["backbone", "extension", "component", "experimental", "evaluation", "retraining", "comparison", "discussion"]
    sentiment: Literal["positive", "neutral", "negative", "mixed", "unknown"]
    attribution_scope: Literal["unique", "decomposed", "joint", "uncertain"]
    action: str = Field(min_length=4, max_length=600)
    contribution: str = Field(min_length=4, max_length=600)
    modification: str = Field(default="", max_length=600)
    reason: str = Field(min_length=4, max_length=500)
    alternative: str = Field(min_length=4, max_length=500,
                             validation_alias=AliasChoices("alternative", "competing_alternative"))
    supporting_evidence_ids: list[str] = Field(min_length=1, max_length=8)
    counter_evidence_ids: list[str] = Field(default_factory=list, max_length=8)
    anchor_id: str
    proof: str = Field(default="", max_length=300, validation_alias=AliasChoices("proof", "excerpt"))
    attributed_clause: str = Field(default="", max_length=300)
    beneficiary: Literal["target", "citing", "other", "unclear"] = "unclear"
    revises: str = ""
    limitations: list[str] = Field(default_factory=list, max_length=6)


def anchored_quote(span):
    text = span.quote
    for anchor in span.anchor.split("; "):
        pos = text.find(anchor)
        if anchor and pos >= 0 and len(text) >= 12:
            start = max(0, pos - 125)
            quote = text[start:start + 300]
            if anchor in quote:
                return quote
    return ""


def validate(raw, index, state, edge):
    try:
        claim = Proposal.model_validate(raw)
    except ValidationError as error:
        return None, [{"code": "invalid_field", "field": ".".join(map(str, e["loc"])), "detail": e["msg"]}
                      for e in error.errors()[:8]]
    supports = list(dict.fromkeys(claim.supporting_evidence_ids))
    counters = list(dict.fromkeys(claim.counter_evidence_ids))
    available = state.observed | set(index.bound)
    errors = []
    invalid = [i for i in supports + counters if i not in available or i not in index.fragments]
    if invalid:
        errors.append({"code": "unknown_or_unread_evidence_id", "ids": invalid})
    span = index.bound.get(claim.anchor_id)
    quote = claim.proof or (anchored_quote(span) if span else "")
    if not span or claim.anchor_id not in supports:
        errors.append({"code": "missing_target_binding", "id": claim.anchor_id})
    elif (len(quote.strip()) < 12 or quote not in span.quote
          or not any(a and a in quote for a in span.anchor.split("; "))):
        errors.append({"code": "quote_or_marker_mismatch", "id": claim.anchor_id})
    elif span.location == "table" and claim.kind != "BENCHMARK_COMPARISON":
        errors.append({"code": "body_evidence_required", "id": claim.anchor_id})
    elif span.marker_grouped and claim.attribution_scope not in {"joint", "decomposed"}:
        errors.append({"code": "grouped_attribution_required", "id": claim.anchor_id})
    if claim.attribution_scope == "decomposed" and (
            len(claim.attributed_clause.strip()) < 12 or not any(
                claim.attributed_clause in index.fragments[i]["text"] for i in supports if i in index.fragments)):
        errors.append({"code": "missing_exact_attributed_clause"})
    if claim.kind not in BEHAVIORS:
        errors.append({"code": "unknown_behavior"})
    if (claim.kind in DIRECT or claim.kind in {"POSITIVE_EVALUATION", "NEGATIVE_EVALUATION", "BENCHMARK_COMPARISON"}
            ) and claim.actor != "current":
        errors.append({"code": "current_paper_actor_required"})
    if claim.kind in OBJECTS and claim.object not in OBJECTS[claim.kind]:
        errors.append({"code": "inconsistent_action_object"})
    if claim.kind == "METHOD_EXTENSION" and (claim.role != "extension" or not claim.modification.strip()):
        errors.append({"code": "missing_citing_modification"})
    if claim.kind == "BASELINE_RETRAINING" and (claim.role != "retraining" or len(supports) < 2):
        errors.append({"code": "missing_adjacent_training_evidence"})
    if claim.kind in DIRECT and claim.role in {"comparison", "discussion"}:
        errors.append({"code": "inconsistent_research_role"})
    if any(not getattr(claim, field).strip() for field in ("action", "reason", "contribution", "alternative")):
        errors.append({"code": "blank_claim_field"})
    if claim.kind == "POSITIVE_EVALUATION" and (
            claim.beneficiary != "target" or claim.sentiment != "positive" or claim.role != "discussion"):
        errors.append({"code": "unconfirmed_evaluation_beneficiary"})
    if claim.revises and (claim.revises not in state.claims or not counters
                          or not set(counters).difference(state.claims[claim.revises]["supporting_evidence_ids"])):
        errors.append({"code": "revision_requires_prior_claim_and_new_counterevidence"})
    if errors:
        return None, errors
    record = claim.model_dump()
    record.update(span=claim.anchor_id, proof=quote, subject=claim.actor, target_work_id=edge.target.key,
                  citing_work_id=edge.paper.key, target_contribution=claim.contribution, citing_modification=claim.modification,
                  alternative_explanations=[claim.alternative], supporting_evidence_ids=supports, counter_evidence_ids=counters,
                  page=span.page, verification_status="PENDING_REVIEW")
    seed = [edge.evidence_id, index.digest, claim.kind, claim.object, claim.attribution_scope, claim.anchor_id, quote,
            supports, counters, claim.revises]
    record["claim_id"] = "C-" + sha256(json.dumps(seed).encode()).hexdigest()[:20]
    record["evidence_fragments"] = [index.fragments[i] for i in dict.fromkeys(supports + counters)]
    return record, []


def findings(claims, index):
    result = {}
    for claim in claims.values():
        label = BEHAVIORS[claim["kind"]]
        span = index.bound.get(claim["anchor_id"])
        if not label or not span or claim["attribution_scope"] == "uncertain":
            continue
        if (span.marker_grouped or claim["attribution_scope"] == "joint") and label not in {Kind.BASELINE, Kind.BACKGROUND}:
            continue
        item = Finding(label=label, span_id=span.span_id, quote=claim["proof"], reason=claim["reason"],
                       confidence=.9, source="llm", target_contribution=claim["contribution"],
                       citing_action=claim["action"], limitations=" / ".join(claim["limitations"])[:500])
        claim["finding_id"] = item.finding_id
        result[item.finding_id] = item
    return list(result.values())


def review(model, edge, records, index, *, completeness=False, state=None, response_shape_retry=False):
    observed = set(index.bound) if state is None else (set(index.bound) | state.observed)
    available = [row for key, row in index.fragments.items() if key in observed]
    packet = dict(target=edge.target.title, citing=edge.paper.title, completeness=completeness,
                  sections=index.sections, reviewed_sections=sorted({row["section"] for row in available}),
                  claims=records, passages=available[-24:] if completeness else [],
                  questioned=(state.questions if state else {}))
    if state:
        packet["revision_candidates"] = [state.claims[r["revises"]] for r in records if r.get("revises") in state.claims]
    if response_shape_retry:
        packet["response_format_correction"] = (
            "Independently re-evaluate. Return a single flat object with a top-level verdict containing exactly "
            "ACCEPT, REJECT, or INVESTIGATE. Also include potential_missing_claims, unresolved_questions, "
            "and evidence_conflicts as arrays. Cite a supplied evidence_id or section for each missing claim."
        )
    return model.ask("claim_review", packet)
