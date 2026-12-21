import random
import re
from .models import Paper, normalized
from .locator import model_alias, locate_detail
from .fulltext import known_links
from .retrieval import Retrieval


def alias(target):
    name = model_alias(target)
    if name:
        return name
    hit = re.search(
        r"\b(?:propose|present|introduce|release)\s+(?:an? )?([A-Za-z0-9-]{3,35})\b", target.abstract, re.I
    )
    if hit and sum(c.isupper() for c in hit[1]) >= 2:
        return hit[1]
    return target.title.split(":")[0][:100]


def diversify(rt, d):
    """Mix independently sourced leads with graph edges before the 60-work cut."""
    from .citation_graph import ingest, identical
    from .models import merge_papers

    versions = [Paper.model_validate(v) for v in d["versions"]]
    t = versions[0]
    query = alias(t)
    tools = Retrieval(rt.sch)
    leads = []
    raw = []
    for source in ("arxiv", "openalex", "crossref"):
        result = tools.search(source, query, limit=10)
        accepted = 0
        label = source + " search lead"
        for record in result.results:
            p = Paper.model_validate(record)
            if normalized(query) not in normalized(p.title + " " + p.abstract):
                raw.append(dict(source=label, title=p.title, id=p.key, reason="query_phrase_absent"))
                continue
            accepted += 1
            ingest(t, versions, [p], leads, label, 60, d["start"], raw)
        d["notes"].append(
            dict(
                source=label,
                status=str(result.status),
                query=query,
                count=len(result.results),
                eligible_mentions=accepted,
            )
        )
    merged = []
    for x in leads:
        p = Paper.model_validate(x["paper"])
        y = next((y for y in d["pool"] if identical(p, Paper.model_validate(y["paper"]))), None)
        if y:
            y["paper"] = merge_papers(Paper.model_validate(y["paper"]), p).model_dump(mode="json")
            y["sources"] += x["sources"]
        else:
            merged.append(x)
    extra = merged[:12]
    first = d["pool"][: 60 - len(extra)]
    for x in d["pool"][len(first) :]:
        d["raw"].append(
            dict(id=x["paper"]["title"], reason="graph_reserve_for_leads", source=x["sources"][0])
        )
    d["pool"] = first + extra
    for n, x in enumerate(d["pool"], 1):
        x["id"] = f"C{n:02d}"
    for rec in raw:
        if rec.get("canonical"):
            old = leads[int(rec.pop("canonical")[1:]) - 1]
            hit = next(
                (
                    y
                    for y in d["pool"]
                    if identical(Paper.model_validate(old["paper"]), Paper.model_validate(y["paper"]))
                ),
                None,
            )
            rec["canonical"] = hit["id"] if hit else ""
            rec["reason"] = "matched_graph" if hit and hit in first else "lead" if hit else "lead_limit"
    d["raw"].extend(raw)
    d.update(policy="V7.1", query=query, lead_count=len(extra))


