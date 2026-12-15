"""Second, blind classification of positive claims. Preserve rejected proposals."""
from .analysis import POSITIVE, SUBSTANTIVE
from .models import Kind, Status, Decision


def agrees(reply, finding):
    proof = (reply or {}).get("proof")
    return (bool(reply) and reply.get("label") == finding.label.function
            and isinstance(proof, str) and len(proof.strip()) >= 12 and proof in finding.quote)


def audit(store, model):
    if not model.settings.llm_enabled:
        return
    items, people = store.read_evidence()
    for key, item in items.items():
        spans = {s.span_id:s for s in item.excerpts}
        rejected = []
        for finding in item.findings:
            if finding.label not in POSITIVE:
                continue
            marker = f"audit:{key}:{finding.finding_id}"
            if store.get(marker):
                continue
            span = spans[finding.span_id]
            reply = model.ask("attribution", {"target":item.target.title, "citing":item.citing.title,
                              "quote":finding.quote,"context":span.context, "anchor":span.anchor})
            approved = agrees(reply, finding)
            reason = str((reply or {}).get("reason") or "缺少有效复核结果")[:350]
            log = dict(evidence_id=key, finding=finding.model_dump(mode="json"), approved=approved,
                       verdict=reply, reason=reason)
            store.event("attribution_check", log)
            if approved:
                store.put(marker, log)
            else:
                rejected.append(finding)
            store.decision(Decision(trigger="attribution_check", observation=finding.quote[:300],
                                    action="隐藏原始标签与理由，独立检查引用方行为", tool="模型与逐字校验",
                                    result=reason, decision="保留原判定" if approved else "移出正向结论并保留复核记录",
                                    evidence_ids=[key]))
        if not rejected:
            continue
        kept = [f for f in item.findings if f not in rejected]
        labels = list(dict.fromkeys(f.label for f in kept))
        support = {k:list(dict.fromkeys(f.span_id for f in kept if f.label == k)) for k in labels}
        modes = {f.source for f in kept}
        revised = item.model_copy(update=dict(findings=kept, labels=labels, support=support,
            kind=next((k for k in labels if k in SUBSTANTIVE), labels[0] if labels else Kind.UNKNOWN),
            classifier="mixed" if len(modes)>1 else next(iter(modes),""),
            confidence=max((f.confidence for f in kept),default=0),
            status=Status.VERIFIED if kept else Status.NEEDS_REVIEW,
            stage="classified" if kept else "located_unknown",
            reason=" ".join(dict.fromkeys(f.reason for f in kept)) + " 正向片段未通过独立复核，详见轨迹。"))
        store.save_evidence(revised,[p for p in people if p.evidence_id==key])
