from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

from markdown_it import MarkdownIt

from .analysis import SUBSTANTIVE
from .discovery import load_discovery
from .fulltext import clean
from .models import Evidence, Kind, Scope, Status
from .scholarly import Scholarly
from .store import Store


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


def statistics(store: Store) -> dict:
    representatives, cohorts, edges = load_discovery(store)
    evidence, identities = store.read_evidence()
    plan = set(store.get("analysis_plan") or [])

    def summarize(group) -> dict:
        attempted = [evidence[edge.evidence_id] for edge in group if edge.evidence_id in evidence]
        states = Counter(item.status.value for item in attempted)
        labels = Counter(label.value for item in attempted if item.status == Status.VERIFIED for label in item.labels)
        return {
            "candidates": len(group),
            "scheduled": sum(edge.evidence_id in plan for edge in group),
            "attempted": len(attempted),
            "pdf_obtained": sum(bool(item.document) for item in attempted),
            "body_located": sum(bool(item.excerpts) for item in attempted),
            "status": {status.value: states.get(status.value, 0) for status in Status},
            "verified_labels": dict(labels),
            "substantive": sum(bool(set(item.labels) & SUBSTANTIVE) and item.status == Status.VERIFIED
                               for item in attempted),
        }

    total = summarize(edges)
    return {
        **total,
        "pdf_coverage_of_candidates": total["pdf_obtained"] / len(edges) if edges else None,
        "pdf_coverage_of_attempts": total["pdf_obtained"] / total["attempted"] if total["attempted"] else None,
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


def validation(store: Store, evidence: dict[str, Evidence], report: str) -> dict:
    _, _, edges = load_discovery(store)
    errors, warnings = [], []
    keys = {edge.evidence_id for edge in edges}
    for item in evidence.values():
        if item.evidence_id not in keys:
            errors.append(f"{item.evidence_id} 未对应候选引文关系")
        if item.status == Status.VERIFIED and not (item.document and item.labels and item.findings):
            errors.append(f"{item.evidence_id} 已核验条目缺少全文或分类证据")
        if item.status != Status.VERIFIED and (item.labels or item.kind != Kind.UNKNOWN):
            errors.append(f"{item.evidence_id} 未核验条目存在确定分类")
        by_span = {span.span_id: span for span in item.excerpts}
        for finding in item.findings:
            anchor = by_span.get(finding.span_id)
            if (not anchor or finding.quote not in anchor.quote or
                    finding.span_id not in item.support.get(finding.label, [])):
                errors.append(f"{item.evidence_id}/{finding.span_id} 分类短引无法回查")
        if item.document:
            path = store.directory / item.document.file
            if not path.is_file():
                warnings.append(f"{item.evidence_id} 本地 PDF 缓存缺失")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != item.document.sha256:
                errors.append(f"{item.evidence_id} PDF 哈希不匹配")
            structured = store.get(f"document_text:{item.document.sha256}") or {}
            blocks = {block["number"]: block for block in structured.get("blocks", [])}
            for span in item.excerpts:
                source = blocks.get(span.block)
                if not source or source["page"] != span.page or span.quote not in clean(source["text"]):
                    errors.append(f"{item.evidence_id}/{span.span_id} 页码或原文无法在解析文本回查")
    linked = set(re.findall(r"\]\(#(E-[0-9a-f]{12})\)", report))
    if linked - set(evidence):
        errors.append("报告引用了未知证据编号")
    return {"valid": not errors, "checked_evidence": len(evidence), "linked_evidence": len(linked),
            "errors": errors, "warnings": warnings}


def md(value) -> str:
    text = escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"([\\`*_\[\]#])", r"\\\1", text)


def link(url: str, caption: str) -> str:
    return f"[{md(caption)}]({quote(url, safe=':/?&=%#;,+@!-._~')})" if url.startswith(("http://", "https://")) else md(caption)


