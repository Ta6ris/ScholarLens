from __future__ import annotations

from collections import Counter

from pydantic import ValidationError

from .analysis import ModelFinding, NEEDS_DIRECT_ATTRIBUTION
from .models import Kind, Status


def audit_history(store) -> dict:
    events = [row for row in store.events("llm") if row.get("prompt") == "citation_analysis"]
    statuses = Counter()
    actions = Counter()
    fields = Counter()
    rows = []
    kind_lookup = {kind.function: kind for kind in Kind}
    for event in events:
        statuses[event["result"]] += 1
        if event["result"] != "parsed":
            continue
        output = event.get("output") or {}
        action = output.get("action") or "missing"
        actions[action] += 1
        excerpts = {span["span_id"]: span for span in event.get("input", {}).get("excerpts", [])}
        checks = []
        for raw in output.get("findings") or []:
            failures = []
            try:
                item = ModelFinding.model_validate(raw)
            except ValidationError:
                checks.append({"reason": ["schema"]})
                fields["schema"] += 1
                continue
            span = excerpts.get(item.span_id)
            kind = kind_lookup.get(item.citation_function)
            if not span or not kind or kind == Kind.UNKNOWN:
                failures.append("unknown_span_or_kind")
            if item.ambiguity or item.verification_status != Status.VERIFIED or item.confidence < .75:
                failures.append("model_abstention_or_confidence")
            if span and item.evidence_span not in span["quote"]:
                failures.append("non_verbatim")
            if span and not any(anchor in item.evidence_span for anchor in span["anchor"].split("; ")):
                failures.append("missing_anchor")
            if span and ((span["location"] == "table" and kind != Kind.BASELINE)
                         or (span.get("marker_grouped") and kind in NEEDS_DIRECT_ATTRIBUTION)):
                failures.append("invalid_attribution")
            fields.update(failures)
            checks.append({"span_id": item.span_id, "function": item.citation_function, "reason": failures,
                           "historical_action_allowed": action == "accept"})
        rows.append({"event_id": event["event_id"], "action": action, "checks": checks})
    evidence, _ = store.read_evidence()
    return {"source_run": store.run, "requests": dict(statuses), "response_actions": dict(actions),
            "response_gate_excluded": sum(count for action, count in actions.items() if action != "accept"),
            "finding_reasons_overlapping": dict(fields), "events": rows,
            "verified_relations": sum(item.status == Status.VERIFIED for item in evidence.values())}
