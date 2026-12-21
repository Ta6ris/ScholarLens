from __future__ import annotations

import hashlib
import math
import random
import re

from .llm import Model
from .models import Citation, Paper, Representative, Scope, normalized, same_paper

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
    for paper, source in sorted(
        works, key=lambda x: (x[0].cited_by_count is not None, bool(x[0].doi)), reverse=True
    ):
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
        rate = (
            count / max(1, scope.to_year - (paper.year or scope.to_year) + 1) if count is not None else None
        )
        home = any(marker in attribution for marker in ("同时收录于学者主页", "主页列出该作", "学者主页条目"))
        public = bool(paper.pdf_links or paper.arxiv_id or paper.doi.startswith(("10.18653/", "10.21437/")))
        survey = any(
            token in f" {normalized(paper.title)} "
            for token in (" survey ", " a review ", " systematic review ")
        )
        contribution_signal = (1.0 if home else 0.88) * (0.72 if survey else 1.0)
        components = {
            "homepage_and_work_type": (12, contribution_signal),
            "public_access": (10, 1.0 if public else 0.3),
        }
        contribution_statement = re.search(
            r"\b(?:we (?:propose|introduce|present|develop\w*|report)|this (?:paper|work) (?:introduces|proposes|presents))\b.{15,180}",
            paper.abstract,
            re.I,
        )
        if paper.abstract:
            components["explicit_abstract_contribution"] = (8, 1.0 if contribution_statement else 0.4)
        if count is not None:
            components.update(
                total_citations=(25, math.log1p(count) / top),
                annualized_citations=(15, min(1.0, math.log1p(rate) / 4)),
            )
        recent = [
            paper.citation_history[year]
            for year in range(scope.to_year - 3, scope.to_year)
            if year in paper.citation_history and year >= (paper.year or 0)
        ]
        if recent:
            components["recent_activity"] = (10, min(1.0, math.log1p(sum(recent) / len(recent)) / 4))
            if len(recent) >= 2:
                growth = (recent[-1] - recent[0]) / max(1, recent[-1] + recent[0])
                components["recent_growth"] = (10, (growth + 1) / 2)
        if paper.citation_percentile is not None:
            components["normalized_percentile"] = (10, paper.citation_percentile)
        score = sum(weight * value for weight, value in components.values()) / sum(
            weight for weight, _ in components.values()
        )
        if count is None:
            score *= 0.70
        if scope.focus and normalized(scope.focus) in normalized(f"{paper.title} {paper.topic} {area}"):
            score += 0.15
        rows.append(
            {
                "paper": paper.model_dump(mode="json"),
                "key": paper.key,
                "domain": area,
                "score": round(score, 6),
                "annualized_count": rate,
                "homepage_match": home,
                "recent_complete_years": recent,
                "mature": bool(paper.year and scope.to_year - paper.year >= 8),
                "components": {
                    name: {"weight": weight, "value": round(value, 6)}
                    for name, (weight, value) in components.items()
                },
                "metric_source": paper.count_source,
                "metric_date": paper.metrics_retrieved_at,
                "contribution_input": paper.abstract[:1600],
                "contribution_signal_source": paper.openalex_id or next(iter(paper.sources), ""),
                "contribution_signal_quote": contribution_statement[0] if contribution_statement else "",
                "public_link_signal": public,
                "survey_title": survey,
                "attribution": attribution,
            }
        )
    return sorted(
        rows, key=lambda row: (row["score"], row["paper"]["cited_by_count"] or 0, row["key"]), reverse=True
    )


