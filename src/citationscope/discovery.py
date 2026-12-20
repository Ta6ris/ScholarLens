from __future__ import annotations

import hashlib
import json
import math
import random
import re
import time

from .llm import Model
from .models import Citation, Decision, Paper, Representative, Scope, normalized, same_paper
from .scholarly import Scholarly, open_alex_paper
from .store import Store

TOPICS = {
    "科学语言模型": ("chemical", "scientific", "scieval", "chemistry", "chemfdm"),
    "多模态与交互": ("multimodal", "multi modal", "mobile gui", "meta gui", "visual", "interaction"),
    "语音与音频": ("speech", "acoustic", "audio", "speaker", "keyword spotting", "asr", "text to speech"),
    "对话系统": ("dialogue", "dialog", "conversational", "spoken language understanding"),
    "语言模型与语义解析": ("language model", "semantic parsing", "text to sql", "slot filling"),
}


def domain(paper: Paper) -> str:
    title = " " + normalized(paper.title) + " "
    topic = " " + normalized(paper.topic) + " "
    for text in (title, topic):
        for name, terms in TOPICS.items():
            if any(f" {term} " in text for term in terms):
                return name
    return "其他"


def consolidate(works):
    from .models import merge_papers
    merged = []
    for paper, source in sorted(works, key=lambda x: (x[0].cited_by_count is not None, bool(x[0].doi)), reverse=True):
        for i, (prior, attribution) in enumerate(merged):
            if same_paper(prior, paper):
                merged[i] = merge_papers(prior, paper), attribution + " / " + source
                break
        else:
            merged.append((paper, source))
    return merged


def representative_shortlist(works: list[tuple[Paper, str]], scope: Scope) -> list[dict]:
    works = consolidate(works)
    scores = [math.log1p(paper.cited_by_count) for paper, _ in works if paper.cited_by_count is not None]
    top = max(scores, default=1) or 1
    rows = []
    for paper, attribution in works:
        area = domain(paper)
        count = paper.cited_by_count
        rate = count / max(1, scope.to_year - (paper.year or scope.to_year) + 1) if count is not None else None
        home = any(marker in attribution for marker in ("同时收录于学者主页", "主页列出该作", "学者主页条目"))
        public = bool(paper.pdf_links or paper.arxiv_id or paper.doi.startswith(("10.18653/", "10.21437/")))
        survey = any(token in f" {normalized(paper.title)} "
                     for token in (" survey ", " a review ", " systematic review "))
        contribution_signal = (1.0 if home else .88) * (.72 if survey else 1.0)
        components = {"homepage_and_work_type": (12, contribution_signal), "public_access": (10, 1.0 if public else .3)}
        contribution_statement = re.search(
            r"\b(?:we (?:propose|introduce|present|develop\w*|report)|this (?:paper|work) (?:introduces|proposes|presents))\b.{15,180}",
            paper.abstract, re.I,
        )
        if paper.abstract:
            components["explicit_abstract_contribution"] = (8, 1.0 if contribution_statement else .4)
        if count is not None:
            components.update(total_citations=(25, math.log1p(count) / top),
                              annualized_citations=(15, min(1.0, math.log1p(rate) / 4)))
        recent = [paper.citation_history[year] for year in range(scope.to_year - 3, scope.to_year)
                  if year in paper.citation_history and year >= (paper.year or 0)]
        if recent:
            components["recent_activity"] = (10, min(1.0, math.log1p(sum(recent) / len(recent)) / 4))
            if len(recent) >= 2:
                growth = (recent[-1] - recent[0]) / max(1, recent[-1] + recent[0])
                components["recent_growth"] = (10, (growth + 1) / 2)
        if paper.citation_percentile is not None:
            components["normalized_percentile"] = (10, paper.citation_percentile)
        score = sum(weight * value for weight, value in components.values()) / sum(weight for weight, _ in components.values())
        if count is None:
            score *= .70
        if scope.focus and normalized(scope.focus) in normalized(f"{paper.title} {paper.topic} {area}"):
            score += .15
        rows.append({"paper": paper.model_dump(mode="json"), "key": paper.key, "domain": area,
                     "score": round(score, 6), "annualized_count": rate, "homepage_match": home,
                     "recent_complete_years": recent, "mature": bool(paper.year and scope.to_year - paper.year >= 8),
                     "components": {name: {"weight": weight, "value": round(value, 6)}
                                    for name, (weight, value) in components.items()},
                     "metric_source": paper.count_source, "metric_date": paper.metrics_retrieved_at,
                     "contribution_input": paper.abstract[:1600],
                     "contribution_signal_source": paper.openalex_id or next(iter(paper.sources), ""),
                     "contribution_signal_quote": contribution_statement[0] if contribution_statement else "",
                     "public_link_signal": public, "survey_title": survey, "attribution": attribution})
    return sorted(rows, key=lambda row: (row["score"], row["paper"]["cited_by_count"] or 0, row["key"]), reverse=True)


