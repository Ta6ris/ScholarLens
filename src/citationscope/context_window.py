"""Single investigator, paired on frozen bibliographic inputs only."""

import re

from . import citation_graph, diversity
from .fulltext import clean


def adjacent(s, blocks):
    body = next(
        (clean(b.text) for b in blocks if not b.reference and b.number == s.block and b.page == s.page), ""
    )
    if body.count(s.quote) != 1:
        return ""
    tail = body.split(s.quote, 1)[1].strip()
    match = re.match(r".{10,380}?[.!?](?=\s|$)", tail)
    return match[0] if match else ""


def preview(x, loc, blocks, version):
    options = []
    for s in loc.excerpts:
        after = adjacent(s, blocks)
        actor = bool(
            re.search(
                r"\b(we|our)\b.{0,85}\b(use|adopt|build|extend|modify|train|implement|follow|base)",
                s.quote,
                re.I,
            )
        )
        tier = 0 if actor and not s.marker_grouped and s.location == "body" else diversity.priority(s)
        options.append(
            ((tier, not actor, not citation_graph.METHOD.search(s.section), s.page, s.span_id), s, after)
        )
    seen = set()
    for rank, s, after in sorted(options, key=lambda item: item[0]):
        if s.quote in seen:
            continue
        seen.add(s.quote)
        if len(seen) == 1:
            x["tier"] = rank[0]
        x["spans"].append(
            dict(
                span_id=s.span_id,
                text=s.quote,
                page=s.page,
                section=s.section,
                marker=s.anchor,
                grouped=s.marker_grouped,
                version=version,
                location=s.location,
                next_sentence=after,
                other_anchors=len(options) - 1,
            )
        )
        if len(seen) == 3:
            break
