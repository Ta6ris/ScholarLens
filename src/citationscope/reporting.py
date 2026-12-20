from __future__ import annotations

import csv
import gzip
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

from markdown_it import MarkdownIt

from .analysis import RECOGNITION, SUBSTANTIVE
from .discovery import load_discovery
from .evidence_validator import validation
from .explorer import render_explorer
from .high_value import POSITIVE, case_counts, collect_high_value, linked_profiles
from .models import Evidence, EvidenceType, HighValueEvidence, Kind, Scope, Status
from .scholarly import Scholarly
from .store import Store

STAGES = ("fulltext_unavailable", "reference_unresolved", "reference_only", "located_unknown", "classified")


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def jsonlines(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8") as target:
        for row in rows:
            target.write(json.dumps(row, ensure_ascii=False) + "\n")


def table(path: Path, fields: list[str], rows) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as target:
        writer = csv.DictWriter(target, fields)
        writer.writeheader()
        for row in rows:
            cells = {}
            for field in fields:
                value = row.get(field)
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, ensure_ascii=False)
                if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
                    value = "'" + value
                cells[field] = value
            writer.writerow(cells)


def statistics(store: Store, cases: list[HighValueEvidence] | None = None) -> dict:
    representatives, cohorts, edges = load_discovery(store)
    evidence, identities = store.read_evidence()
    profiles = linked_profiles(store.get("research_profiles") or {})
    if cases is None:
        cases = collect_high_value(evidence, profiles)
    plan = set(store.get("analysis_plan") or [])
    manifest = store.get("manifest") or {}
    scope = Scope.model_validate(manifest.get("scope") or {})

    def summarize(group) -> dict:
        attempted = [evidence[edge.evidence_id] for edge in group if edge.evidence_id in evidence]
        states = Counter(item.status.value for item in attempted)
        labels = Counter(label.value for item in attempted if item.status == Status.VERIFIED for label in item.labels)
        stages = Counter(item.stage for item in attempted if item.stage)
        return {
            "candidates": len(group),
            "scheduled": sum(edge.evidence_id in plan for edge in group),
            "attempted": len(attempted),
            "pdf_obtained": sum(bool(item.document) for item in attempted),
            "body_located": sum(bool(item.excerpts) for item in attempted),
            "prose_located": sum(any(span.location == "body" and not span.table_comparison for span in item.excerpts)
                                 for item in attempted),
            "table_located": sum(any(span.location == "table" or span.table_comparison for span in item.excerpts)
                                  for item in attempted),
            "stages": {stage: stages[stage] for stage in STAGES},
            "status": {status.value: states.get(status.value, 0) for status in Status},
            "verified_labels": dict(labels),
            "classification_sources": dict(Counter(item.classifier or "unspecified" for item in attempted
                                                   if item.status == Status.VERIFIED)),
            "sample_citing_years": dict(sorted(Counter(edge.paper.year for edge in group if edge.paper.year).items())),
            "substantive": sum(bool(set(item.labels) & SUBSTANTIVE) and item.status == Status.VERIFIED
                               for item in attempted),
            "recognition": sum(bool(set(item.labels) & RECOGNITION) and item.status == Status.VERIFIED
                               for item in attempted),
            "positive_evidence": sum(bool(set(item.labels) & POSITIVE) and item.status == Status.VERIFIED
                                     for item in attempted),
            "resolved_nonpositive": sum(item.status == Status.VERIFIED and bool(item.labels)
                                        and not (set(item.labels) & POSITIVE)
                                        and {span.span_id for span in item.excerpts} <= {finding.span_id for finding in item.findings}
                                        for item in attempted),
        }

    total = summarize(edges)
    model_events = [row for row in store.events("llm") if row.get("prompt") == "citation_analysis"]
    config = store.get("research_config") or {}
    unified = config.get("harness") in {"V5", "V6.7", "V6.8"} and "entities" not in config.get("disabled", [])
    return {
        **total,
        "high_value": case_counts(cases, evidence, unified=unified),
        "important_people_verified": len({row["person_id"] for row in profiles
                                          if "person_id" in row and row["status"] == Status.VERIFIED}),
        "important_teams_verified": len({row["team_id"] for row in profiles
                                         if "team_id" in row and row["status"] == Status.VERIFIED}),
        "important_identity_pending": sum(row["status"] == Status.NEEDS_REVIEW for row in profiles),
        "pdf_coverage_of_candidates": total["pdf_obtained"] / len(edges) if edges else None,
        "pdf_coverage_of_attempts": total["pdf_obtained"] / total["attempted"] if total["attempted"] else None,
        "candidate_fill_rate": len(edges) / (len(representatives) * scope.candidates_per_work)
        if representatives and not scope.all_candidates else None,
        "location_rate_of_pdfs": total["body_located"] / total["pdf_obtained"] if total["pdf_obtained"] else None,
        "classification_rate_of_located": total["status"]["VERIFIED"] / total["body_located"] if total["body_located"] else None,
        "model_request_outcomes": dict(Counter(row["result"] for row in model_events)),
        "identity_records": len(identities),
        "verified_identity_records": sum(item.status == Status.VERIFIED for item in identities),
        "verified_public_role_records": sum(item.status == Status.VERIFIED and bool(item.public_roles) for item in identities),
        "decisions": len(store.events("decision")),
        "distinct_pdf_hashes": len({item.document.sha256 for item in evidence.values() if item.document}),
        "per_work": [
            {"title": rep.paper.title, "doi": rep.paper.doi,
             "observed_before_sampling": cohorts[rep.paper.key].get("deduplicated_pool", 0),
             "source_counts": cohorts[rep.paper.key].get("source_counts", {}),
             **summarize([edge for edge in edges if edge.target.key == rep.paper.key])}
            for rep in representatives
        ],
    }


