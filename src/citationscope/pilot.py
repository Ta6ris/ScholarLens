"""Freeze disjoint exploratory and confirmatory citation cohorts."""

import json
import random
import re
from pathlib import Path

from .ecosystem import investigate, resource_signal
from .fulltext import known_links, try_links
from .locator import locate_detail
from .models import Decision, Paper, normalized, same_paper
from .prefetch import prefetch


def shortlist(rows, count):
    pool = []
    for row in rows:
        candidate = Paper.model_validate(row["paper"])
        if any(same_paper(candidate, Paper.model_validate(x["paper"])) for x in pool):
            continue
        pool.append(row)
    # Multiple independent retrieval channels prevent a single ranking cutoff.
    channels = [
        pool,
        sorted(pool, key=lambda r: r["paper"].get("cited_by_count") or 0, reverse=True),
        sorted(pool, key=lambda r: (r["mature"], r["homepage_match"], r["score"]), reverse=True),
    ]
    choices = []
    for rank in range(len(pool)):
        for channel in channels:
            row = channel[rank]
            if row not in choices and len(choices) < count:
                choices.append(row)
    for row in pool:
        if row.get("prior_evidence") and row not in choices:
            choices.append(row)
    return choices


def score(row, pilot, papers, hints):
    n = max(1, len(pilot))
    names = {normalized(name) for person in hints.get("people", []) for name in person["names"]}
    important = sum(any(normalized(a.name) in names for a in p.authors) for p, _ in papers)
    data = {
        "academic": (25, row["score"]),
        "ecosystem": (20, resource_signal(row["resources"])),
        "use_signal": (20, sum((1 if x.get("positive", True) else 0.6) for x in pilot if x["technical"]) / n),
        "author_lead": (15, min(1, important / 2) if names else None),
        "contribution": (10, (0.5 * row["homepage_match"] + 0.5 * bool(row["contribution_signal_quote"]))),
        "access": (10, sum(x["located"] for x in pilot) / n),
    }
    row["signals"] = {k: v for k, (_, v) in data.items()}
    row["author_leads"] = important
    terms = [(w, v) for k, (w, v) in data.items() if v is not None and k not in {"use_signal", "access"}]
    row["multidimensional"] = round(sum(w * v for w, v in terms) / sum(w for w, _ in terms), 5)
    row["axes"] = dict(
        academic=row["score"],
        ecosystem=data["ecosystem"][1],
        evidence=0.65 * data["use_signal"][1]
        + 0.2 * data["access"][1]
        + 0.15 * (data["author_lead"][1] or 0),
    )
    row["investigation"] = round(0.45 * row["multidimensional"] + 0.55 * row["axes"]["evidence"], 5)


def portfolio(rows, limit):
    chosen = []
    remaining = list(rows)
    while remaining and len(chosen) < limit:
        domains = {r["domain"] for r in chosen}
        need_classic = not any(r["mature"] for r in chosen)

        def utility(row):
            diversity = 0.08 if row["domain"] not in domains and row["domain"] != "其他" else 0
            return row["investigation"] + diversity + 0.12 * (need_classic and row["mature"])

        winner = max(remaining, key=utility)
        remaining.remove(winner)
        winner["marginal_score"] = round(utility(winner), 5)
        chosen.append(winner)
    return chosen


