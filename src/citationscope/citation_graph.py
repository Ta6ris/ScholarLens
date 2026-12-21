"""Deduplicate cited versions and identify citation edges."""

import hashlib
import json
from datetime import date
from .models import Paper, Citation, normalized, Document
from .scholarly import open_alex_paper
from .storage_io import save, read


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


from .fulltext import read_document
from .discovery import author_overlap
from .entities import identify_record
from .analysis import METHOD


def identical(a, b):
    if any(
        getattr(a, k) and getattr(a, k).casefold() == getattr(b, k).casefold()
        for k in ("doi", "arxiv_id", "openalex_id", "semantic_id")
    ):
        return True
    if normalized(a.title) != normalized(b.title):
        # A missing short name before a colon requires matching authorship.
        def suffix(p):
            prefix, colon, title = p.title.partition(":")
            return normalized(title if colon and len(prefix.split()) == 1 else p.title)

        return bool(
            a.authors
            and b.authors
            and len(suffix(a).split()) >= 6
            and suffix(a) == suffix(b)
            and normalized(a.authors[0].name) == normalized(b.authors[0].name)
            and a.year
            and b.year
            and abs(a.year - b.year) <= 2
        )
    return (
        not a.authors
        or not b.authors
        or bool({normalized(x.name) for x in a.authors} & {normalized(x.name) for x in b.authors})
    )


def ingest(target, versions, rows, pool, source, limit, start, logrows):
    for p in rows:
        p = identify_record(p)
        record = dict(source=source, id=p.openalex_id or p.semantic_id or p.key, title=p.title, year=p.year)
        logrows.append(record)
        if any(identical(v, p) or normalized(v.title) == normalized(p.title) for v in versions):
            record["reason"] = "target_mirror"
        elif (
            not p.title
            or not p.year
            or p.year < int(start[:4])
            or p.year > date.today().year
            or (
                p.published
                and not p.published.endswith("-01-01")
                and not p.arxiv_id
                and not start <= p.published <= date.today().isoformat()
            )
        ):
            record["reason"] = "date_or_metadata"
        elif dup := next((x for x in pool if identical(Paper.model_validate(x["paper"]), p)), None):
            record.update(reason="same_identifier_or_title_author", canonical=dup["id"])
            if source not in dup["sources"]:
                dup["sources"].append(source)
            if p.title != dup["paper"]["title"]:
                dup.setdefault("aliases", []).append(p.title)
        elif len(pool) >= limit:
            record["reason"] = "pool_limit"
            break
        else:
            k = f"C{len(pool) + 1:02d}"
            record.update(reason="included", canonical=k)
            pool.append(
                dict(
                    id=k,
                    paper=p.model_dump(mode="json"),
                    sources=[source],
                    overlap=author_overlap(target, p),
                    origin="initial" if limit == 60 else "external",
                )
            )


def edge_for(d, x):
    return Citation(
        target=d["target"],
        paper=x["paper"],
        relations=x["sources"],
        sample_reason="frozen",
        author_overlap=x["overlap"],
    )


__all__ = ["Document", "METHOD", "Paper", "normalized", "open_alex_paper", "read", "read_document", "save"]