def impact_metrics(store: Store) -> list[dict]:
    scope = Scope.model_validate(store.get("manifest")["scope"])
    representatives, _, _ = load_discovery(store)
    snapshots = store.get("metric_snapshots") or {}
    rows = []
    for item in representatives:
        paper = item.paper
        snapshot = snapshots.get(paper.openalex_id) if paper.count_source == "OpenAlex" else None
        age = scope.to_year - paper.year + 1 if paper.year and scope.to_year >= paper.year else None
        rows.append({
            "title": paper.title, "doi": paper.doi, "source": paper.count_source,
            "source_url": paper.openalex_id if paper.count_source == "OpenAlex" else next(iter(paper.sources), ""),
            "retrieved_at": (snapshot or {}).get("retrieved_at") or paper.metrics_retrieved_at or None,
            "retrieval_scope": "相应索引覆盖。年度序列为来源返回年份。当年数值为采集时的累计值。",
            "snapshot": snapshot, "total": paper.cited_by_count,
            "annualized": round(paper.cited_by_count / age, 2) if paper.cited_by_count is not None and age else None,
            "annualized_calendar_years": age, "annual_counts": dict(sorted(paper.citation_history.items())),
            "fwci": paper.fwci, "normalized_percentile": paper.citation_percentile,
        })
    return rows


def baseline_comparison(store: Store, evidence: dict[str, Evidence]) -> dict | None:
    manifest = store.get("manifest")
    if not manifest.get("reuse_from"):
        return None
    source = Store(store.directory, manifest["reuse_from"])
    try:
        baseline, _ = source.read_evidence()
        common = sorted(set(baseline) & set(evidence))
        pairs = []
        for key in common:
            before, after = baseline[key], evidence[key]
            pairs.append({
                "evidence_id": key, "same_pdf": bool(before.document and after.document and
                                                    before.document.sha256 == after.document.sha256),
                "before_located": bool(before.excerpts), "after_located": bool(after.excerpts),
                "before_status": before.status, "after_status": after.status,
            })
        matched = [row for row in pairs if row["same_pdf"]]
        return {
            "baseline_run": source.run, "run": store.run, "same_relation_sample": set(baseline) == set(evidence),
            "common_relations": len(common), "identical_pdf_pairs": len(matched), "pairs": pairs,
            "matched_pdf_metrics": {name: {
                "before": sum(row["before_located"] if name == "located" else row["before_status"] == Status.VERIFIED for row in matched),
                "after": sum(row["after_located"] if name == "located" else row["after_status"] == Status.VERIFIED for row in matched),
            } for name in ("located", "verified")},
        }
    finally:
        source.close()


def citing_genre(item: Evidence) -> str:
    title = item.citing.title.casefold()
    if re.search(r"\b(survey|literature review|review article|systematic review)\b", title) or item.citing.work_type == "review":
        return "综述"
    if "technical report" in title or item.citing.work_type == "report":
        return "技术报告"
    return ""


def md(value) -> str:
    text = escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"([\\`*_\[\]#])", r"\\\1", text)


def link(url: str, caption: str) -> str:
    return f"[{md(caption)}]({quote(url, safe=':/?&=%#;,+@!-._~')})" if url.startswith(("http://", "https://")) else md(caption)


def render_impact_case(case: HighValueEvidence, item: Evidence) -> list[str]:
    publication = "，".join(md(value) for value in (item.citing.venue, item.citing.year) if value) or "发表信息待补"
    return [
        f'<a id="{case.case_id}"></a>', "",
        f"**{md(item.citing.title)}**（{publication}）。目标为《{md(item.target.title)}》。"
        f" [{case.evidence_id}](#{case.evidence_id})", "",
        f"目标贡献为 {md(case.target_contribution)}", "",
        f"引用论文的行动是 {md(case.citing_action)}", "",
        md(case.attribution_reason), "",
        f"> {md(case.evidence_span)}", "",
        f"所在上下文为 {md(case.context[:700])}", "",
        f"{case.verification_status.value} · PDF 第 {case.page} 页 · {md(case.section)} · "
        f"锚点 `{md(case.citation_marker)}` · {link(case.source_url.split('#')[0] + f'#page={case.page}', '公开 PDF')}。"
        f" 归档哈希 `{case.pdf_sha256}`。", "",
        *(["核验限制为 " + " ".join(md(value) for value in case.limitations), ""] if case.limitations else []),
    ]


