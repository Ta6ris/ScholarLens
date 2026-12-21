"""Evidence-bound public profile investigation."""

import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .models import Status, normalized
from .retrieval import Retrieval
from .research_profiles import text_with
from .store import timestamp

OFFICIAL = {
    "acm.org",
    "ieee.org",
    "aclweb.org",
    "aaai.org",
    "ellis.eu",
    "nasonline.org",
    "nae.edu",
    "royalsociety.org",
    "cas.cn",
    "cae.cn",
}


def official_url(url):
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    host = parsed.hostname or ""
    domain = any(host == provider or host.endswith("." + provider) for provider in OFFICIAL)
    education = bool(re.search(r"\.(?:edu(?:\.[a-z]{2})?|ac\.[a-z]{2})$", host))
    return (
        parsed.scheme == "https"
        and parsed.username is None
        and parsed.netloc == host
        and (domain or education)
    )


def verify_title(record, raw, proof, identity_quote, title, homonyms=1):
    if not all(isinstance(s, str) and s.strip() for s in (proof, identity_quote, title)):
        return None
    if not (
        12 <= len(proof) <= 1000
        and len(identity_quote) <= 1500
        and proof in raw
        and identity_quote in raw
        and title in proof
        and homonyms == 1
    ):
        return None
    person = normalized(record["name"])
    if not person or f" {person} " not in f" {normalized(proof)} ":
        return None
    terms = {k: v for k, v in record["identifiers"].items() if v}
    name_tied = f" {person} " in f" {normalized(identity_quote)} "
    observed = normalized(identity_quote)
    affiliation = next(
        (
            a
            for a in record["affiliations"]
            if len(normalized(a).split()) >= 2 and f" {normalized(a)} " in f" {observed} "
        ),
        "",
    )
    work = next(
        (
            p["title"]
            for p in record["papers"]
            if len(normalized(p["title"]).split()) >= 5
            and f" {normalized(p['title'])} " in f" {normalized(raw)} "
        ),
        "",
    )
    orcid = terms.get("orcid", "").rstrip("/").rsplit("/", 1)[-1]
    if not terms or not name_tied or not ((affiliation and work) or (orcid and orcid in identity_quote)):
        return None
    return {
        "orcid": orcid if orcid and orcid in identity_quote else "",
        "affiliation": affiliation,
        "work": work,
    }


def investigate(scholarly, model, authors, leads, by_name, limit):
    tool = Retrieval(scholarly)
    store = model.store
    source = tool.catalog("search_public_web")[tool.settings.web_search_provider]
    if not source["available"]:
        store.event(
            "identity_tool_status",
            {"tool": "search_public_web", "status": source.get("status", "SOURCE_UNAVAILABLE")},
        )
        return []
    verified = []
    for pid in list(leads)[:limit]:
        record = authors[pid]
        if not record["identifiers"]:
            continue
        key = "public_person:" + pid
        saved = store.get(key)
        if saved is None:
            saved = inspect_person(tool, model, record, by_name)
            if saved is None:
                continue
            store.put(key, saved)
        for paper in record["papers"]:
            if saved.get("status") == Status.VERIFIED:
                verified.append(
                    {
                        **record,
                        **saved,
                        "status": Status.VERIFIED,
                        "evidence_id": paper["evidence_id"],
                        "author_position": paper["author_position"],
                        "citing_paper": paper["title"],
                    }
                )
    return verified


def inspect_person(tool, model, record, by_name):
    observations, choices, pages, attempted = [], [], [], set()
    source = tool.settings.web_search_provider
    person = {k: record[k] for k in ("name", "identifiers", "affiliations", "papers")}
    for _ in range(5):
        reply = model.ask(
            "person_research",
            dict(
                person=person,
                observations=observations,
                options=choices,
                profiles=[
                    {"index": i, "url": p["source"], "excerpt": p["excerpt"]} for i, p in enumerate(pages)
                ],
            ),
        )
        if not reply:
            return None
        action = reply.get("action")
        if action == "search":
            query = str(reply.get("query", ""))[:240]
            if (
                not query.strip()
                or normalized(query) in attempted
                or not tool.catalog("search_public_web")[source]["available"]
            ):
                break
            attempted.add(normalized(query))
            result = tool.search(source, query, 8, operation="search_public_web")
            obs = result.model_dump(mode="json")
            observations.append({k: v for k, v in obs.items() if k != "results"})
            for row in result.results:
                if official_url(row["url"]) and row["url"] not in {x["url"] for x in choices}:
                    choices.append({**row, "index": len(choices)})
            model.store.event("person_tool", {"person_id": record["person_id"], **observations[-1]})
        elif action == "read":
            idx = reply.get("index")
            if type(idx) is not int or idx not in range(len(choices)) or idx in attempted:
                break
            attempted.add(idx)
            page = tool.web.get(choices[idx]["url"], "官方人物来源", redirects=False)
            if not page:
                observations.append({"status": tool.web.last_error, "index": idx})
                continue
            soup = BeautifulSoup(page.data, "html.parser")
            for node in soup(["script", "style", "noscript"]):
                node.decompose()
            raw = " ".join(soup.stripped_strings)
            pages.append(
                dict(
                    source=page.url,
                    snapshot=page.file,
                    source_hash=page.sha256,
                    retrieved_at=tool.web.last_fetched_at or timestamp(),
                    raw_page=raw,
                    excerpt=text_with(soup, record["name"]) + "\n" + raw[:2400],
                )
            )
        elif action == "submit":
            idx = reply.get("index")
            if type(idx) is not int or idx not in range(len(pages)):
                break
            page = pages[idx]
            proof, identity, title = (reply.get(key, "") for key in ("proof", "identity_quote", "title"))
            check = verify_title(
                record,
                page["raw_page"],
                proof,
                identity,
                title,
                len(by_name.get(normalized(record["name"]), ())),
            )
            # The title must be conferred by a named recognized body, confirmed
            # on its official platform or a verified institution's biography.
            if check and re.search(
                r"\b(?:fellow|member of|award|medal|laureate|prize)\b|院士|会士", title, re.I
            ):
                award_year = reply.get("year")
                year = (
                    str(award_year)
                    if type(award_year) is int and re.search(rf"\b{award_year}\b", proof)
                    else ""
                )
                distinction = {k: page[k] for k in ("source", "snapshot", "source_hash", "retrieved_at")}
                distinction.update(
                    title=title,
                    raw=proof,
                    identity_quote=identity,
                    disambiguation=check,
                    year=year,
                    time_basis="source_explicit_year" if year else "current_source_award_time_unknown",
                )
                return {
                    "status": Status.VERIFIED,
                    "distinctions": [distinction],
                    "attempted_sources": [p["source"] for p in pages],
                }
            observations.append(
                {"status": "NEEDS_REVIEW", "reason": "Official wording or identity binding insufficient"}
            )
        else:
            break
    return {
        "status": Status.NEEDS_REVIEW,
        "attempted_sources": [p["source"] for p in pages],
        "observations": observations,
    }
