from __future__ import annotations

import hashlib
import re
from collections import Counter

from .analysis import POSITIVE, SUBSTANTIVE
from .discovery import load_discovery
from .fulltext import Block, clean, matches_version, pdf_blocks
from .locator import locate_detail
from .models import Evidence, Kind, Status, normalized
from .store import Store


def paper_conflict(expected, recorded) -> bool:
    if any(getattr(expected, key) and getattr(recorded, key) and getattr(expected, key) != getattr(recorded, key)
           for key in ("doi", "arxiv_id", "openalex_id", "semantic_id")):
        return True
    return (normalized(expected.title) != normalized(recorded.title)
            or [normalized(author.name) for author in expected.authors] != [normalized(author.name) for author in recorded.authors])


def validation(store: Store, evidence: dict[str, Evidence], report: str, counts: dict | None = None, *, cases=None) -> dict:
    _, _, edges = load_discovery(store)
    candidates = {edge.evidence_id: edge for edge in edges}
    legacy = store.get("research_profiles") is None
    errors: list[str] = []
    warnings: list[str] = []
    for item in evidence.values():
        prefix = item.evidence_id
        edge = candidates.get(prefix)
        if (not edge or not item.relations or set(edge.relations) != set(item.relations)
                or paper_conflict(edge.target, item.target) or paper_conflict(edge.paper, item.citing)):
            errors.append(f"{prefix} 目标或引用论文与冻结清单身份不一致")
        if item.status == Status.VERIFIED and not (item.document and item.labels and item.findings):
            errors.append(f"{prefix} 已核验条目缺少全文或分类")
        if item.relations == ["research_search_unverified"] and (store.get("research_config") or {}).get("harness") not in {
            None, "legacy", "V0"
        } and not (item.document and item.reference and (item.excerpts or
                   item.reference.method.split(":")[-1] in {"doi", "arxiv_id", "title_author"})):
            errors.append(f"{prefix} 主动检索线索缺少引用核验")
        if item.status != Status.VERIFIED and (item.labels or item.findings or item.kind != Kind.UNKNOWN):
            errors.append(f"{prefix} 待核查条目包含确定分类")
        if item.stage:
            expected_stage = ("classified" if item.findings else "located_unknown" if item.excerpts else
                              "reference_only" if item.reference else "reference_unresolved" if item.document
                              else "fulltext_unavailable")
            if expected_stage != item.stage or bool(item.document) == (item.status == Status.UNVERIFIABLE):
                errors.append(f"{prefix} 证据阶段与核查状态不一致")
        supported = {label: sorted({row.span_id for row in item.findings if row.label == label}) for label in item.labels}
        if (set(item.labels) != {row.label for row in item.findings}
                or supported != {label: sorted(ids) for label, ids in item.support.items()}
                or item.labels and item.kind not in item.labels):
            errors.append(f"{prefix} 标签与支撑索引不一致")
        spans = {span.span_id: span for span in item.excerpts}
        if len(spans) != len(item.excerpts):
            errors.append(f"{prefix} 证据片段编号重复")
        for finding in item.findings:
            span = spans.get(finding.span_id)
            if (not span or finding.quote not in span.quote or finding.label == Kind.UNKNOWN
                    or finding.confidence < .75 or span.location == "table" and finding.label != Kind.BASELINE
                    or span.marker_grouped and finding.label in (SUBSTANTIVE | {Kind.NEGATIVE})
                    or finding.source == "llm" and finding.label in POSITIVE
                    and not (finding.target_contribution and finding.citing_action)
                    or item.stage and not any(anchor in finding.quote for anchor in span.anchor.split("; "))):
                errors.append(f"{prefix}/{finding.span_id} 分类缺少可归属原文")
        if not item.document:
            if item.excerpts or item.reference:
                errors.append(f"{prefix} 缺失文档却存在原文片段")
            continue
        path = (store.directory / item.document.file).resolve()
        if not path.is_relative_to(store.directory.resolve()) or not path.is_file():
            (errors if item.stage else warnings).append(f"{prefix} 本地 PDF 缓存缺失或路径无效")
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != item.document.sha256:
            errors.append(f"{prefix} PDF 哈希不匹配")
            continue
        if not item.stage:
            # Historical snapshots used a different block numbering scheme.
            continue
        saved = store.get("research:" + prefix) or {}
        try:
            archived_blocks = store.get(f"document_text_v2:{item.document.sha256}") if legacy else None
            if archived_blocks:
                blocks = [Block(**row) for row in archived_blocks["blocks"]]
                pages = archived_blocks["pages"]
            else:
                blocks, pages = pdf_blocks(data, order="geometric" if saved.get("reading_order") == "reorder" else "columns")
        except (RuntimeError, ValueError):
            errors.append(f"{prefix} 原始 PDF 无法重读")
            continue
        if not matches_version(blocks, item.citing):
            errors.append(f"{prefix} PDF 标题或标识符不支持文献身份")
        strict = locate_detail(blocks, item.target, expanded=False)
        broader = locate_detail(blocks, item.target, expanded=True, relaxed=True)
        recovery_method = item.reference.method.split(":")[0] if item.reference else ""
        if recovery_method == "version":
            from .v68 import alternate_location
            broader = alternate_location(store, blocks, item.target, broader)
        if recovery_method in {"reparse", "compare"}:
            from .binding import recover
            broader = recover(blocks, item.target, recovery_method)
        if item.reference and item.reference not in [strict.reference, broader.reference]:
            errors.append(f"{prefix} 归档 PDF 无法复现匹配的参考条目")
        reproducible = {span.span_id: span for span in strict.excerpts + broader.excerpts}
        for span in spans.values():
            retrieved = reproducible.get(span.span_id)
            if (not retrieved or not (1 <= span.page <= (span.end_page or span.page) <= pages)
                    or any(getattr(span, field) != getattr(retrieved, field)
                           for field in ("quote", "page", "end_page", "section", "anchor", "location",
                                         "reference_id", "table_caption", "blocks"))
                    or span.reference_id != (item.reference.reference_id if item.reference else "")
                    or not any(clean(anchor) in clean(span.quote) for anchor in span.anchor.split("; "))):
                errors.append(f"{prefix}/{span.span_id} 原文、页码、章节或锚点无法从 PDF 复现")
        if any(row.get("verification_status") == "VERIFIED" for row in saved.get("claims", [])):
            from .research_state import DocumentIndex
            selected = broader if broader.reference == item.reference else strict
            index = DocumentIndex(item.document, blocks, selected)
            for identity in index.bound:
                index.read("read_context", identity, set())
            for claim in saved["claims"]:
                if claim.get("verification_status") != "VERIFIED":
                    continue
                fragments = {row["evidence_id"]: row for row in claim["evidence_fragments"]}
                ids = set(claim["supporting_evidence_ids"] + claim.get("counter_evidence_ids", []))
                if (claim["target_work_id"] != item.target.key or claim["citing_work_id"] != item.citing.key
                        or ids != set(fragments) or claim["anchor_id"] not in index.bound
                        or any(index.fragments.get(k) != fragments[k] for k in ids)):
                    errors.append(f"{prefix}/{claim['claim_id']} 结构化主张的来源位置无法复现")
    linked = set(re.findall(r"\]\(#(E-[0-9a-f]{12})\)", report))
    if linked - set(evidence):
        errors.append("报告引用了未知证据编号")
    if counts is not None:
        expected_labels = Counter(label.value for value in evidence.values() if value.status == Status.VERIFIED
                                  for label in value.labels)
        expected = {"candidates": len(edges), "attempted": len(evidence),
                    "pdf_obtained": sum(bool(item.document) for item in evidence.values()),
                    "body_located": sum(bool(item.excerpts) for item in evidence.values()),
                    "status": {status.value: sum(item.status == status for item in evidence.values()) for status in Status},
                    "verified_labels": dict(expected_labels)}
        if any(counts.get(key) != value for key, value in expected.items()):
            errors.append("报告覆盖统计与原始证据不一致")
        for kind in Kind:
            cited = set(re.findall(rf"{kind.value} \d+ 条。([^\n]+)", report))
            ids = {identifier for line in cited for identifier in re.findall(r"#(E-[0-9a-f]{12})\)", line)}
            expected_ids = {value.evidence_id for value in evidence.values() if value.status == Status.VERIFIED and kind in value.labels}
            if ids != expected_ids:
                errors.append(f"报告的{kind.value}结论与核验编号不一致")
    if cases is not None:
        from .high_value import case_counts, collect_high_value, linked_profiles

        profiles = linked_profiles(store.get("research_profiles") or {})
        expected_cases = collect_high_value(evidence, profiles)
        if cases != expected_cases or len({case.case_id for case in cases}) != len(cases):
            errors.append("高价值证据与关系、正文判定或身份索引不一致")
        config = store.get("research_config") or {}
        unified = config.get("harness") in {"V5", "V6.7", "V6.8"} and "entities" not in config.get("disabled", [])
        if counts is not None and counts.get("high_value") != case_counts(expected_cases, evidence, unified=unified):
            errors.append("高价值证据的独立论文计数不一致")
        for case in expected_cases:
            if f'id="{case.case_id}"' not in report or case.evidence_id not in linked:
                errors.append(f"{case.case_id} 报告证据定位链接缺失")
        referenced = {key for case in expected_cases for key in case.identity_evidence_ids}
        checked = set()
        for row in profiles:
            if row["identity_evidence_id"] not in referenced:
                continue
            claims = row.get("distinctions") or [row]
            snapshots = [claim.get("snapshot", "") for claim in claims]
            if row.get("publication_snapshot"):
                snapshots.append(row["publication_snapshot"])
            for snapshot in snapshots:
                if snapshot in checked:
                    continue
                checked.add(snapshot)
                path = (store.directory / snapshot).resolve()
                if (not path.is_relative_to(store.directory.resolve()) or not path.is_file()
                        or hashlib.sha256(path.read_bytes()).hexdigest() != path.name):
                    errors.append(f"{row['identity_evidence_id']} 公开身份来源存档缺失或校验失败")
    return {"valid": not errors, "checked_evidence": len(evidence), "linked_evidence": len(linked),
            **({"checked_high_value_cases": len(cases)} if cases is not None else {}),
            "errors": errors, "warnings": warnings}