def impact_sections(cases: list[HighValueEvidence], evidence: dict[str, Evidence], profiles: list[dict]) -> list[str]:
    a_cases = [case for case in cases if case.evidence_type == EvidenceType.DISTINGUISHED]
    b_cases = [case for case in cases if case.evidence_type == EvidenceType.SUBSTANTIVE]
    by_identity = {row["identity_evidence_id"]: row for row in profiles}
    labels = {kind.function: kind.value for kind in POSITIVE}
    lines = ["## A 类 · 领域知名学者或重要团队的正向引用", ""]
    if not a_cases:
        lines.extend(["本轮已核查的正文与公开身份资料中，尚未找到同时满足两项条件的案例。", ""])
    for case in a_cases:
        purposes = "、".join(labels[kind] for kind in case.impact_types)
        lines.extend([f"### {purposes} · {case.evidence_id}", ""])
        for identifier in case.identity_evidence_ids:
            profile = by_identity[identifier]
            if profile.get("person_id"):
                affiliation = md("、".join(profile["affiliations"]))
                lines.extend([f"**{md(profile['name'])}**（{affiliation}）参与署名，位于第 {profile['author_position']} 位。"
                              f"身份记录 `{identifier}`。", ""])
                for claim in profile["distinctions"]:
                    date = claim.get("year") or claim.get("retrieved_at", "")[:10] or "来源未明示"
                    lines.extend([f"- {md(claim['title'])}（{md(date)}）。{md(claim['raw'])} "
                                  + link(claim["source"], "公开档案"), ""])
            else:
                lines.extend([f"**{md(profile['name'])}**（{md(profile['institution'])}）发布该论文。"
                              f"身份记录 `{identifier}`，对应年份 {profile.get('publication_year') or '见原文'}。", "",
                              md(profile["raw"]) + " " + link(profile["source"], "官方项目页"), ""])
        lines.extend(render_impact_case(case, evidence[case.evidence_id]))
    lines.extend(["## B 类 · 后续研究的实质性正向影响", ""])
    a_ids = {case.case_id[2:] for case in a_cases}
    shown = set()
    for kind in (Kind.PRAISE, Kind.ADOPTION, Kind.EXTENSION):
        lines.extend([f"### {kind.value}", ""])
        selected = [case for case in b_cases if kind.function in case.impact_types]
        if not selected:
            lines.extend(["本轮已核查材料中尚未验证这类证据。", ""])
        for case in selected:
            if case.case_id in shown:
                lines.extend([f"[{md(evidence[case.evidence_id].citing.title)}](#{case.case_id}) 的同一处原文也支持这项用途。", ""])
                continue
            shown.add(case.case_id)
            if case.case_id[2:] in a_ids:
                lines.extend([f"[同时见 A 类身份依据](#A-{case.case_id[2:]})。", ""])
            lines.extend(render_impact_case(case, evidence[case.evidence_id]))
    return lines