def select_representatives(works: list[tuple[Paper, str]], scope: Scope, model: Model, scholarly=None) -> tuple[list[Representative], list[dict]]:
    adaptive = model.settings.mechanism("progress")
    works = list(works)
    ranked = representative_shortlist(works, scope)
    if adaptive:
        for row in ranked:
            components = {k: v for k, v in row["components"].items() if k != "public_access"}
            row["score"] = round(sum(v["weight"] * v["value"] for v in components.values()) /
                                 sum(v["weight"] for v in components.values()), 6)
            if row["paper"]["cited_by_count"] is None:
                row["score"] *= .70
            if scope.focus and normalized(scope.focus) in normalized(" ".join(
                    [row["paper"]["title"], row["paper"]["topic"], row["domain"]])):
                row["score"] += .15
            row["observability"] = {"public_link": row["public_link_signal"]}
        ranked.sort(key=lambda row: row["score"], reverse=True)
    exclusions = set(scope.representative_exclusions)
    eligible = [row for row in ranked if not exclusions.intersection(
        row["paper"].get(field, "") for field in ("doi", "arxiv_id", "openalex_id", "semantic_id")
    ) and row["key"] not in exclusions]
    explored = eligible[:max(12, scope.representatives)]
    by_key = {row["key"]: row for row in explored}
    result = model.ask("representative_selection", {
        "count": min(scope.representatives, len(explored)), "focus": scope.focus,
        "candidates": [{"key": row["key"], "title": row["paper"]["title"], "year": row["paper"]["year"],
                        "citations": row["paper"]["cited_by_count"], "source": row["paper"]["count_source"],
                        "topic": row["domain"], "homepage": row["homepage_match"], "public": row["public_link_signal"],
                        "priority_score": row["score"], "abstract": row["contribution_input"]} for row in explored],
    }) if explored and not scope.pilot_works else None
    proposed = (result or {}).get("selected")
    llm_reasons = {}
    if isinstance(proposed, list) and len(proposed) == min(scope.representatives, len(explored)):
        for row in proposed:
            if (isinstance(row, dict) and isinstance(row.get("key"), str) and row["key"] in by_key
                    and isinstance(row.get("reason"), str) and row["reason"].strip()):
                llm_reasons[row["key"]] = row["reason"].strip()[:300]
    if scope.pilot_works and scholarly:
        from .pilot import trial
        selected = trial(eligible, scope, scholarly, model)
    elif len(llm_reasons) == min(scope.representatives, len(explored)) and llm_reasons:
        selected = [by_key[key] for key in llm_reasons]
    else:
        llm_reasons.clear()
        selected = []
        remaining = eligible.copy()
        while remaining and len(selected) < scope.representatives:
            areas = {row["domain"] for row in selected}
            lacks_mature = not any(row["mature"] for row in selected)
            winner = max(remaining, key=lambda row: (
                row["score"] + .22 * (row["domain"] not in areas and row["domain"] != "其他")
                + .10 * (lacks_mature and row["mature"])
            ))
            selected.append(winner)
            remaining.remove(winner)
    overrides = scope.representative_overrides
    if overrides:
        choices = {row["key"]: row for row in eligible}
        if len(overrides) > scope.representatives or any(key not in choices or not reason.strip() for key, reason in overrides.items()):
            raise ValueError("代表作人工调整须指定候选标识、理由及有效名额")
        selected = ([choices[key] for key in overrides] + [row for row in selected + eligible if row["key"] not in overrides])
        selected = list({row["key"]: row for row in selected}.values())[:scope.representatives]
    if adaptive and selected and scholarly and model.settings.llm_enabled:
        from .portfolio import review
        selected = review(model, scope, scholarly, selected, eligible)
    output = []
    for row in selected:
        paper = Paper.model_validate(row["paper"])
        citations = f"{paper.count_source} 被引 {paper.cited_by_count} 次" if paper.cited_by_count is not None else "被引数未取得"
        reason = f"{row['domain']}，{paper.year} 年，{citations}，调查优先级 {row['score']:.3f}。"
        if row["public_link_signal"]:
            reason += "已有公开全文入口线索。"
        if row["survey_title"]:
            reason += "题名标明综述，保留以覆盖研究方向。"
        if "investigation" in row:
            reason += f"试调查综合分 {row['investigation']:.3f}，关联资源 {len(row['resources'])} 项，评测隔离 {row['held_out']} 条试查关系。"
        elif row["key"] in llm_reasons:
            reason += f"模型排序说明为「{llm_reasons[row['key']]}」。"
        else:
            reason += "按候选优先级与研究方向覆盖逐篇选取。"
        if row.get("agent_reason"):
            reason += "自主选文依据：" + row["agent_reason"]
        if row["key"] in overrides:
            reason += f"人工保留理由为「{overrides[row['key']]}」。"
        output.append(Representative(paper=paper, reason=reason, attribution=row["attribution"],
                                     contribution=paper.abstract[:1600],
                                     contribution_source=paper.sources[0] if paper.abstract and paper.sources else "",
                                     selection_basis={"rank": ranked.index(row) + 1, "components": row["components"],
                                                      "manual_reason": overrides.get(row["key"], "")}))
    for row in ranked:
        row["selected"] = row in selected
        if row["selected"]:
            row["selection_reason"] = next(item.reason for item in output if item.paper.key == row["key"])
        elif row not in eligible:
            row["selection_reason"] = "按配置排除已调查作品及其已知版本。"
        else:
            row["selection_reason"] = "本轮名额由优先级和方向覆盖更合适的候选占用。"
        if adaptive:
            row.setdefault("portfolio_status", "UNRESOLVED")
            row.setdefault("evidence_gap", "尚未取得充分试查材料")
            if row["selected"]:
                row["portfolio_status"] = "SELECTED"
    # Keep excluded version identifiers auditable without adding duplicate candidates.
    if exclusions:
        keys = {row["key"] for row in ranked}
        for paper, source in works:
            ids = {paper.key, paper.doi, paper.arxiv_id, paper.openalex_id, paper.semantic_id}
            if paper.key not in keys and exclusions.intersection(ids):
                audit = representative_shortlist([(paper, source)], scope)[0]
                audit.update(selected=False, selection_reason="按配置排除的合并版本。", audit_only=True)
                ranked.append(audit)
                keys.add(paper.key)
    return output, ranked