def trial(rows, scope, scholarly, model=None, *, prepare_only=False):
    from .analysis import interpret, SUBSTANTIVE, POSITIVE
    from .gaps import packet
    from .models import Citation
    from .discovery import sample_citations, author_overlap

    web = scholarly.web
    store = web.store
    for row in rows:
        if row["key"] in scope.representative_overrides:
            row["prior_evidence"] = True
    choices = shortlist(rows, max(scope.pilot_works, scope.representatives))
    path = Path(scope.research_sources or "configs/kaiyu_public_sources.json")
    old_defaults = not model
    hints = (
        json.loads(path.read_text(encoding="utf8"))
        if path.is_file() and (scope.research_sources or old_defaults and scope.scholar == "Kai Yu")
        else {}
    )
    if not prepare_only and getattr(scholarly, "prepare_trials", None):
        scholarly.prepare_trials(choices)
    held_out = []
    for row in choices:
        target = Paper.model_validate(row["paper"])
        key = "pilot:" + target.key
        saved = store.get(key)
        if not saved:
            frozen = store.get("inputs:" + target.key)
            if frozen:
                pool = [(Paper.model_validate(p), links) for p, links in frozen["pool"]]
                counts = frozen["counts"]
            else:
                pool, counts = scholarly.citations(target, scope)
            ordered = sorted(
                pool, key=lambda item: (not known_links(item[0]), -(item[0].cited_by_count or 0))
            )
            sample = ordered[: scope.pilot_size]
            if len(ordered) > scope.pilot_size and scope.pilot_size > 1:
                sample[-1] = random.Random(scope.seed).choice(ordered[scope.pilot_size - 1 :])
            prefetch(web, [p for p, _ in sample])
            probes = []
            for paper, _ in sample:
                doc, blocks = try_links(paper, known_links(paper), scholarly, {})
                location = locate_detail(blocks, target, expanded=True, relaxed=True) if doc else None
                spans = location.excerpts if doc else []
                technical = next(
                    (
                        s
                        for s in spans
                        if not s.marker_grouped
                        and re.search(
                            r"\b(?:we|our (?:model|system|method))\b.{0,55}\b(?:adopt|extend|use|utilize|follow|build on|implement|leverage|employ)\w*\b|\b(?:pioneer|scalable|one of the few|state.of.the.art)\b",
                            s.quote,
                            re.I,
                        )
                    ),
                    None,
                )
                overlap = author_overlap(target, paper)
                hits = []
                if spans and model and model.settings.llm_enabled:
                    edge = Citation(target=target, paper=paper, relations=["pilot"], author_overlap=overlap)
                    hits, _, gap = interpret(
                        spans,
                        model,
                        edge,
                        True,
                        contribution=target.abstract,
                        evidence=packet(edge, location.reference, spans),
                    )
                    if hits or not gap:
                        technical = next(
                            (
                                s
                                for s in spans
                                if any(f.span_id == s.span_id and f.label in SUBSTANTIVE for f in hits)
                            ),
                            None,
                        )
                if overlap == "标识符确认作者重合":
                    technical = None
                probes.append(
                    dict(
                        paper=paper.model_dump(mode="json"),
                        located=bool(spans),
                        technical=bool(technical),
                        overlap=overlap,
                        positive=any(f.label in POSITIVE for f in hits),
                        semantic=[f.model_dump(mode="json") for f in hits],
                        pdf=doc.model_dump() if doc else None,
                        quote=technical.quote if technical else "",
                        page=technical.page if technical else None,
                    )
                )
            saved = dict(
                probes=probes,
                counts=counts,
                resources=investigate(web, target),
                pool=[(p.model_dump(mode="json"), links) for p, links in pool],
            )
            if model and model.settings.mechanism("retrieval"):
                saved["openalex_status"] = getattr(scholarly, "citation_gap", "")
            store.put(key, saved)
        if prepare_only:
            return
        held_out.extend(Paper.model_validate(x["paper"]) for x in saved["probes"])
        row["resources"] = saved["resources"]
        row["probes"] = [{**x, "paper": x["paper"]["title"]} for x in saved["probes"]]
        score(row, saved["probes"], [(Paper.model_validate(p), links) for p, links in saved["pool"]], hints)
        store.event("pilot", {"target": target.title, "score": row["investigation"]})
    for row in choices:
        target = Paper.model_validate(row["paper"])
        saved = store.get("pilot:" + target.key)
        pool = [(Paper.model_validate(p), links) for p, links in saved["pool"]]
        remaining = [(p, links) for p, links in pool if not any(same_paper(p, test) for test in held_out)]
        test = sample_citations(target, remaining, scope)
        leads = {Paper.model_validate(x["paper"]).key for x in saved["probes"] if x["technical"]}
        sample = sample_citations(target, pool, scope, leads=leads)
        row["held_out"] = len(pool) - len(remaining)
        cohort = {
            "source_counts": saved["counts"],
            "deduplicated_pool": len(pool),
            "holdout": [e.model_dump(mode="json") for e in test],
            "pool": [{"paper": p.model_dump(mode="json"), "relations": links} for p, links in pool],
            "sample": [edge.model_dump(mode="json") for edge in sample],
        }
        if model and model.settings.mechanism("retrieval"):
            reason = saved.get("openalex_status", "")
            cohort.update(
                openalex_status=reason, openalex_retry=reason in {"http_429", "http_503", "source_cooldown"}
            )
        store.put("candidate:" + target.key, cohort)
    from . import inquiry

    chosen = (
        inquiry.portfolio(model, choices, scope.representatives, scope.focus)
        if inquiry.enabled(model)
        else []
    )
    chosen = chosen or portfolio(choices, scope.representatives)
    store.decision(
        Decision(
            trigger="pilot_complete",
            observation=f"试查 {len(choices)} 篇作品、{len(held_out)} 条关系。",
            action="仅评测隔离试查论文，比较学术、生态、技术与身份线索",
            tool="portfolio",
            result=" / ".join(x["paper"]["title"] for x in chosen),
            decision="冻结正式调查队列，技术关键词与同名作者仅用于排序。",
        )
    )
    return chosen
