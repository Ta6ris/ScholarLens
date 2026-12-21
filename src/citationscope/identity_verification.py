"""Bind an official roster entry to the exact publication and its byline."""

import re, unicodedata
from . import byline
from .models import normalized
from .high_value import linked_profiles


def marked_org(front, name, org):
    """Support superscript and space-separated numbered author/organization pairs."""
    if not org or not name:
        return ""
    header = re.split(
        r"(?im)^\s*(?:abstract\b|introduction\b|acm reference format)", unicodedata.normalize("NFKC", front)
    )[0][:2200]
    header = re.sub(r"[\u2010-\u2015-]", " ", header)
    label = r"(\d{1,2}(?:,\d{1,2})*)"
    person = r"(?<!\w)" + r"\s+".join(map(re.escape, normalized(name).split())) + r"(?![a-zA-Z])"
    if len(re.findall(person, header, re.I)) != 1:
        return ""
    hit = re.search(person + r"[ \t]*[*†‡]*[ \t]*" + label + r"(?!\d)", header, re.I)
    if not hit:
        return ""
    for code in hit[1].split(","):
        lines = re.findall(
            r"(?m)(?:^|[,;]\s*)[ \t]*" + code + r"[ \t]*([A-Za-z][^\d\n;]{3,180})", header[hit.end() :]
        )
        if len(lines) == 1 and byline.org_matches(lines[0], org):
            return "numbered institution " + code
    return ""


def bind(rt, edge, doc, front, pos, h, links):
    if not h.get("affiliation"):
        return None
    # The same-title distinction cannot migrate between two homonyms.
    a = edge.paper.authors[pos - 1]
    if normalized(h["name"]) != normalized(a.name):
        return None
    return byline.verify_author_identity(rt, edge, doc, front, pos, h, links, extra_binding=marked_org)


def roster_people(rt, edge, doc, db):
    import pymupdf

    hints = [
        (i, h)
        for i, a in enumerate(edge.paper.authors, 1)
        for h in db.get(normalized(a.name), [])
        if h["affiliation"]
    ]
    if not hints:
        return []
    with pymupdf.open(rt.store.directory / doc.file) as f:
        front = f[0].get_text()
    people = {}
    for pos, h in hints:
        if (
            sum(r["title"] == h["title"] and normalized(r["name"]) == normalized(h["name"]) for _, r in hints)
            != 1
        ):
            continue
        q = bind(rt, edge, doc, front, pos, h, [])
        if q:
            if pos in people:
                people[pos]["distinctions"].extend(q["distinctions"])
            else:
                people[pos] = q
    return linked_profiles(dict(people=list(people.values())))
