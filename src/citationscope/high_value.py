from __future__ import annotations

import hashlib
from collections import defaultdict

from .models import Evidence, EvidenceType, HighValueEvidence, Kind, Status, same_paper
from .research_profiles import person_key

POSITIVE = {Kind.PRAISE, Kind.ADOPTION, Kind.EXTENSION}


def linked_profiles(profiles: dict) -> list[dict]:
    rows = []
    for key, field in (("people", "person_id"), ("teams", "team_id")):
        for profile in profiles.get(key, []):
            seed = f"{profile['evidence_id']}\n{profile[field]}"
            identifier = "I-" + hashlib.sha256(seed.encode()).hexdigest()[:12]
            rows.append({**profile, "identity_evidence_id": identifier})
    return rows


def qualifies_profile(profile: dict, evidence: Evidence) -> bool:
    if profile.get("status") != Status.VERIFIED or profile.get("evidence_id") != evidence.evidence_id:
        return False
    if profile.get("team_id"):
        return bool(profile.get("source") and profile.get("raw") and profile.get("snapshot")
                    and evidence.citing.title in profile.get("outputs", []))
    position = profile.get("author_position")
    return bool(position and 1 <= position <= len(evidence.citing.authors)
                and person_key(evidence.citing.authors[position - 1]) == profile.get("person_id")
                and profile.get("affiliations") and profile.get("identifiers")
                and any(claim.get("source") and claim.get("raw") and claim.get("snapshot")
                        for claim in profile.get("distinctions", [])))


def collect_high_value(evidence: dict[str, Evidence], profiles: list[dict]) -> list[HighValueEvidence]:
    by_relation = defaultdict(list)
    for profile in profiles:
        by_relation[profile["evidence_id"]].append(profile)
    cases = []
    for item in evidence.values():
        if item.status != Status.VERIFIED or not item.document or not item.reference:
            continue
        identities = {row["identity_evidence_id"]: row for row in by_relation[item.evidence_id]
                      if qualifies_profile(row, item)}
        spans = {span.span_id: span for span in item.excerpts}
        supported = defaultdict(list)
        for finding in item.findings:
            span = spans.get(finding.span_id)
            if (finding.label not in POSITIVE or not span or span.location != "body" or span.marker_grouped
                    or finding.confidence < .75 or not finding.target_contribution.strip() or not finding.citing_action.strip()
                    or not span.anchor or finding.quote not in span.quote
                    or not any(anchor in finding.quote for anchor in span.anchor.split("; "))):
                continue
            supported[(finding.span_id, finding.quote)].append(finding)
        for (span_id, quote), findings in supported.items():
            span = spans[span_id]
            finding_ids = sorted({finding.finding_id for finding in findings})
            basis_id = f"{item.evidence_id}-{finding_ids[0]}"
            case = HighValueEvidence(
                author_overlap=item.author_overlap, case_id=f"B-{basis_id}", evidence_id=item.evidence_id,
                target_paper_id=item.target.key, citing_paper_id=item.citing.key,
                evidence_type=EvidenceType.SUBSTANTIVE,
                impact_types=sorted({finding.label.function for finding in findings}),
                supporting_finding_ids=finding_ids, span_id=span_id,
                evidence_span=quote, context=span.context, page=span.page, section=span.section,
                pdf_sha256=item.document.sha256, source_url=item.document.url, citation_marker=span.anchor,
                attribution_scope="PAPER_AUTHORSHIP",
                target_contribution=" / ".join(dict.fromkeys(finding.target_contribution for finding in findings)),
                citing_action=" / ".join(dict.fromkeys(finding.citing_action for finding in findings)),
                attribution_reason=" ".join(dict.fromkeys(finding.reason for finding in findings)),
                confidence=min(finding.confidence for finding in findings), verification_status=Status.VERIFIED,
                limitations=list(dict.fromkeys(finding.limitations for finding in findings if finding.limitations)) + ([item.author_overlap] if item.author_overlap and item.author_overlap!="未发现作者重合线索" else []),
            )
            cases.append(case)
            if identities and item.author_overlap in {"", "未发现作者重合线索"}:
                cases.append(case.model_copy(update={
                    "case_id": f"A-{basis_id}",
                    "evidence_type": EvidenceType.DISTINGUISHED,
                    "important_person_ids": sorted({row["person_id"] for row in identities.values() if "person_id" in row}),
                    "important_team_ids": sorted({row["team_id"] for row in identities.values() if "team_id" in row}),
                    "identity_evidence_ids": sorted(identities),
                    "limitations": [*case.limitations, "评价与行动归于论文作者集体，署名只用于确认参与。"],
                }))
    return cases


def case_counts(cases: list[HighValueEvidence], evidence: dict[str, Evidence], *, unified=False) -> dict:
    if unified:
        from .entities import reconcile
        aliases, _ = reconcile({case.evidence_id: evidence[case.evidence_id] for case in cases})
        groups = defaultdict(set)
        for case in cases:
            groups[aliases[case.evidence_id]].add(case.evidence_type)
        return _count_groups(groups.values(), cases)
    groups = []
    for case in cases:
        paper = evidence[case.evidence_id].citing
        aliases, kinds, separate = [paper], {case.evidence_type}, []
        for candidates, types in groups:
            if any(same_paper(paper, candidate) for candidate in candidates):
                aliases.extend(candidates)
                kinds.update(types)
            else:
                separate.append((candidates, types))
        groups = [*separate, (aliases, kinds)]
    return _count_groups([types for _, types in groups], cases)


def _count_groups(groups, cases):
    return {"a_papers": sum(EvidenceType.DISTINGUISHED in types for types in groups),
            "b_papers": sum(EvidenceType.SUBSTANTIVE in types for types in groups),
            "overlap_papers": sum(len(types) > 1 for types in groups), "distinct_papers": len(groups),
            "a_relations": len({case.evidence_id for case in cases if case.evidence_type == EvidenceType.DISTINGUISHED}),
            "b_relations": len({case.evidence_id for case in cases if case.evidence_type == EvidenceType.SUBSTANTIVE})}