def report_text(store: Store, counts: dict, evidence: dict[str, Evidence], identities,
                metrics: list[dict], cases: list[HighValueEvidence], profiles: list[dict]) -> str:
    manifest = store.get("manifest")
    scope = Scope.model_validate(manifest["scope"])
    profile = store.get("scholar") or {}
    representatives, _, edges = load_discovery(store)
    runs = [event for event in store.events("phase_start") if event["phase"] in {"run", "analyze"}]
    latest = runs[-1] if runs else {}
    lines = [
        f"# {md(scope.scholar_zh or scope.scholar)}学术影响力调研",
        "",
        f"研究对象为{md(scope.institution_zh or scope.institution)}的 {md(scope.scholar_zh)}（{md(scope.scholar)}）。"
        f"调查范围为 {scope.from_year} 至 {scope.to_year} 年，运行编号为 `{store.run}`。",
        "",
        f"主页共解析 {profile.get('homepage_works', 0)} 条论文记录。"
        + (f"通过机构与主页论文或配置的 ORCID 锁定 {link(profile['openalex_id'], 'OpenAlex 作者档案')}。"
           if profile.get("openalex_id") else "OpenAlex 作者档案未唯一绑定。")
        + f" {link(profile.get('url', str(scope.homepage)), '公开主页')}",
        "",
        "## 摘要",
        "",
        f"入选 {len(representatives)} 篇代表作，冻结 {len(edges)} 条目标—后续论文关系。"
        f"本轮尝试 {counts['attempted']} 条关系，取得 {counts['pdf_obtained']} 条对应的匹配版全文，定位 "
        f"{counts['body_located']} 条正文或表格引用并核实 {counts['status']['VERIFIED']} 条分类。"
        f"A 类覆盖 {counts['high_value']['a_papers']} 篇，B 类覆盖 {counts['high_value']['b_papers']} 篇，"
        f"交叉 {counts['high_value']['overlap_papers']} 篇，合计 {counts['high_value']['distinct_papers']} 篇独立引用论文。",
        "",
        "## 代表作概览",
        "",
        "候选排序结合被引、近期引文趋势、主页归属、论文类型和开放入口，并考虑研究方向覆盖与成熟论文的入选机会。"
        "排序服务于调查取样。完整取舍见 [代表作候选排序](representative_ranking.json)。",
        "",
    ]
    if manifest.get("reuse_from"):
        lines.extend([f"本轮沿用运行 `{manifest['reuse_from']}` 冻结的代表作及候选。"
                      + ("全文样本沿用原运行，可直接比对。" if manifest.get("same_sample") else
                         "全文样本依据实时证据覆盖和年份、方向及论文类型重新排序。")
                      + " [复算候选排序](ranking_recomputed.json)", ""])
    if scope.representative_exclusions:
        lines.extend(["本轮配置排除了已调查作品及其已知版本。被排除的候选仍保留在排序记录中。", ""])
    if profile.get("research_interests"):
        lines.extend(["主页列出的研究方向包括 " + "、".join(
            md(value.split(",")[0][:155]) for value in profile["research_interests"][:5]) + "。", ""])
    for rep, group, impact in zip(representatives, counts["per_work"], metrics):
        lines.extend([
            f"### {md(rep.paper.title)}", "", md(rep.reason), "", md(rep.attribution), "",
            f"共获得 {group['observed_before_sampling']} 条去重候选，抽取 {group['candidates']} 条，尝试 "
            f"{group['attempted']} 条并取得 {group['pdf_obtained']} 条全文。定位到正文 {group['prose_located']} 条关系，"
            f"表格 {group['table_located']} 条关系，二者可重叠。",
            "",
        ])
        if rep.contribution:
            lines.extend([f"**贡献依据（摘要摘录）** {md(rep.contribution)}。 "
                          + link(rep.contribution_source, "摘要来源"), ""])
        summary = [f"总被引 {impact['total']} 次"] if impact["total"] is not None else []
        if impact["annualized"] is not None:
            summary.append(f"年均 {impact['annualized']} 次")
        if impact["fwci"] is not None:
            summary.append(f"领域加权引用影响力 {impact['fwci']:.2f}")
        if impact["normalized_percentile"] is not None:
            summary.append(f"归一化被引百分位 {impact['normalized_percentile']:.1%}")
        if summary:
            lines.extend(["**可量化影响** · " + "，".join(summary) + "。采集时间 "
                          + (impact["retrieved_at"] or "未从快照检出") + "。 "
                          + link(impact["source_url"], impact["source"] or "数据源"), ""])
        if impact["annual_counts"]:
            annual = "、".join(f"{year} 年 {total}" for year, total in impact["annual_counts"].items())
            lines.extend([f"来源年度被引次数为 {annual}。运行年份为采集时累计值。", ""])
        if group["sample_citing_years"]:
            years = "、".join(f"{year} 年 {count}" for year, count in group["sample_citing_years"].items())
            lines.extend([f"本次候选的发表年份分布为 {years}。", ""])
        lines.extend(["**学术传播与同行认可**", ""])
        per_work = [item for item in evidence.values() if item.target.key == rep.paper.key]
        for label in Kind:
            tagged = [item for item in per_work if item.status == Status.VERIFIED and label in item.labels]
            if tagged:
                ids = "、".join(f"[{item.evidence_id}](#{item.evidence_id})" for item in tagged)
                group_label = "" if label in POSITIVE else "其他用途 · "
                lines.append(f"- {group_label}{label.value} {len(tagged)} 条。{ids}")
        if any(item.status == Status.VERIFIED for item in per_work):
            lines.append("")
        for genre in ("综述", "技术报告"):
            mentions = [item for item in per_work if item.excerpts and citing_genre(item) == genre]
            if mentions:
                ids = "、".join(f"[{item.evidence_id}](#{item.evidence_id})" for item in mentions)
                lines.extend([f"已定位 {len(mentions)} 条来自{genre}的引用。{ids}", ""])
        if not group["recognition"]:
            lines.extend(["已核查材料尚无满足本轮证据标准的扩展、独立性能验证或明确肯定。", ""])
    lines.extend(impact_sections(cases, evidence, profiles))
    lines.extend(["## 过滤与未知情况", "",
                  "已核验的非正向分类（同一关系可有多项）包括 " + "、".join(
                      f"{kind.value} {counts['verified_labels'].get(kind.value, 0)} 条"
                      for kind in (Kind.BACKGROUND, Kind.NEGATIVE, Kind.BASELINE, Kind.RESOURCE, Kind.VALIDATION)) + "。", "",
                  f"有 {counts['resolved_nonpositive']} 条关系的已定位片段均归入非正向类别。"
                  "其他已分类关系仍可能包含用途未定的片段，按原文片段分别记录。", "",
                  f"已取得全文但用途或归属尚需复核 {counts['status']['NEEDS_REVIEW']} 条，"
                  f"未取得可查全文 {counts['status']['UNVERIFIABLE']} 条。"
                  f"重要身份线索待核实 {counts['important_identity_pending']} 条。 [待复核清单](review_queue.csv)", "",
                  f"共登记 {counts['identity_records']} 条论文作者记录，核验 {counts['verified_identity_records']} 条身份，"
                  f"确认 {counts['verified_public_role_records']} 条公开头衔或任职记录。"
                  f"候选中核验的重要学者 {counts['important_people_verified']} 人、团队 {counts['important_teams_verified']} 个。"
                  " [人物档案](important_people.json) · [团队档案](important_teams.json) · [作者核验表](identity_evidence.csv)", ""])
    for identity in identities:
        if identity.status == Status.VERIFIED and identity.public_roles:
            urls = "、".join(link(source, "来源") for source in identity.sources)
            lines.extend([f"- {md(identity.author)}，{md('、'.join(identity.public_roles))}。"
                          f" [{identity.evidence_id}](#{identity.evidence_id}) {urls}", ""])
    lines.extend(["## 证据、典型案例与限制", "",
                  "证据详情按目标—后续论文关系编号。报告中的未定位或待复核关系仍受可查材料和抽样范围约束。"
                  "PDF 页码从 1 起。 [完整证据表](evidence.csv)", ""])
    for item in evidence.values():
        lines.extend([f'<a id="{item.evidence_id}"></a>', "", f"### {item.evidence_id} · {md(item.citing.title)}", "",
                      f"目标论文 {md(item.target.title)}。{item.status.value} · {md('、'.join(item.labels) or item.kind)}。"
                      f" 分类来源 {md(item.classifier or '待判定')}。",
                      md(item.reason), ""])
        if item.reference:
            lines.extend([f"参考条目第 {item.reference.page} 页，匹配方式为 `{item.reference.method}`。", ""])
        if item.document:
            for finding in item.findings:
                span = next((entry for entry in item.excerpts if entry.span_id == finding.span_id), None)
                if span:
                    lines.append(f"> {md(finding.quote)}")
                    lines.extend(["", f"{md(finding.label)}，PDF 第 {span.page} 页，{md(span.table_caption or span.section)}，"
                                  f"片段 `{span.span_id}`。 {link(item.document.url, '公开 PDF')}", ""])
            if not item.findings and item.excerpts:
                span = item.excerpts[0]
                lines.extend([f"> {md(span.quote[:300])}", "",
                              f"待核查片段位于 PDF 第 {span.page} 页，{md(span.section)}。 {link(item.document.url, '公开 PDF')}", ""])
    ratios = [("候选名额填充率", counts["candidate_fill_rate"]),
              ("全文获取率（尝试关系）", counts["pdf_coverage_of_attempts"]),
              ("定位率（已取得全文）", counts["location_rate_of_pdfs"]),
              ("分类完成率（已定位）", counts["classification_rate_of_located"])]
    ratio_text = "，".join(f"{name} {value:.1%}" for name, value in ratios if value is not None)
    lines.extend([
        "## 调研覆盖与样本限制", "",
        f"- {ratio_text}。台账按目标—后续论文关系统计，候选名额填充率基于本轮样本配额。",
        f"- 匹配参考条目后未找到引用 {counts['stages']['reference_only']} 条，"
        f"定位成功但用途未定 {counts['stages']['located_unknown']} 条，"
        f"参考条目尚未确认 {counts['stages']['reference_unresolved']} 条。",
        f"- 正文未获取 {counts['status']['UNVERIFIABLE']} 条，需人工复核 {counts['status']['NEEDS_REVIEW']} 条，"
        f"抽样后尚未尝试 {counts['candidates'] - counts['attempted']} 条。 [覆盖统计](coverage.json)",
        f"- 每篇候选最多 {scope.candidates_per_work} 条，以被引数、开放入口或方向相关性和固定随机种子 {scope.seed} 抽样。"
        "全文尝试跨代表作轮转安排，优先检查已知开放版本。数据库索引、同年发表或预印本版本差异会影响覆盖。",
        "- PDF 多栏、断行、同一作者同年发表、组引及缩略题名都可能造成漏定位或错误归属。"
        "缺页或未定位记录保留未知状态。规则判定偏向识别明确句式，可能漏掉跨句、委婉评价与同段多个作用。 [人工复核清单](review_queue.csv)",
        "- 同一后续论文的多处正文证据按关系聚合，各标签可重叠。署名重合或同名未消解的条目应谨慎用于同行认可结论。",
        ("- 本轮启用了模型。无效、缺失或低置信模型输出保留待复核。短引须匹配对应 PDF 片段。"
         if latest.get("llm_enabled") else "- 本轮无可用的大模型配置，引用语义采用保守规则，含糊语义保持待人工复核。"),
        "- Unpaywall " + ("已按配置启用。" if latest.get("unpaywall_enabled") else "需要联系邮箱，本轮未启用。"),
        "- 年均被引以发表年至运行年间的自然年数为分母。跨领域或跨年代比较需结合索引范围与归一化口径。 [指标明细](impact_metrics.json)",
        "",
        "完整来源、补查和停止过程可回查。 [引用关系与证据探索](explore.html) · [请求索引](raw_sources.jsonl) · [Agent 决策](agent_decisions.jsonl) · [一致性校验](validation.json)",
        "",
    ])
    if counts["model_request_outcomes"]:
        outcomes = counts["model_request_outcomes"]
        lines.extend([f"模型 {md(latest.get('model') or '见运行日志')} 共发出 {sum(outcomes.values())} 次语义请求，"
                      f"返回可解析 JSON {outcomes.get('parsed', 0)} 次。"
                      "其余请求结果见 [完整运行日志](events.jsonl)。", ""])
    return "\n".join(lines)


