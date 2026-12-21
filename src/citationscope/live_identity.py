import json, re
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from .models import normalized
from .person_research import official_url
from . import byline


def bibliography(rt, paper, pos):
    # DBLP's CoRR record keys encode the arXiv month and sequence.
    if not re.fullmatch(r"\d{4}\.\d{4,5}", paper.arxiv_id or ""):
        return [], []
    a = paper.authors[pos - 1]
    rec = rt.web.get(
        "https://dblp.org/rec/journals/corr/abs-" + paper.arxiv_id.replace(".", "-") + ".xml", "DBLP"
    )
    if not rec:
        return [], []
    if b"<dblp" not in rec.data and b"<article" not in rec.data:
        rt.store.event(
            "identity_source_unavailable", dict(source="DBLP", reason="not_xml", snapshot=rec.file)
        )
        return [], []
    soup = BeautifulSoup(rec.data, "html.parser")
    authors = soup.find_all("author")
    if (
        not soup.title
        or normalized(soup.title.get_text()) != normalized(paper.title)
        or not any("/abs/" + paper.arxiv_id == urlsplit(s.get_text()).path for s in soup.select("ee"))
        or len(authors) < pos
    ):
        return [], []
    name = authors[pos - 1]
    if normalized(re.sub(r" \d{4}$", "", name.get_text())) != normalized(a.name):
        return [], []
    pid = name.get("pid", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+", pid):
        return [], []
    uri = "https://dblp.org/pid/" + pid
    person = rt.web.get(uri + ".xml", "DBLP")
    if not person:
        return [], []
    home = BeautifulSoup(person.data, "html.parser").select_one("www[key^='homepages/']")
    if not home:
        return [], []
    links = [
        dict(
            work=paper.title,
            author=a.name,
            position=pos,
            arxiv=paper.arxiv_id,
            affiliation=note.get_text(strip=True),
            identifier=uri,
            record=rec.file,
            profile=person.file,
        )
        for note in home.select("note[type=affiliation]")
    ]
    return links, [tag.get_text(strip=True) for tag in home.select("url")]


def profile_claims(page, a, orgs):
    if not official_url(page.url):
        return []
    soup = BeautifulSoup(page.data, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    claims = []
    for node in soup.select("p,li"):
        raw = " ".join(node.get_text(" ", strip=True).split())
        if not 15 <= len(raw) <= 1200 or raw not in text:
            continue
        if " " + normalized(a.name) + " " not in " " + normalized(raw) + " ":
            continue
        for org in orgs:
            if not org or not byline.org_matches(raw, org):
                continue
            for society in ("ACL", "ACM", "IEEE", "AAAI", "ISCA", "ELLIS"):
                # Require the named person to be the subject of the distinction.
                who = re.escape(a.name)
                if not re.search(
                    r"\b"
                    + who
                    + r"\s+(?:is|was|has been|became)(?: elected| named)? (?:an? )?(?:"
                    + society
                    + r" Fellow|Fellow of (?:the )?"
                    + society
                    + r")\b",
                    raw,
                    re.I,
                ):
                    continue
                claims.append(
                    dict(
                        name=a.name,
                        title=society + " Fellow",
                        year="",
                        affiliation=org,
                        raw=raw,
                        source=page.url,
                        snapshot=page.file,
                    )
                )
    return claims


def lookup(rt, edge, doc, front, pos, db, action):
    from .retrieval import Retrieval

    a = edge.paper.authors[pos - 1]
    hints = db.get(normalized(a.name), [])
    supplement = {}
    links, urls = bibliography(rt, edge.paper, pos)
    if action and rt.s.settings.tavily_api_key:
        tool = Retrieval(rt.s)
        result = tool.search(
            tool.settings.web_search_provider,
            (a.name + " " + str(action.get("query", "")))[:240],
            6,
            operation="search_public_web",
        )
        urls.extend(x["url"] for x in result.results)
    profiles = []
    if re.fullmatch(r"https://orcid.org/[\dX-]{19}", a.orcid or ""):
        src = rt.web.get(
            "https://pub.orcid.org/v3.0/" + a.orcid.split("/")[-1] + "/person",
            "ORCID",
            headers={"Accept": "application/json"},
            validate=json.loads,
        )
        page = json.loads(src.data) if src else {}
        urls.extend(
            (x.get("url") or {}).get("value", "")
            for x in (page.get("researcher-urls") or {}).get("researcher-url", [])
        )
    # Public ORCID can corroborate missing employer information only when the
    # same ORCID explicitly lists the same society distinction and employer.
    if hints and re.fullmatch(r"https://orcid.org/[\dX-]{19}", a.orcid or ""):
        src = rt.web.get(
            "https://pub.orcid.org/v3.0/" + a.orcid.split("/")[-1] + "/distinctions",
            "ORCID distinctions",
            headers={"Accept": "application/json"},
            validate=json.loads,
        )
        if src:
            for group in json.loads(src.data).get("affiliation-group", []):
                for item in group.get("summaries", []):
                    q = item.get("distinction-summary") or {}
                    for h in hints:
                        org = (q.get("organization") or {}).get("name", "")
                        role = q.get("role-title", "")
                        if not org or normalized(role) != normalized(h["title"]):
                            continue
                        if not any(byline.org_matches(b, org) for b in a.affiliations):
                            continue
                        profiles.append(
                            dict(
                                name=a.name,
                                title=h["title"],
                                year="",
                                affiliation=org,
                                raw=q,
                                source=src.url,
                                snapshot=src.file,
                            )
                        )
    for url in dict.fromkeys(u for u in urls if u and official_url(u)):
        page = rt.web.get(url, "official biography")
        if page:
            profiles.extend(profile_claims(page, a, a.affiliations or [q["affiliation"] for q in links]))
    verified = []
    for h in byline.lookup_distinction(a, db, profiles):
        match = byline.verify_author_identity(rt, edge, doc, front, pos, h, links)
        if match:
            verified.append(match)
    return verified, dict(
        name=a.name,
        position=pos,
        action=action,
        roster=[h["title"] for h in hints],
        links=links,
        profiles=profiles,
        supplement=supplement,
        search_configured=bool(rt.s.settings.tavily_api_key),
    )
