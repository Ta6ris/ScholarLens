"""Expose complementary passages and navigable evidence, without assigning verdicts."""

import re
from . import citation_graph, context_window

# Retrieval hints only. No change to admissibility, labels or high-value rules.
FACETS = [
    re.compile(
        r"\b(?:strong\w*|superior|advantage\w*|improv\w*|better|effectiv\w*|outperform\w*|efficien\w*|robust\w*|excel\w*|benefit\w*|best)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:adopt\w*|extend\w*|based on|backbone|built|build|architect\w*|modif\w*|derived|follow\w*|base model)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:use[ds]?|code|implementation|checkpoint|train\w*|fine.tun\w*|baseline|compar\w*)\b", re.I
    ),
]


def diverse(spans):
    ranked = sorted(
        spans,
        key=lambda s: (
            s.location != "body",
            s.marker_grouped,
            not citation_graph.METHOD.search(s.section),
            s.page,
            s.span_id,
        ),
    )
    ordered = []
    for pattern in FACETS:
        hit = next(
            (
                s
                for s in ranked
                if not s.marker_grouped
                and s.location == "body"
                and pattern.search(s.quote)
                and s.quote not in {x.quote for x in ordered}
            ),
            None,
        )
        if hit:
            ordered.append(hit)
    seen = set()
    for s in ordered + ranked:
        if s.quote not in seen:
            seen.add(s.quote)
            yield s


def preview(x, loc, blocks, version):
    # Preserve the previous rule ranking even when a different passage leads the card.
    context_window.preview(x, loc, blocks, version)
    x["spans"] = [
        dict(
            span_id=s.span_id,
            text=s.quote,
            page=s.page,
            section=s.section,
            marker=s.anchor,
            grouped=s.marker_grouped,
            version=version,
            location=s.location,
            next_sentence=context_window.adjacent(s, blocks),
            other_anchors=len(loc.excerpts) - 1,
        )
        for s in list(diverse(loc.excerpts))[:3]
    ]