def render(markdown: str) -> str:
    engine = MarkdownIt("commonmark", {"html": True})
    title = markdown.splitlines()[0].removeprefix("# ")
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>""" + escape(title) + """ · CitationScope</title>
<style>
body{font-family:system-ui,sans-serif;font-size:1rem;line-height:1.72;color:#14283a;background:#f6f8fa;margin:0}
main{max-width:57rem;margin:auto;padding:3rem clamp(1rem,5vw,3rem) 5rem;background:#fff}
h1,h2,h3,h4{line-height:1.25;text-wrap:balance;overflow-wrap:anywhere}
h1{font-size:2.5rem}
h2{font-size:1.75rem;margin-top:2.5rem;border-bottom:1px solid #cad5dd;padding-bottom:.4rem}
h3{font-size:1.25rem}
h4{font-size:1.125rem}
@media(max-width:36rem){h1{font-size:2.125rem}}
blockquote{margin:1.2rem 0;padding:.4rem 1rem;border-left:3px solid #547587;background:#f1f6f9;overflow-wrap:anywhere}
a{color:#175374}code{overflow-wrap:anywhere}li{margin:.35rem 0}
</style></head><body><main>""" + engine.render(markdown) + "</main></body></html>\n"


def export(store: Store, output: Path) -> None:
    # Pin reads to a single WAL snapshot while another process is saving evidence.
    with store.db:
        store.db.execute("BEGIN")
        _export_snapshot(store, output)


def _export_snapshot(store: Store, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    reps, cohorts, edges = load_discovery(store)
    evidence, identities = store.read_evidence()
    research = store.get("research_profiles") or {}
    profiles = linked_profiles(research)
    cases = collect_high_value(evidence, profiles)
    manifest = store.get("manifest")
    dump(output / "manifest.json", manifest)
    dump(output / "scholar.json", store.get("scholar") or {})
    dump(output / "homepage_publications.json", store.get("homepage_publications") or [])
    ranking = store.get("representative_ranking") or []
    dump(output / "representative_ranking.json", ranking)
    if any("probes" in row for row in ranking):
        dump(output / "ecosystem.json", [dict(target=row["paper"]["title"], selected=row["selected"], **asset)
                                         for row in ranking for asset in row.get("resources", [])])
        dump(output / "pilot.json", [{key: row.get(key) for key in (
            "axes", "key", "score", "investigation", "multidimensional", "signals", "probes", "selected", "held_out"
        )} for row in ranking if "probes" in row])
    ranking_recomputed = store.get("ranking_recomputed")
    if ranking_recomputed is not None:
        dump(output / "ranking_recomputed.json", ranking_recomputed)
    dump(output / "representatives.json", [item.model_dump(mode="json") for item in reps])
    table(output / "representatives.csv", ["title", "year", "doi", "cited_by_count", "count_source", "venue",
                                          "reason", "attribution", "sources"],
          [{**item.paper.model_dump(mode="json"), "reason": item.reason, "attribution": item.attribution} for item in reps])
    jsonlines(output / "candidates.jsonl", (dict(evidence_id=edge.evidence_id, **edge.model_dump(mode="json"))
                                          for edge in edges))
    dump(output / "citation_search.json", cohorts)
    evidence_rows = []
    for item in evidence.values():
        row = item.model_dump(mode="json")
        row["citation_function"] = item.kind.function
        row["verification_status"] = item.status
        row["ambiguity"] = item.status == Status.NEEDS_REVIEW
        for record, finding in zip(row["findings"], item.findings):
            record.update(finding_id=finding.finding_id, citation_function=finding.label.function, evidence_span=finding.quote,
                          reasoning=finding.reason, ambiguity=False, verification_status=item.status)
        evidence_rows.append(row)
    dump(output / "evidence.json", evidence_rows)
    jsonlines(output / "evidence.jsonl", evidence_rows)
    rows = []
    for item in evidence.values():
        primary = next((span for span in item.excerpts if span.span_id in item.support.get(item.kind, [])),
                       item.excerpts[0] if item.excerpts else None)
        finding = next((finding for finding in item.findings if finding.label == item.kind), None)
        rows.append({"evidence_id": item.evidence_id, "target": item.target.title, "target_doi": item.target.doi,
                     "citing": item.citing.title, "doi": item.citing.doi, "year": item.citing.year,
                     "authors": [author.name for author in item.citing.authors], "relations": item.relations,
                     "quote": finding.quote if finding else primary.quote if primary else "",
                     "context": primary.context if primary else "", "page": primary.page if primary else "",
                     "section": primary.section if primary else "", "anchor": primary.anchor if primary else "",
                     "location": primary.location if primary else "", "end_page": primary.end_page if primary else "",
                     "table_caption": primary.table_caption if primary else "",
                     "reference": item.reference.model_dump(mode="json") if item.reference else None,
                     "stage": item.stage, "citation_function": item.kind.function,
                     "pdf_source": item.document.source if item.document else "",
                     "pdf_url": item.document.url if item.document else "",
                     "pdf_sha256": item.document.sha256 if item.document else "",
                     "kind": item.kind, "labels": item.labels, "reason": item.reason, "status": item.status,
                     "confidence": item.confidence, "classifier": item.classifier, "author_overlap": item.author_overlap})
    evidence_fields = ["evidence_id", "target", "target_doi", "citing", "doi", "year", "authors", "relations",
                       "quote", "context", "page", "section", "anchor", "pdf_source", "pdf_url", "pdf_sha256",
                       "kind", "labels", "reason", "status", "confidence", "classifier", "author_overlap",
                       "location", "end_page", "table_caption", "reference", "stage", "citation_function"]
    table(output / "evidence.csv", evidence_fields, rows)
    authors = [item.model_dump(mode="json") for item in identities]
    table(output / "identity_evidence.csv", ["evidence_id", "author", "publication_affiliations",
                                            "independent_affiliations", "public_roles", "sources", "status", "reason"], authors)
    jsonlines(output / "identity_evidence.jsonl", authors)
    jsonlines(output / "documents.jsonl", ({"evidence_id": item.evidence_id, **item.document.model_dump(mode="json")}
                                          for item in evidence.values() if item.document))
    jsonlines(output / "spans.jsonl", ({"evidence_id": item.evidence_id, **span.model_dump(mode="json")}
                                      for item in evidence.values() for span in item.excerpts))
    queue = [{"evidence_id": item.evidence_id, "subject": item.citing.title, "area": "citation",
              "status": item.status, "reason": item.reason}
             for item in evidence.values() if item.status != Status.VERIFIED]
    queue.extend({"evidence_id": item.evidence_id, "subject": span.span_id, "area": "citation_span",
                  "status": Status.NEEDS_REVIEW, "reason": "该片段目前无归属明确的分类。"}
                 for item in evidence.values() if item.status == Status.VERIFIED
                 for span in item.excerpts if span.span_id not in {finding.span_id for finding in item.findings})
    queue.extend({"evidence_id": item.evidence_id, "subject": item.author, "area": "identity",
                  "status": item.status, "reason": item.reason} for item in identities if item.status != Status.VERIFIED)
    queue.extend({"evidence_id": row["evidence_id"], "subject": row["name"], "area": "important_identity",
                  "status": row["status"], "reason": "重要身份线索仍需公开来源或署名消歧。"}
                 for row in profiles if row["status"] != Status.VERIFIED)
    table(output / "review_queue.csv", ["evidence_id", "subject", "area", "status", "reason"], queue)
    (output / "revisions.jsonl").touch(exist_ok=True)
    events = store.events()
    dump(output / "important_people.json", [row for row in profiles if "person_id" in row])
    dump(output / "important_teams.json", [row for row in profiles if "team_id" in row])
    case_rows = [case.model_dump(mode="json") for case in cases]
    dump(output / "high_value_evidence.json", case_rows)
    table(output / "high_value_evidence.csv", list(HighValueEvidence.model_fields), case_rows)
    dump(output / "candidate_author_index.json", research.get("authors", []))
    dump(output / "candidate_priorities.json", store.get("initial_candidate_priorities") or research.get("priorities", {}))
    dump(output / "representative_contributions.json", store.get("contribution_sources") or {})
    jsonlines(output / "attribution_checks.jsonl", (event for event in events if event["event"] == "attribution_check"))
    jsonlines(output / "model_validation.jsonl", (event for event in events if event["event"] == "model_validation"))
    if manifest.get("reuse_from") == "kaiyu-release":
        from .model_audit import audit_history
        old_model = Store(store.directory, "kaiyu-llm")
        try:
            audit = audit_history(old_model)
            if audit["requests"]:
                dump(output / "historical_model_audit.json", audit)
        finally:
            old_model.close()
    if store.get("research_config"):
        dump(output / "research_config.json", store.get("research_config"))
        dump(output / "author_inquiries.json", store.get("author_inquiries") or {})
        jsonlines(output / "inquiries.jsonl", (e for e in events if e["event"] in {"inquiry","identity_inquiry"}))
    jsonlines(output / "events.jsonl", events)
    jsonlines(output / "agent_decisions.jsonl", (row for row in events if row["event"] == "decision"))
    sources = [row for row in events if row["event"] == "http"]
    if manifest.get("reuse_from"):
        source = Store(store.directory, manifest["reuse_from"])
        try:
            sources.extend({**row, "source_run": source.run} for row in source.events("http"))
        finally:
            source.close()
    sources.extend({**row, "source": "已归档 PDF", "result": "reused"}
                   for row in events if row["event"] == "document_reused")
    jsonlines(output / "raw_sources.jsonl", sources)
    archived = set()
    with gzip.open(output / "raw_metadata.jsonl.gz", "wt", encoding="utf-8") as archive:
        for row in sources:
            file = row.get("file")
            if not file or file in archived or not (store.directory / file).is_file():
                continue
            payload = (store.directory / file).read_bytes()
            if b"%PDF-" in payload[:1024]:
                continue
            archived.add(file)
            metadata = {"source": row["source"], "url": row.get("final_url", row["url"]), "sha256": Path(file).name,
                        "retrieved_at": row.get("fetched_at", row["at"])}
            archive.write(json.dumps({**metadata, "text": payload.decode("utf-8", errors="replace")},
                                     ensure_ascii=False) + "\n")
    counts = statistics(store, cases)
    dump(output / "coverage.json", counts)
    dump(output / "evidence_gaps.json", [
        dict(evidence_id=e.evidence_id, stage=e.stage, reason=e.reason, overlap=e.author_overlap,
             missing={"fulltext_unavailable":"公开全文", "reference_unresolved":"参考条目匹配",
                      "reference_only":"正文锚点", "located_unknown":"用途归属"}.get(e.stage,""),
             unclassified=[s.span_id for s in e.excerpts if not any(f.span_id==s.span_id for f in e.findings)])
        for e in evidence.values()])
    records = [e for e in events if e["event"] == "research_result"]
    if records:
        jsonlines(output / "research_traces.jsonl", records)
        if any("candidate_report" in row for row in records):
            jsonlines(output / "investigation_candidates.jsonl", (
                {"evidence_id": key, "report": row["candidate_report"]}
                for key, row in {r["evidence_id"]: r for r in records}.items()
                if "candidate_report" in row))
        current = {e["evidence_id"]: store.get("research:" + e["evidence_id"]) or e
                   for e in records if e["evidence_id"] in evidence}
        jsonlines(output / "impact_claims.jsonl", (
            {**claim, **{k: row[k] for k in ("evidence_id","independence","pdf","source")}}
            for row in current.values() for claim in row["claims"]
            if claim.get("verification_status") == "VERIFIED" or
               any(f.finding_id == claim.get("finding_id") for f in evidence[row["evidence_id"]].findings)))
    jsonlines(output / "gap_plans.jsonl", (e for e in events if e["event"] in {"gap_plan","gap_tool"}))
    research_config = store.get("research_config") or {}
    if research_config.get("harness"):
        from .research_experiments import metrics as research_metrics
        experiment = research_metrics(store, cohorts, evidence, cases)
        dump(output / "research_evaluation.json", experiment)
        jsonlines(output / "claim_revisions.jsonl", store.events("claim_revision"))
        jsonlines(output / "retrieval_observations.jsonl", store.events("retrieval_query"))
    metrics = impact_metrics(store)
    dump(output / "impact_metrics.json", metrics)
    comparison = baseline_comparison(store, evidence)
    if comparison is not None:
        dump(output / "baseline_comparison.json", comparison)
    markdown = report_text(store, counts, evidence, identities, metrics, cases, profiles)
    if research_config.get("harness"):
        outcomes = experiment["outcomes"]
        markdown += (f"\n## 研究架构实验\n\n{research_config['harness']} · {research_config['layer']} 层。"
                     f"按 Work 归并后有 {outcomes['unique_citing_works']} 篇，"
                     f"严格正向论文 {outcomes['positive_works']} 篇，"
                     f"其中独立性已确认 {outcomes['independent_positive_works']} 篇。"
                     " [研究评测与实体索引](research_evaluation.json)\n")
    if records:
        resources = sum(any(c["kind"]=="DATASET_REUSE" for c in r["claims"]) for r in current.values())
        trained = sum(any(c.get("role")=="retraining" for c in r["claims"]) for r in current.values())
        markdown += (f"\n## 自主调查补充记录\n\n在 {len(current)} 条调查关系中，"
                     f"{resources} 条含资源复用，{trained} 条含基线重训。两者可重叠，"
                     "不自动计入严格正向论文数。详见 [逐项主张](impact_claims.jsonl) 与 [调查轨迹](research_traces.jsonl)。"
                     "自主模式的置信字段为流程等级（初核 0.8，独立复核 0.9），未经概率校准。\n")
    if comparison and comparison["identical_pdf_pairs"]:
        matched = comparison["matched_pdf_metrics"]
        markdown += (f"\n在 {comparison['identical_pdf_pairs']} 条 PDF 哈希相同的关系中，"
                     f"引用定位由 {matched['located']['before']} 条变为 {matched['located']['after']} 条，"
                     f"核实分类由 {matched['verified']['before']} 条变为 {matched['verified']['after']} 条。"
                     " [逐关系对照](baseline_comparison.json)\n")
    if (output / "manual_audit.md").is_file():
        markdown += "\n另附 [页面抽查记录](manual_audit.md) 与 [建议修订记录](revisions.jsonl)。\n"
    checks = validation(store, evidence, markdown, counts, cases=cases)
    dump(output / "validation.json", checks)
    if not checks["valid"]:
        raise RuntimeError(f"Evidence validation failed. See {output / 'validation.json'}.")
    (output / "report.md").write_text(markdown, encoding="utf-8")
    (output / "report.html").write_text(render(markdown), encoding="utf-8")
    (output / "explore.html").write_text(render_explorer(reps, edges, evidence, store.run, cases), encoding="utf-8")


def preflight(store: Store, scholarly: Scholarly, scope: Scope, output: Path) -> None:
    profile, _ = scholarly.homepage(scope)
    openalex = scholarly.oa("/authors", search=scope.scholar, per_page=1)
    semantic = scholarly.s2("/author/search", query=scope.scholar, limit=1)
    crossref = scholarly.cr(**{"query.author": scope.scholar, "rows": 1})
    if scholarly.settings.scholarly_email:
        scholarly.unpaywall("10.18653/v1/2020.emnlp-main.588")
    output.mkdir(parents=True, exist_ok=True)
    dump(output / "preflight.json", {"homepage": profile["homepage_available"], "openalex": bool(openalex),
                                    "semantic_scholar": bool(semantic), "crossref": bool(crossref),
                                    "unpaywall_configured": bool(scholarly.settings.scholarly_email),
                                    "source_events": store.events("http")})
