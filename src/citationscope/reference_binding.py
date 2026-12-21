"""Version 8.5. Resolve duplicate references and provide traceable identity signals."""

from dataclasses import replace
import re
from . import candidate_pool
from .citation_graph import normalized
from .locator import entries, match_entry, locate_detail, Location


def appendix(blocks):
    """Only reopen explicit post-bibliography appendix headings."""
    result = []
    section = ""
    refs = 0
    for b in blocks:
        heading = b.text.strip()
        if (
            b.reference
            and refs >= 3
            and re.fullmatch(
                r"(?:Appendix(?: [A-Z])?|[A-Z]\.?\s+(?:Implementation|Experiment(?:al)?|Additional|Training|Dataset|Evaluation|Supplementary))"
                r"(?: [\w-]+){0,6}",
                heading,
            )
        ):
            section = heading
        if heading.lower() in {"references", "bibliography"}:
            section = ""
        if b.reference and not section:
            refs += 1
        result.append(replace(b, reference=False, section=section) if section and b.reference else b)
    return result


def duplicate_refs(bib, target):
    """Only identical full entries modulo a publication-year suffix can share a work."""
    hits = []
    for e in bib:
        ref, _ = match_entry([e], target, False)
        if ref and ref.method in {"title_author", "doi", "arxiv_id"}:
            hits.append((e, ref))
    if len(hits) < 2 or any(
        e.number is not None or not e.author or not re.fullmatch(r"\d{4}[a-z]", e.year or "") for e, _ in hits
    ):
        return []
    if len({e.year for e, _ in hits}) != len(hits):
        return []
    if len({(e.author, re.sub(r"\b" + e.year + r"\b", e.year[:4], e.text, count=1)) for e, _ in hits}) != 1:
        return []
    if any(sum(b.author == e.author and b.year == e.year for b in bib) != 1 for e, _ in hits):
        return []
    return [r for _, r in hits]


def resolve(blocks, target):
    loc = locate_detail(blocks, target, expanded=True, relaxed=True)
    if loc.reason != "reference_ambiguous":
        return loc, []
    refs = duplicate_refs(entries(blocks), target)
    if not refs:
        return loc, []
    excerpts = {}
    for ref in refs:
        part = locate_detail(blocks, target, expanded=True, relaxed=True, binding=ref)
        for s in part.excerpts:
            excerpts.setdefault(s.span_id, s)
    return Location(list(excerpts.values()), refs[0], "duplicate_resolved"), refs


def org_variants(org):
    """Reversible word order for the same university name, never fuzzy matching."""
    variants = {org}
    if org.startswith("university of "):
        variants.add(org[14:] + " university")
    if org.endswith(" university") and not org.startswith("university of "):
        variants.add("university of " + org[:-11])
    return variants


def byline_org(person, claim):
    label = candidate_pool.affiliation_key(claim["affiliation"])
    if not label or len(label) < 5 or normalized(person.name) != normalized(claim["name"]):
        return ""
    return next(
        (
            candidate_pool.affiliation_key(a)
            for a in person.affiliations
            if candidate_pool.affiliation_key(a) in org_variants(label)
        ),
        "",
    )
