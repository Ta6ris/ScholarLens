"""Conservative work reconciliation and publication-author independence."""
from collections import Counter
import hashlib
import re

from .models import canonical_doi, normalized
from .scholarly import affiliations_match

IDENTIFIERS = ("orcid", "openalex_id", "semantic_id")


def stable_id(field, value):
    value = value.rstrip("/").rsplit("/", 1)[-1].casefold()
    if field == "arxiv_id":
        return re.sub(r"v\d+$", "", value)
    return value


def identifiers(person):
    return {field: stable_id(field, getattr(person, field)) for field in IDENTIFIERS if getattr(person, field)}


def names(paper):
    return [normalized(a.name) for a in paper.authors]


def work_binding(left, right, left_hash="", right_hash=""):
    for field in ("doi", "arxiv_id", "openalex_id", "semantic_id"):
        a, b = getattr(left, field), getattr(right, field)
        if field == "doi":
            a, b = canonical_doi(a), canonical_doi(b)
        else:
            a, b = stable_id(field, a), stable_id(field, b)
        if a and a == b:
            return field
    # A shared volume or thesis hash can include more than one work.
    if not left_hash or left_hash != right_hash or normalized(left.title) != normalized(right.title):
        return ""
    names_left, names_right = names(left), names(right)
    if names_left and names_right and names_left != names_right:
        return ""
    if not (names_left and names_right) and len(normalized(left.title).split()) < 5:
        return ""
    return "pdf_sha256_and_work_frontmatter"


def identify_record(paper):
    if paper.doi or paper.arxiv_id or paper.entity_key:
        return paper
    for field in ("openalex_id", "semantic_id"):
        if value := getattr(paper, field):
            return paper.model_copy(update={"entity_key": f"{field}:{stable_id(field, value)}"})
    seed = repr((normalized(paper.title), paper.year, names(paper), paper.sources, paper.landing))
    return paper.model_copy(update={"entity_key": "record:" + hashlib.sha256(seed.encode()).hexdigest()[:24]})


def independence(edge, scholar, first_page="", target_teams=(), citing_teams=()):
    target_ids = {k: stable_id(k, v) for k, v in {
        "openalex_id": scholar.get("openalex_id"), "orcid": scholar.get("configured_orcid")}.items() if v}
    citing = [(person, identifiers(person)) for person in edge.paper.authors]
    target = [(person, identifiers(person)) for person in edge.target.authors]
    for position, (person, ids) in enumerate(citing, 1):
        matches = {k: v for k, v in ids.items() if target_ids.get(k) == v}
        if matches:
            return {"status": "TARGET_SELF_CITATION", "author_position": position, "matching_ids": matches}
    for position, (person, ids) in enumerate(citing, 1):
        for original, original_ids in target:
            matches = {k: v for k, v in ids.items() if original_ids.get(k) == v}
            if matches:
                is_target = normalized(original.name) == normalized(scholar.get("scholar") or "") and any(
                    original_ids.get(k) == v for k, v in target_ids.items())
                return {"status": "TARGET_SELF_CITATION" if is_target else "COAUTHOR",
                        "author_position": position, "matching_ids": matches}
    aliases = {normalized(scholar.get(k) or "") for k in ("scholar", "scholar_zh")} - {""}
    name_matches = aliases.intersection(names(edge.paper)) | set(names(edge.paper)).intersection(names(edge.target))
    front_match = sorted(alias for alias in aliases if f" {alias} " in f" {normalized(first_page)} ")
    if name_matches or front_match:
        return {"status": "POSSIBLE_OVERLAP", "name_matches": sorted(name_matches), "first_page_matches": front_match}
    documented_teams = sorted(set(target_teams) & set(citing_teams))
    if documented_teams:
        return {"status": "TEAM_CONTINUATION", "team_ids": documented_teams,
                "basis": "Both works are linked to the same documented research team"}
    pairs = [(a, b) for a, _ in citing for b, _ in target
             if any(affiliations_match(x, y) for x in a.affiliations for y in b.affiliations)]
    if pairs:
        return {"status": "UNKNOWN", "limitation": "Shared institutional affiliation warrants team investigation."}
    comparable = target and citing and all((set(a) & set(b)) for _, a in citing for _, b in target)
    affiliations = all(person.affiliations for person, _ in citing + target)
    if comparable and affiliations:
        return {"status": "INDEPENDENT", "basis": "Disjoint stable author identifiers and publication affiliations"}
    return {"status": "UNKNOWN", "limitation": "Incomplete author identifiers or affiliations"}


def reconcile(evidence):
    groups = []
    entities = {}
    for eid, item in sorted(evidence.items()):
        matches, remaining, links = [], [], []
        digest = item.document.sha256 if item.document else ""
        for group in groups:
            matched = [(other.evidence_id, reason) for other in group if (reason := work_binding(
                item.citing, other.citing, digest, other.document.sha256 if other.document else ""))]
            if matched:
                matches.extend(group)
                links.extend({"left": eid, "right": key, "basis": reason} for key, reason in matched)
            else:
                remaining.append(group)
        groups = remaining + [[*matches, item]]
        entities[eid] = links
    work_index, works = {}, []
    for group in groups:
        seed = "\n".join(sorted(item.evidence_id for item in group))
        key = "W-" + hashlib.sha256(seed.encode()).hexdigest()[:16]
        members = [item.evidence_id for item in group]
        work_index.update(dict.fromkeys(members, key))
        works.append(dict(work_id=key, titles=sorted({item.citing.title for item in group}), relations=members,
                          identifiers={field: sorted({getattr(item.citing, field) for item in group if getattr(item.citing, field)})
                                       for field in ("doi", "arxiv_id", "openalex_id", "semantic_id")},
                          documents=list({(item.document.sha256, item.document.url): item.document.model_dump(mode="json")
                                          for item in group if item.document}.values()),
                          bindings=[link for eid in members for link in entities[eid]]))
    return work_index, works


def entity_counts(evidence, cases, work_index, relations):
    positive = {case.evidence_id for case in cases}
    status_counts = Counter(relations[eid]["status"] for eid in relations if eid in evidence)
    return {
        "raw_confirmed_relations": len(evidence),
        "unique_citing_works": len(set(work_index.values())),
        "evidence_fragments": sum(len(item.excerpts) for item in evidence.values()),
        "positive_works": len({work_index[k] for k in positive}),
        "positive_without_overlap_signals": len({work_index[k] for k in positive if relations.get(k, {}).get("status")
                                                 in {"INDEPENDENT", "UNKNOWN"} and not relations[k].get("limitation","").startswith("Shared")}),
        "independent_positive_works": len({work_index[k] for k in positive if relations.get(k, {}).get("status") == "INDEPENDENT"}),
        "distinguished_positive_works": len({work_index[c.evidence_id] for c in cases if c.important_person_ids}),
        "independence_relations": dict(status_counts),
    }