def order(data):
    """Sample different routes into the literature, independent of raw citation volume."""
    t = Paper.model_validate(data["target"])
    name = normalized(alias(t))

    def terms(text):
        return {
            w[:6]
            for w in normalized(text).split()
            if len(w) >= 5
            and w
            not in {
                "their",
                "these",
                "paper",
                "using",
                "which",
                "based",
                "towards",
                "model",
                "models",
                "propose",
                "proposed",
                "method",
                "approach",
                "results",
                "system",
                "introduce",
                "first",
                "introduces",
            }
        }

    field = terms(t.title + " " + t.abstract) - terms(name)
    title = terms(t.title) - terms(name)
    routes = {"direct": [], "technical": [], "breadth": []}
    for x in data["pool"]:
        p = Paper.model_validate(x["paper"])
        text = normalized(p.title + " " + p.abstract)
        mention = bool(name and " " + name + " " in " " + text + " ")
        overlap = terms(text) & field
        graph = any(not s.endswith("lead") for s in x["sources"])
        direct = mention and (graph or len(overlap) >= 2)
        action = bool(
            re.search(
                r"\b(?:adapt|extend|adopt|improv|reus|fine tun|compar|evaluat|benchmark|accelerat|scalab)",
                text,
            )
        )
        x["route"] = "direct" if direct else "technical" if title & terms(p.title) else "breadth"
        x["sort"] = [
            -int(direct),
            -int(graph or direct),
            -int(bool(known_links(p))),
            -int(action),
            -len(title & terms(p.title)),
            -min(12, len(overlap)),
            x["id"],
        ]
        routes[x["route"]].append(x)
    ranked = sorted(data["pool"], key=lambda x: x["sort"])
    chosen = []
    authors = set()
    for route, n in (("direct", 7), ("technical", 3), (None, 10)):
        count = 0
        for x in ranked:
            if count >= n or len(chosen) >= 10:
                break
            if x in chosen or route and x["route"] != route:
                continue
            authorship = x["paper"]["authors"]
            first = normalized(authorship[0]["name"]) if authorship else x["id"]
            if first not in authors:
                authors.add(first)
                chosen.append(x)
                count += 1
    rest = [x for x in ranked if x not in chosen]
    random.Random(42).shuffle(rest)
    return chosen + rest


def rebound(store, blocks, target, loc):
    """Use only exact version identities. Reconstruct lost numbered bibliography boundaries."""
    from .paper_versions import alternate_location
    from .locator import entries, match_entry, NUMBERED, target_surname
    from dataclasses import replace

    if loc.reference or loc.reason != "reference_not_found":
        return loc
    original = alternate_location(store, blocks, target, loc)
    if original.reference:
        return original
    numbered = [
        int(m[1] or m[2]) for b in blocks for line in b.text.splitlines() if (m := NUMBERED.match(line))
    ]
    numbers = set(numbered)
    if not any(n + 1 in numbers and n + 2 in numbers for n in numbers):
        return loc
    marked = {i for i, b in enumerate(blocks) if any(NUMBERED.match(line) for line in b.text.splitlines())}
    tagged = [
        replace(b, reference=True)
        for i, b in enumerate(blocks)
        if i in marked or i - 1 in marked or i - 2 in marked
    ]
    refs = entries(tagged)
    surname = target_surname(target)
    if not surname:
        return loc
    valid = []
    for entry in refs:
        if (
            len(entry.text) > 1800
            or not entry.number
            or numbered.count(entry.number) != 1
            or not (entry.number - 1 in numbers or entry.number + 1 in numbers)
        ):
            continue
        body = NUMBERED.sub("", entry.text, count=1)
        if not normalized(body).startswith(surname + " ") and entry.author != surname:
            continue
        if not entry.year or target.year and abs(int(entry.year[:4]) - target.year) > 2:
            continue
        valid.append(replace(entry, author=surname))
    ref, _ = match_entry(valid, target, False)
    if not ref or ref.method not in ("doi", "arxiv_id", "title_author"):
        return loc
    clean_blocks = [
        replace(b, reference=True) if any(NUMBERED.match(line) for line in b.text.splitlines()) else b
        for b in blocks
    ]
    result = locate_detail(
        clean_blocks,
        target,
        expanded=True,
        relaxed=True,
        binding=ref.model_copy(update={"method": "numbered:" + ref.method}),
    )
    return result if result.excerpts else loc


def priority(s):
    from .analysis import METHOD, TECHNICAL

    if s.location != "body" or s.marker_grouped:
        return 2
    if re.search(
        r"\b(?:adopt|extend|built|follow|backbone|fine.tun|modif|improv|effective|strong|superior|better|more scalable|based on)",
        s.quote,
        re.I,
    ):
        return 0
    if TECHNICAL.search(s.quote) or METHOD.search(s.section):
        return 1
    return 3
