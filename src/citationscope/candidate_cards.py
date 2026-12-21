"""One-pass contribution-aware selection from frozen, unlabelled preview inputs."""

import re
from . import citation_graph as core, candidate_pool
from .citation_graph import normalized
from .fulltext import clean


def preceding(span, blocks):
    hits = [
        clean(b.text)
        for b in blocks
        if not b.reference and b.page == span["page"] and span["text"] in clean(b.text)
    ]
    if len(hits) != 1 or hits[0].count(span["text"]) != 1:
        return ""
    head = hits[0].split(span["text"], 1)[0].strip()
    return re.split(r"(?<=[.!?])\s+", head)[-1][-220:]


def card(rt, d, x, db, *, scholar, people):
    edge = core.edge_for(d, x)
    doc = core.Document.model_validate(x["doc"])
    if not all(s["version"] == doc.sha256 for s in x["spans"]):
        raise ValueError("preview version mismatch")
    blocks = core.read_document(doc, edge.paper, rt.store)
    hints = []
    for i, a in enumerate(edge.paper.authors, 1):
        if normalized(a.name) == normalized(scholar):
            continue
        for claim in db.get(normalized(a.name), []):
            hints.append(
                dict(
                    position=i,
                    name=a.name,
                    title=claim["title"],
                    match="institution" if candidate_pool.aligned(a, claim) else "name only",
                )
            )
    if hints:
        verified = {(q["author_position"], h["title"]) for q in people for h in q["distinctions"]}
        for h in hints:
            if (h["position"], h["title"]) in verified:
                h["match"] = "verified"
    return dict(
        id=x["id"],
        title=edge.paper.title,
        abstract=(edge.paper.abstract or "")[:420],
        distinctions=hints,
        anchors=max(s["other_anchors"] for s in x["spans"]) + 1,
        passages=[
            dict(
                section=s["section"][:90],
                group=s["grouped"],
                location=s["location"],
                before=preceding(s, blocks),
                text=s["text"],
                after=s["next_sentence"],
            )
            for s in x["spans"]
        ],
    )