def select_representatives(
    works: list[tuple[Paper, str]], scope: Scope, model: Model, scholarly=None
) -> tuple[list[Representative], list[dict]]:
    adaptive = model.settings.mechanism("progress")
    works = list(works)
    ranked = representative_shortlist(works, scope)
    if adaptive:
        for row in ranked:
            components = {k: v for k, v in row["components"].items() if k != "public_access"}
            row["score"] = round(
                sum(v["weight"] * v["value"] for v in components.values())
                / sum(v["weight"] for v in components.values()),
                6,
            )
            if row["paper"]["cited_by_count"] is None:
                row["score"] *= 0.70
            if scope.focus and normalized(scope.focus) in normalized(
                " ".join([row["paper"]["title"], row["paper"]["topic"], row["domain"]])
            ):
                row["score"] += 0.15
            row["observability"] = {"public_link": row["public_link_signal"]}
        ranked.sort(key=lambda row: row["score"], reverse=True)
    exclusions = set(scope.representative_exclusions)
    eligible = [
        row
        for row in ranked
        if not exclusions.intersection(
            row["paper"].get(field, "") for field in ("doi", "arxiv_id", "openalex_id", "semantic_id")
        )
        and row["key"] not in exclusions
    ]
    explored = eligible[: max(12, scope.representatives)]
    by_key = {row["key"]: row for row in explored}
    result = (
        model.ask(
            "representative_selection",
            {
                "count": min(scope.representatives, len(explored)),
                "focus": scope.focus,
                "candidates": [
                    {
                        "key": row["key"],
                        "title": row["paper"]["title"],
                        "year": row["paper"]["year"],
                        "citations": row["paper"]["cited_by_count"],
                        "source": row["paper"]["count_source"],
                        "topic": row["domain"],
                        "homepage": row["homepage_match"],
                        "public": row["public_link_signal"],
                        "priority_score": row["score"],
                        "abstract": row["contribution_input"],
                    }
                    for row in explored
                ],
            },
        )
        if explored and not scope.pilot_works
        else None
    )
    proposed = (result or {}).get("selected")
    llm_reasons = {}
    if isinstance(proposed, list) and len(proposed) == min(scope.representatives, len(explored)):
        for row in proposed:
            if (
                isinstance(row, dict)
                and isinstance(row.get("key"), str)
                and row["key"] in by_key
                and isinstance(row.get("reason"), str)
                and row["reason"].strip()
            ):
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
            winner = max(
                remaining,
                key=lambda row: (
                    row["score"]
                    + 0.22 * (row["domain"] not in areas and row["domain"] != "其他")
                    + 0.10 * (lacks_mature and row["mature"])
                ),
            )
            selected.append(winner)
            remaining.remove(winner)
    overrides = scope.representative_overrides
    if overrides:
        choices = {row["key"]: row for row in eligible}
        if len(overrides) > scope.representatives or any(
            key not in choices or not reason.strip() for key, reason in overrides.items()
        ):
            raise ValueError("代表作人工调整须指定候选标识、理由及有效名额")
        selected = [choices[key] for key in overrides] + [
            row for row in selected + eligible if row["key"] not in overrides
        ]
        selected = list({row["key"]: row for row in selected}.values())[: scope.representatives]
    if adaptive and selected and scholarly and model.settings.llm_enabled:
        from .portfolio import review

        selected = review(model, scope, scholarly, selected, eligible)
    output = []
    for row in selected:
        paper = Paper.model_validate(row["paper"])
        citations = (
            f"{paper.count_source} 被引 {paper.cited_by_count} 次"
            if paper.cited_by_count is not None
            else "被引数未取得"
        )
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
        output.append(
            Representative(
                paper=paper,
                reason=reason,
                attribution=row["attribution"],
                contribution=paper.abstract[:1600],
                contribution_source=paper.sources[0] if paper.abstract and paper.sources else "",
                selection_basis={
                    "rank": ranked.index(row) + 1,
                    "components": row["components"],
                    "manual_reason": overrides.get(row["key"], ""),
                },
            )
        )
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
            if any(
                getattr(left, field) and getattr(left, field) == getattr(right, field)
                for field in ("openalex_id", "orcid", "semantic_id")
            ):
                return "标识符确认作者重合"
    matches = {normalized(a.name) for a in first.authors} & {normalized(a.name) for a in second.authors}
    return "存在同名作者，待核验" if matches else "未发现作者重合线索"


def sample_citations(
    target: Paper, pool: list[tuple[Paper, list[str]]], scope: Scope, *, leads=None
) -> list[Citation]:
    budget = len(pool) if scope.all_candidates else scope.candidates_per_work
    remaining = list(pool)
    output = []

    def take(rows, count: int, reason: str) -> None:
        for paper, relations in rows[:count]:
            output.append(
                Citation(
                    target=target,
                    paper=paper,
                    relations=relations,
                    sample_reason=reason,
                    author_overlap=author_overlap(target, paper),
                )
            )
            remaining.remove((paper, relations))

    if scope.pilot_works:
        from .locator import model_alias

        alias = model_alias(target) or target.title.split(":")[0]

        def signal(row):
            paper = row[0]
            return (
                paper.key in (leads or set()),
                alias.casefold() in (paper.title + " " + paper.abstract).casefold(),
                author_overlap(target, paper) != "标识符确认作者重合",
                bool(paper.arxiv_id or paper.pdf_links),
                paper.cited_by_count or 0,
            )

        ordered = sorted(remaining, key=signal, reverse=True)
        for row in ordered[:budget]:
            take([row], 1, "试查行为线索" if row[0].key in (leads or set()) else "名称、作者与全文线索")
        return output
    sorted_count = sorted(remaining, key=lambda row: (row[0].cited_by_count or -1, row[0].key), reverse=True)
    take(sorted_count, min(len(remaining), max(1, budget * 4 // 10)), "高被引候选")
    sorted_access = sorted(
        remaining,
        key=lambda row: (
            bool(row[0].pdf_links or row[0].arxiv_id or row[0].doi.startswith(("10.18653/", "10.21437/"))),
            domain(row[0]) == domain(target),
            row[0].cited_by_count or -1,
            row[0].key,
        ),
        reverse=True,
    )
    take(sorted_access, min(len(remaining), budget * 3 // 10), "有公开全文线索或方向相关")
    seed = scope.seed + int(hashlib.sha256(target.key.encode()).hexdigest()[:12], 16)
    randomized = sorted(remaining, key=lambda row: row[0].key)
    random.Random(seed).shuffle(randomized)
    take(randomized, min(len(remaining), budget - len(output)), "固定种子抽样")
    return output
