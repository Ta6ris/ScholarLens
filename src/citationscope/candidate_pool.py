"""Additional public citation routes and versioned society directories."""

import re
from bs4 import BeautifulSoup
from . import citation_graph as core
from .citation_graph import Paper, normalized
from .retrieval import atom_rows, preprint

ACL = "https://www.aclweb.org/aclwiki/ACL_Fellows"
ISCA = "https://www.isca-speech.org/ISCA-Fellow-Program"


def directory(html, society):
    soup = BeautifulSoup(html, "html.parser")
    if society == "ISCA":
        for row in soup.select("tr"):
            cells = [x.get_text(" ", strip=True) for x in row.find_all("td", recursive=False)]
            if len(cells) >= 6 and re.fullmatch("20[0-9]{2}", cells[5]) and cells[0] and cells[1]:
                yield cells[1] + " " + cells[0], cells[5], "", " ".join(cells).strip()
        return
    for h in soup.select("h2"):
        y = re.search(r"(20\d\d) Fellows", h.get_text(" ", strip=True))
        if not y:
            continue
        heading = h.parent if "mw-heading" in h.parent.get("class", []) else h
        for tag in heading.find_next_siblings():
            if tag.name == "h2" or tag.find("h2"):
                break
            if tag.name == "ul":
                for li in tag.find_all("li", recursive=False):
                    detail = li.find("ul")
                    if detail:
                        name = " ".join(li.find_all(string=True, recursive=False)).strip()
                        aff = detail.find("li").get_text(" ", strip=True)
                        if name:
                            yield name, y[1], aff, li.get_text(" ", strip=True)
            if tag.name == "p":
                raw = tag.get_text(" ", strip=True)
                following = tag.find_next_sibling()
                if not following or following.name != "ul" or following.find("ul"):
                    continue
                name, _, aff = raw.partition("(")
                if 2 <= len(name.split()) <= 5 and not re.search(r"[:\d]", name):
                    yield name.strip(), y[1], aff.rstrip(")"), raw + " " + following.get_text(" ", strip=True)


def expand(rt, key, *, snapshot):
    d = snapshot
    if d.get("expanded"):
        return d

    target = Paper.model_validate(d["target"])
    versions = [Paper.model_validate(v) for v in d["versions"]]

    def add(source, rows):
        before = len(d["pool"])
        core.ingest(target, versions, rows, d["pool"], source, 1000, d["start"], d["raw"])
        d["notes"].append(
            dict(
                source=source,
                count=len(rows),
                added=len(d["pool"]) - before,
                status=rt.web.last_error or "ok",
            )
        )

    for wid in dict.fromkeys(v.openalex_id.split("/")[-1] for v in versions if v.openalex_id):
        for sort in ("publication_date:desc", "publication_date:asc", "cited_by_count:desc"):
            payload = rt.sch.oa("/works", filter=f"cites:{wid}", sort=sort, per_page=200)
            add("OpenAlex " + sort, [core.open_alex_paper(x) for x in (payload or {}).get("results", [])])
        add("cached graph " + wid, [x for x, _ in rt.sch.cached_citation_pages(wid)])
    query = d["query"].replace('"', "")
    page = rt.web.get(
        "https://export.arxiv.org/api/query",
        "arXiv",
        params={
            "search_query": 'all:"' + query + '"',
            "max_results": 100,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        },
    )
    add("arXiv recent lead", [preprint(row, page.url) for row in atom_rows(page.data)] if page else [])
    d["expanded"] = True

    return d


def affiliation_key(text):
    return normalized(re.sub(r"\s*\([^)]*\)$", "", text)).removeprefix("the ")


def aligned(person, claim):
    label = affiliation_key(claim["affiliation"])
    return (
        normalized(person.name) == normalized(claim["name"])
        and len(label) >= 5
        and any(affiliation_key(a) == label for a in person.affiliations)
    )


def shortlist(d, c, db, *, scholar):
    from .diversity import order

    order(d)
    eligible = []
    target = Paper.model_validate(d["target"])
    for x in d["pool"]:
        paper = Paper.model_validate(x["paper"])
        if not c["years"][0] <= paper.year <= c["years"][1]:
            continue
        hints = [
            (a, row)
            for a in paper.authors
            if normalized(a.name) != normalized(scholar)
            for row in db.get(normalized(a.name), [])
        ]
        x["role_hint"] = bool(hints)
        x["institution_hint"] = any(aligned(a, row) for a, row in hints)
        x["review_hint"] = bool(re.search(r"survey|review|benchmark|evaluat", paper.title, re.I))
        x["resource_hint"] = bool(re.search(r"open.source|checkpoint|github", paper.abstract or "", re.I))
        eligible.append(x)
    relevant = sorted(
        eligible, key=lambda x: (x["sort"][:-1], -int(x["paper"]["cited_by_count"] or 0), x["id"])
    )
    central = sorted(eligible, key=lambda x: -(x["paper"]["cited_by_count"] or 0))
    # Interleave evidence channels. Include the whole direct-mention stratum when it fits.
    queues = {
        "profile": sorted([x for x in relevant if x["role_hint"]], key=lambda x: not x["institution_hint"]),
        "early": [x for x in relevant if x["paper"]["year"] <= target.year + 1],
        "impact": central,
        "technical": relevant,
        "review": [x for x in central if x["review_hint"] or x["resource_hint"]],
    }
    selected = {}

    def take(x, route):
        x["entry"] = route
        selected[x["id"]] = x

    for x in [x for x in relevant if x["route"] == "direct"][: int(c["screen"] * 0.65)]:
        take(x, "direct")
    while len(selected) < min(c["screen"], len(eligible)):
        for route, queue in queues.items():
            x = next((x for x in queue if x["id"] not in selected), None)
            if x:
                take(x, route)
                if len(selected) == c["screen"]:
                    break
    return list(selected.values())