def author_overlap(first: Paper, second: Paper) -> str:
    for left in first.authors:
        for right in second.authors:
            if any(getattr(left, field) and getattr(left, field) == getattr(right, field)
                   for field in ("openalex_id", "orcid", "semantic_id")):
                return "标识符确认作者重合"
    matches = {normalized(a.name) for a in first.authors} & {normalized(a.name) for a in second.authors}
    return "存在同名作者，待核验" if matches else "未发现作者重合线索"


def sample_citations(target: Paper, pool: list[tuple[Paper, list[str]]], scope: Scope, *, leads=None) -> list[Citation]:
    budget = len(pool) if scope.all_candidates else scope.candidates_per_work
    remaining = list(pool)
    output = []

    def take(rows, count: int, reason: str) -> None:
        for paper, relations in rows[:count]:
            output.append(Citation(target=target, paper=paper, relations=relations, sample_reason=reason,
                                   author_overlap=author_overlap(target, paper)))
            remaining.remove((paper, relations))

    if scope.pilot_works:
        from .locator import model_alias
        alias = model_alias(target) or target.title.split(":")[0]
        def signal(row):
            paper = row[0]
            return (paper.key in (leads or set()), alias.casefold() in (paper.title+" "+paper.abstract).casefold(),
                    author_overlap(target,paper)!="标识符确认作者重合", bool(paper.arxiv_id or paper.pdf_links),
                    paper.cited_by_count or 0)
        ordered = sorted(remaining,key=signal,reverse=True)
        for row in ordered[:budget]:
            take([row],1,"试查行为线索" if row[0].key in (leads or set()) else "名称、作者与全文线索")
        return output
    sorted_count = sorted(remaining, key=lambda row: (row[0].cited_by_count or -1, row[0].key), reverse=True)
    take(sorted_count, min(len(remaining), max(1, budget * 4 // 10)), "高被引候选")
    sorted_access = sorted(remaining, key=lambda row: (
        bool(row[0].pdf_links or row[0].arxiv_id or row[0].doi.startswith(("10.18653/", "10.21437/"))),
        domain(row[0]) == domain(target), row[0].cited_by_count or -1, row[0].key,
    ), reverse=True)
    take(sorted_access, min(len(remaining), budget * 3 // 10), "有公开全文线索或方向相关")
    seed = scope.seed + int(hashlib.sha256(target.key.encode()).hexdigest()[:12], 16)
    randomized = sorted(remaining, key=lambda row: row[0].key)
    random.Random(seed).shuffle(randomized)
    take(randomized, min(len(remaining), budget - len(output)), "固定种子抽样")
    return output


def discover(store: Store, scholarly: Scholarly, model: Model, scope: Scope) -> None:
    if not store.get("representatives"):
        profile, home_works = scholarly.homepage(scope)
        identifier, comparisons = scholarly.resolve_scholar(scope, home_works)
        from . import inquiry
        if not identifier and comparisons and home_works and inquiry.enabled(model):
            identifier = inquiry.resolve(model,scholarly,scope,home_works,comparisons)
        profile.update({"scholar": scope.scholar, "scholar_zh": scope.scholar_zh,
                        "institution": scope.institution, "openalex_id": identifier, "configured_orcid": scope.orcid,
                        "author_candidates": comparisons, "homepage_works": len(home_works)})
        store.put("scholar", profile)
        store.put("homepage_publications", [paper.model_dump(mode="json") for paper in home_works])
        if not identifier:
            store.decision(Decision(
                trigger="scholar_identity_uncertain", observation="主页及机构证据未能唯一绑定 OpenAlex 作者 ID。",
                action="按主页论文和公开元数据交叉校对", tool="学者主页、Crossref",
                result=f"主页识别到 {len(home_works)} 条作品记录。", decision="仅按可追溯主页条目归属论文。",
            ))
        works = scholarly.target_works(scope, home_works, identifier)
        representatives, ranking = select_representatives(works, scope, model, scholarly)
        store.put("representative_ranking", ranking)
        store.put("representatives", [item.model_dump(mode="json") for item in representatives])
        store.event("selection", {"representatives": len(representatives), "scored_candidates": len(ranking)})

    for item in store.get("representatives") or []:
        representative = Representative.model_validate(item)
        target = representative.paper
        state_key = f"candidate:{target.key}"
        from . import inquiry
        existing = store.get(state_key)
        if model.settings.mechanism("retrieval"):
            frozen = set(store.get("analysis_plan") or []) if store.get("frozen_order") else set()
            protected = [row for row in (existing or {}).get("sample", [])
                         if Citation.model_validate(row).evidence_id in frozen]
            refresh = (existing and existing.get("openalex_retry")
                       and (not scholarly.web.health or scholarly.web.health.snapshot("api.openalex.org")["available"])
                       and scholarly.web.calls < scholarly.web.budget)
            if not existing or refresh:
                pool, counts = scholarly.citations(target, scope)
                graph = sample_citations(target, pool, scope)
                existing = {**(existing or {}), "source_counts": counts, "deduplicated_pool": len(pool),
                            "pool": [{"paper": p.model_dump(mode="json"), "relations": r} for p, r in pool],
                            "sample": [e.model_dump(mode="json") for e in graph],
                            "citation_graph_candidates": [e.model_dump(mode="json") for e in graph],
                            "openalex_retry": scholarly.citation_gap in {"http_429", "http_503", "source_cooldown"},
                            "openalex_status": scholarly.citation_gap}
            state = store.get("retrieval:" + target.key) or {}
            ready = any(r.get("ready_at") is not None and r["ready_at"] <= time.time() for r in state.get("queries", []))
            if inquiry.enabled(model) and (not frozen or ready or refresh):
                from .active_search import expand
                existing = expand(model, scholarly, scope, target, existing)
            if protected:
                selected_rows = {Citation.model_validate(row).evidence_id: row for row in protected}
                for row in existing["sample"]:
                    selected_rows.setdefault(Citation.model_validate(row).evidence_id, row)
                rows = list(selected_rows.values())
                existing["sample"] = rows if scope.all_candidates else rows[:max(len(protected), scope.candidates_per_work)]
            store.put(state_key, existing)
            if not existing["sample"]:
                store.event("representative_coverage_gap", {"target": target.key, "openalex": existing.get("openalex_status"),
                                                            "sources": existing["source_counts"]})
            continue
        if existing:
            if inquiry.enabled(model) and "research_queries" not in existing:
                store.put(state_key,inquiry.expand(model,scholarly,scope,target,existing))
            continue
        pool, counts = scholarly.citations(target, scope)
        sample = sample_citations(target, pool, scope)
        store.put(state_key, {
            "source_counts": counts, "deduplicated_pool": len(pool),
            "pool": [{"paper": paper.model_dump(mode="json"), "relations": sources} for paper, sources in pool],
            "sample": [edge.model_dump(mode="json") for edge in sample],
        })
        if inquiry.enabled(model):
            store.put(state_key,inquiry.expand(model,scholarly,scope,target,store.get(state_key)))
        if counts.get("OpenCitations"):
            store.decision(Decision(
                trigger="citation_index_coverage_gap",
                observation=f"OpenAlex 与 Semantic Scholar 共返回 {counts.get('OpenAlex', 0) + counts.get('Semantic Scholar', 0)} 条未去重元数据记录。",
                action="以目标 DOI 请求开放引文边并补齐引用论文元数据", tool="OpenCitations、Crossref",
                result=f"归档 {counts['OpenCitations']} 条来源引文边，最终有 {len(pool)} 条去重候选。",
                decision="冻结样本并保留引文边来源。" if sample else "暂无可抽样引用论文。",
                evidence_ids=[edge.evidence_id for edge in sample],
            ))
        store.event("discovery", {"target": target.title, "pool": len(pool), "sample": len(sample), "sources": counts})

    if model.settings.mechanism("retrieval") and not store.get("frozen_order"):
        # Retry only ready requests here. Long cooldowns remain persisted for the next launch.
        for raw in store.get("representatives") or []:
            target = Paper.model_validate(raw["paper"])
            key = f"candidate:{target.key}"
            cohort = store.get(key)
            state = store.get("retrieval:" + target.key) or {}
            if cohort and any(r.get("ready_at") is not None and r["ready_at"] <= time.time()
                              for r in state.get("queries", [])):
                from .active_search import expand
                store.put(key, expand(model, scholarly, scope, target, cohort))


def unresolved_scope(store):
    """Keep an unresolved discovery run open for recovery on the same run ID."""
    if store.get("representatives"):
        return False
    store.event("discovery_inconclusive", {"reason": "No attributed representative works were obtained"})
    return True


def load_discovery(store: Store) -> tuple[list[Representative], dict[str, dict], list[Citation]]:
    representatives = [Representative.model_validate(row) for row in store.get("representatives") or []]
    cohorts, all_edges = {}, []
    for entry in representatives:
        key = entry.paper.key
        cohort = store.get(f"candidate:{key}") or {}
        cohorts[key] = cohort
        all_edges.extend(Citation.model_validate(row) for row in cohort.get("sample", []))
    return representatives, cohorts, all_edges


def enrich_snapshot(store: Store, source: Store, scope: Scope) -> None:
    if store.get("metric_snapshots") is not None:
        return
    representatives, _, _ = load_discovery(store)
    old = store.get("representative_ranking") or []
    ranking = [(Paper.model_validate(row["paper"]), row["attribution"]) for row in old]
    by_id = {item.openalex_id for item, _ in ranking if item.openalex_id}
    by_id.update(rep.paper.openalex_id for rep in representatives if rep.paper.openalex_id)
    metric_sources = {}
    papers = {}
    for event in source.events("http"):
        if event.get("source") != "OpenAlex" or "/works" not in event.get("url", "") or not event.get("file"):
            continue
        path = source.directory / event["file"]
        if not path.is_file():
            continue
        response = json.loads(path.read_bytes())
        for row in response.get("results", [response]):
            identifier = row.get("id")
            if identifier not in by_id or identifier in papers or "cited_by_count" not in row:
                continue
            papers[identifier] = open_alex_paper(row)
            metric_sources[identifier] = {"source": "OpenAlex", "retrieved_at": event.get("fetched_at", event["at"]),
                                          "query": event.get("final_url", event["url"]), "file": event["file"],
                                          "source_run": source.run}
    for paper in [item.paper for item in representatives] + [item for item, _ in ranking]:
        metrics = papers.get(paper.openalex_id)
        if metrics:
            paper.citation_history = metrics.citation_history
            paper.citation_percentile = metrics.citation_percentile
            paper.fwci = metrics.fwci
            paper.work_type = metrics.work_type
            paper.abstract = metrics.abstract or paper.abstract
            paper.metrics_retrieved_at = metric_sources[paper.openalex_id]["retrieved_at"]
    store.put("representatives", [item.model_dump(mode="json") for item in representatives])
    selected = {item.paper.key for item in representatives}
    if ranking:
        recomputed = [
            {**row, "selected_in_frozen_run": row["key"] in selected}
            for row in representative_shortlist(ranking, scope)
        ]
        store.put("ranking_recomputed", recomputed)
        by_key = {row["key"]: (n, row) for n, row in enumerate(recomputed, 1)}
        for rep in representatives:
            if rep.paper.key in by_key:
                rank, row = by_key[rep.paper.key]
                rep.reason = (f"复算排第 {rank}，覆盖{row['domain']}方向。"
                              f"近期完整年引文序列 {row['recent_complete_years']}。"
                              f"采用{row['metric_source']}归档指标。沿用原代表作以确保同样本比较。")
                rep.selection_basis = {"rank": rank, "score": row["score"], "components": row["components"],
                                       "snapshot": metric_sources.get(rep.paper.openalex_id), "frozen": True}
        store.put("representatives", [item.model_dump(mode="json") for item in representatives])
    store.put("metric_snapshots", metric_sources)
    store.event("archive_reuse", {"source_run": source.run, "representatives": len(representatives),
                                  "metric_sources": metric_sources})