def report_text(store: Store, counts: dict, evidence: dict[str, Evidence], identities) -> str:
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
        f"{counts['body_located']} 条正文引用并核实 {counts['status']['VERIFIED']} 条分类。"
        f"其中 {counts['substantive']} 条获得方法采用、方法扩展、明确正面评价或数据集复用的原文支持。",
        "",
        "## 代表作筛选",
        "",
        "候选依据数据库被引数及年均被引、主页收录、论文类型和开放全文入口排序，并考虑方向覆盖。"
        "被引数按数据源保留，排序用于分配调研范围。完整取舍见 [代表作候选排序](representative_ranking.json)。",
        "",
    ]
    if profile.get("research_interests"):
        lines.extend(["主页列出的研究方向包括 " + "、".join(
            md(value.split(",")[0][:155]) for value in profile["research_interests"][:5]) + "。", ""])
    for rep, group in zip(representatives, counts["per_work"]):
        lines.extend([
            f"### {md(rep.paper.title)}", "", md(rep.reason), "", md(rep.attribution), "",
            f"共获得 {group['observed_before_sampling']} 条去重候选，抽取 {group['candidates']} 条，尝试 "
            f"{group['attempted']} 条并取得 {group['pdf_obtained']} 条全文。定位 {group['body_located']} 条正文引用。",
            "",
        ])
        per_work = [item for item in evidence.values() if item.target.key == rep.paper.key]
        for label in Kind:
            tagged = [item for item in per_work if item.status == Status.VERIFIED and label in item.labels]
            if tagged:
                ids = "、".join(f"[{item.evidence_id}](#{item.evidence_id})" for item in tagged)
                lines.append(f"- {label.value} {len(tagged)} 条。{ids}")
        if any(item.status == Status.VERIFIED for item in per_work):
            lines.append("")
        if not group["substantive"]:
            lines.extend(["已取得的材料尚无满足本轮证据标准的实质性正向引用。", ""])
        cases = [item for item in per_work if item.status == Status.VERIFIED and set(item.labels) & SUBSTANTIVE]
        for item in cases:
            finding = next(finding for finding in item.findings if finding.label in SUBSTANTIVE)
            anchor = next(span for span in item.excerpts if span.span_id == finding.span_id)
            lines.extend([f"- {md(item.citing.title)}。{md(finding.reason)} "
                          f"PDF 第 {anchor.page} 页，{md(anchor.section)}。"
                          f" [{item.evidence_id}](#{item.evidence_id})", ""])
    lines.extend(["## 引用作者身份核验", "",
                  f"共登记 {counts['identity_records']} 条论文作者记录，核验 {counts['verified_identity_records']} 条身份，"
                  f"确认 {counts['verified_public_role_records']} 条公开头衔或任职记录。"
                  "论文署名、机构或头衔只支持作者参与及身份层面的事实。评价归于有出处的论文文字。"
                  " 同名、任职时间和头衔需回查 [作者核验表](identity_evidence.csv)。", ""])
    for identity in identities:
        if identity.status == Status.VERIFIED and identity.public_roles:
            urls = "、".join(link(source, "来源") for source in identity.sources)
            lines.extend([f"- {md(identity.author)}，{md('、'.join(identity.public_roles))}。"
                          f" [{identity.evidence_id}](#{identity.evidence_id}) {urls}", ""])
    lines.extend(["## 证据、典型案例与限制", "",
                  "下列记录按目标—后续论文关系编号。PDF 页码从 1 起，归档记录保留版本 URL、SHA-256 和正文锚点。", ""])
    for item in evidence.values():
        lines.extend([f'<a id="{item.evidence_id}"></a>', "", f"### {item.evidence_id} · {md(item.citing.title)}", "",
                      f"目标论文 {md(item.target.title)}。{item.status.value} · {md('、'.join(item.labels) or item.kind)}。",
                      md(item.reason), ""])
        if item.document:
            for finding in item.findings:
                span = next((entry for entry in item.excerpts if entry.span_id == finding.span_id), None)
                if span:
                    lines.append(f"> {md(finding.quote)}")
                    lines.extend(["", f"{md(finding.label)}，PDF 第 {span.page} 页，{md(span.section)}，"
                                  f"片段 `{span.span_id}`。 {link(item.document.url, '公开 PDF')}", ""])
            if not item.findings and item.excerpts:
                span = item.excerpts[0]
                lines.extend([f"> {md(span.quote[:300])}", "",
                              f"待核查片段位于 PDF 第 {span.page} 页，{md(span.section)}。 {link(item.document.url, '公开 PDF')}", ""])
    lines.extend([
        "### 覆盖与误判来源", "",
        f"- 正文未获取 {counts['status']['UNVERIFIABLE']} 条，需人工复核 {counts['status']['NEEDS_REVIEW']} 条，"
        f"抽样后尚未尝试 {counts['candidates'] - counts['attempted']} 条。 [覆盖统计](coverage.json)",
        f"- 每篇候选最多 {scope.candidates_per_work} 条，以被引数、开放入口或方向相关性和固定随机种子 {scope.seed} 抽样。"
        "全文尝试跨代表作轮转安排，优先检查已知开放版本。数据库索引、同年发表或预印本版本差异会影响覆盖。",
        "- PDF 多栏、断行、同一作者同年发表、组引及缩略题名都可能造成漏定位或错误归属。"
        "缺页或未定位记录保留未知状态。规则判定偏向识别明确句式，可能漏掉跨句、委婉评价与同段多个作用。 [人工复核清单](review_queue.csv)",
        "- 同一后续论文的多处正文证据按关系聚合，各标签可重叠。署名重合或同名未消解的条目应谨慎用于同行认可结论。",
        ("- 本轮启用了模型，个别调用失败时使用可回查规则。提供的短引须匹配对应 PDF 片段。"
         if latest.get("llm_enabled") else "- 本轮无可用的大模型配置，引用语义采用保守规则，含糊语义保持待人工复核。"),
        "- Unpaywall " + ("已按配置启用。" if latest.get("unpaywall_enabled") else "需要联系邮箱，本轮未启用。"),
        "",
        "完整来源、补查和停止过程可回查。 [请求索引](raw_sources.jsonl) · [Agent 决策](agent_decisions.jsonl) · [一致性校验](validation.json)",
        "",
    ])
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
    output.mkdir(parents=True, exist_ok=True)
    reps, cohorts, edges = load_discovery(store)
    evidence, identities = store.read_evidence()
    manifest = store.get("manifest")
    dump(output / "manifest.json", manifest)
    dump(output / "scholar.json", store.get("scholar") or {})
    dump(output / "homepage_publications.json", store.get("homepage_publications") or [])
    ranking = store.get("representative_ranking") or []
    dump(output / "representative_ranking.json", ranking)
    dump(output / "representatives.json", [item.model_dump(mode="json") for item in reps])
    table(output / "representatives.csv", ["title", "year", "doi", "cited_by_count", "count_source", "venue",
                                          "reason", "attribution", "sources"],
          [{**item.paper.model_dump(mode="json"), "reason": item.reason, "attribution": item.attribution} for item in reps])
    jsonlines(output / "candidates.jsonl", (dict(evidence_id=edge.evidence_id, **edge.model_dump(mode="json"))
                                          for edge in edges))
    dump(output / "citation_search.json", cohorts)
    evidence_rows = [item.model_dump(mode="json") for item in evidence.values()]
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
                     "pdf_source": item.document.source if item.document else "",
                     "pdf_url": item.document.url if item.document else "",
                     "pdf_sha256": item.document.sha256 if item.document else "",
                     "kind": item.kind, "labels": item.labels, "reason": item.reason, "status": item.status,
                     "confidence": item.confidence, "classifier": item.classifier, "author_overlap": item.author_overlap})
    evidence_fields = ["evidence_id", "target", "target_doi", "citing", "doi", "year", "authors", "relations",
                       "quote", "context", "page", "section", "anchor", "pdf_source", "pdf_url", "pdf_sha256",
                       "kind", "labels", "reason", "status", "confidence", "classifier", "author_overlap"]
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
    queue.extend({"evidence_id": item.evidence_id, "subject": item.author, "area": "identity",
                  "status": item.status, "reason": item.reason} for item in identities if item.status != Status.VERIFIED)
    table(output / "review_queue.csv", ["evidence_id", "subject", "area", "status", "reason"], queue)
    (output / "revisions.jsonl").touch(exist_ok=True)
    events = store.events()
    jsonlines(output / "events.jsonl", events)
    jsonlines(output / "agent_decisions.jsonl", (row for row in events if row["event"] == "decision"))
    sources = [row for row in events if row["event"] == "http"]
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
    counts = statistics(store)
    dump(output / "coverage.json", counts)
    markdown = report_text(store, counts, evidence, identities)
    if (output / "manual_audit.md").is_file():
        markdown += "\n另附 [页面抽查记录](manual_audit.md) 与 [建议修订记录](revisions.jsonl)。\n"
    checks = validation(store, evidence, markdown)
    dump(output / "validation.json", checks)
    (output / "report.md").write_text(markdown, encoding="utf-8")
    (output / "report.html").write_text(render(markdown), encoding="utf-8")
    if not checks["valid"]:
        raise RuntimeError(f"Evidence validation failed. See {output / 'validation.json'}.")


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
