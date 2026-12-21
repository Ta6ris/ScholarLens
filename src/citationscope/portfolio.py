"""Evidence sufficiency review before freezing the representative set."""

from .models import Paper


def describe(row, cohort):
    pool = cohort.get("pool", [])
    probes = row.get("probes", [])
    gaps = []
    if not pool:
        gaps.append("未见引用图谱候选")
    if not probes:
        gaps.append("尚未开展全文试调查")
    elif not any(p["located"] for p in probes):
        gaps.append("试查样本中尚无可绑定引用")
    if cohort.get("openalex_status") or cohort.get("openalex_retry"):
        gaps.append("OpenAlex 覆盖有待复核")
    paper = row["paper"]
    return {
        "key": row["key"],
        "title": paper["title"],
        "topic": paper["topic"],
        "work_type": paper["work_type"],
        "contribution": row["contribution_input"][:650],
        "academic_score": row["score"],
        "resources": len(row.get("resources", [])),
        "author_leads": row.get("author_leads"),
        "observability": {
            "whole_pool": len(pool),
            "scheduled": len(cohort.get("sample", [])),
            "trial_attempts": len(probes),
            "bound_trials": sum(p["located"] for p in probes),
            "public_link": row["public_link_signal"],
            "source_counts": cohort.get("source_counts", {}),
        },
        "trial_claims": [
            {"paper": p["paper"], "semantic": p.get("semantic", [])[:3]} for p in probes if p.get("semantic")
        ][:4],
        "gaps": gaps,
    }


def review(model, scope, scholarly, chosen, ranked):
    from .active_search import expand
    from .discovery import sample_citations

    store = model.store
    eligible = {r["key"]: r for r in [*chosen, *ranked[: max(12, scope.representatives + 6)]]}
    current = {r["key"]: r for r in chosen}
    checked = set()

    def cohort(row):
        return store.get("candidate:" + row["key"]) or {}

    for _ in range(3):
        packet = [describe(x, cohort(x)) for x in eligible.values()]
        reply = model.ask(
            "portfolio_review",
            {
                "selected": list(current),
                "candidates": packet,
                "focus": scope.focus,
                "checked": sorted(checked),
                "protected": list(scope.representative_overrides),
            },
        )
        if not reply:
            break
        action, key = reply.get("action"), reply.get("key")
        if action == "probe" and isinstance(key, str) and key in eligible and key not in checked:
            checked.add(key)
            target = Paper.model_validate(eligible[key]["paper"])
            existing = cohort(eligible[key])
            if not existing:
                pool, counts = scholarly.citations(target, scope)
                sample = sample_citations(target, pool, scope)
                existing = dict(
                    source_counts=counts,
                    deduplicated_pool=len(pool),
                    pool=[dict(paper=p.model_dump(mode="json"), relations=r) for p, r in pool],
                    sample=[e.model_dump(mode="json") for e in sample],
                    openalex_status=getattr(scholarly, "citation_gap", ""),
                )
            if model.settings.mechanism("retrieval"):
                existing = expand(model, scholarly, scope, target, existing)
            store.put("candidate:" + key, existing)
            continue
        rows = reply.get("choices")
        if action == "finish" and isinstance(rows, list):
            selected = {
                r["key"]: r
                for r in rows
                if isinstance(r, dict)
                and isinstance(r.get("key"), str)
                and r["key"] in eligible
                and str(r.get("reason", "")).strip()
            }
            if len(selected) == len(current) and set(scope.representative_overrides) <= selected.keys():
                current = {key: eligible[key] for key in selected}
                for key, item in selected.items():
                    current[key]["agent_reason"] = str(item["reason"])[:500]
            break
        break
    for row in eligible.values():
        available = describe(row, cohort(row))
        row["observability"] = available["observability"]
        row["evidence_gap"] = available["gaps"]
        row["portfolio_status"] = (
            "SELECTED" if row["key"] in current else "UNRESOLVED" if available["gaps"] else "RESERVE"
        )
    store.event(
        "portfolio_review",
        {
            "selected": list(current),
            "additional_checks": sorted(checked),
            "candidate_status": {key: v["portfolio_status"] for key, v in eligible.items()},
        },
    )
    return list(current.values())
