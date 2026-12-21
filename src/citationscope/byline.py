"""Identity checks on immutable selected papers. Only the harness assigns VERIFIED."""

import hashlib
import re
from . import candidate_pool
from .citation_graph import normalized
from .research_profiles import person_key


def search_author_profile(name, catalog):
    return [h for h in catalog if normalized(h["name"]) == normalized(name)]


def lookup_distinction(author, db, catalog):
    name = normalized(author.name)
    hits = db.get(name, [])
    result = []
    for q in search_author_profile(name, catalog):
        matching = [r for r in hits if r["title"] == q["title"]]
        if matching:
            if len(matching) != 1 or q["year"] and matching[0]["year"] != q["year"]:
                continue
            q = dict(q, roster=matching[0])
        result.append(q)
    return result + [r for r in hits if r["title"] not in {q["title"] for q in result}]


def org_matches(value, org):
    from .reference_binding import org_variants

    return any(
        " " + s + " " in " " + normalized(value) + " "
        for s in org_variants(candidate_pool.affiliation_key(org))
        if len(s) >= 5
    )


def byline(front, name, org):
    # Do not count names repeated in publisher citation footers.
    header = re.split(r"(?im)^(?:abstract\b|acm reference format|figure 1[:.]|introduction\b)", front)[0][
        :2100
    ]
    header = re.sub(r"\S+@\S+", "", header)
    pattern = r"(?<!\w)" + r"[\s\-‐‑–]*".join(map(re.escape, normalized(name).split())) + r"(?![a-zA-Z])"
    matches = list(re.finditer(pattern, header, re.I))
    if len(matches) != 1:
        return ""
    tail = header[matches[0].end() :]
    symbol = re.match(r"(\d{1,2}(?:,\d{1,2})*|[†‡])", tail)
    if symbol:
        for label in symbol[1].split(","):
            sections = re.findall(
                r"(?:^|[\n, ]+)" + re.escape(label) + r"[ \t]*([A-Za-z][^\d\n†‡]{2,189})",
                tail[symbol.end() :],
            )
            if len(sections) == 1 and org_matches(sections[0], org):
                return "affiliation marker " + label
        return ""
    # Unnumbered multi-line bylines must be local to the author.
    if tail.startswith("\n") and org_matches("\n".join(tail.splitlines()[1:4]), org):
        return "local byline"
    return ""


def intact(rt, h):
    path = rt.store.directory / h["snapshot"]
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == path.name


def verify_author_identity(rt, edge, doc, front, i, h, links, *, extra_binding=None):
    a = edge.paper.authors[i - 1]
    org = h["affiliation"]
    if (
        not org
        or not intact(rt, h)
        or ("roster" in h and not intact(rt, h["roster"]))
        or sum(normalized(x.name) == normalized(a.name) for x in edge.paper.authors) != 1
    ):
        return None
    loc = byline(front, a.name, org)
    if not loc and extra_binding:
        loc = extra_binding(front, a.name, org)
    if not loc:
        return None
    ids = [v for v in (a.openalex_id, a.orcid, a.semantic_id) if v]
    matched = any(org_matches(b, org) for b in a.affiliations)
    link = None
    if not ids or not matched:
        evidence = [
            q
            for q in links
            if q["work"] == edge.paper.title
            and q["author"] == a.name
            and q["position"] == i
            and q["arxiv"]
            and q["arxiv"] == edge.paper.arxiv_id
            and org_matches(q["affiliation"], org)
            and q["identifier"].startswith("https://dblp.org/pid/")
        ]
        if len(evidence) != 1 or (a.affiliations and not matched):
            return None
        link = evidence[0]
        ids.append(link["identifier"])
    return dict(
        author_position=i,
        name=a.name,
        status="VERIFIED",
        person_id=person_key(a),
        evidence_id=edge.evidence_id,
        identifiers=ids,
        affiliations=a.affiliations or [org],
        byline_page=1,
        byline_hash=doc.sha256,
        binding=loc,
        bibliographic_link=link,
        distinctions=[
            dict(
                h,
                after_publication=int(h["year"]) > edge.paper.year if h["year"] and edge.paper.year else None,
            )
        ],
    )
