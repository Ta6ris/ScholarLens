"""Search and verify public articles about technical and industrial use."""

import ipaddress
import json
import re
import socket
from datetime import datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .ecosystem import anchor
from .impact_common import canonical_url
from .web_search import provider

QUERIES = (
    "tutorial OR implementation",
    "integration OR framework",
    "deployment OR API OR hosting",
    "company OR production OR case study",
)
TYPES = {
    "TECHNICAL_TUTORIAL",
    "THIRD_PARTY_REPRODUCTION",
    "THIRD_PARTY_INTEGRATION",
    "PUBLIC_HOSTED_API",
    "INDUSTRIAL_ADOPTION",
    "PRODUCTION_DEPLOYMENT",
    "MENTION_ONLY",
}
INDUSTRIAL = {"INDUSTRIAL_ADOPTION", "PRODUCTION_DEPLOYMENT"}
ACTION = {
    "TECHNICAL_TUTORIAL": r"\b(?:install|run|pip|tutorial|you can)\b",
    "THIRD_PARTY_REPRODUCTION": r"\b(?:reproduced|replicated|reimplemented)\b",
    "THIRD_PARTY_INTEGRATION": r"\b(?:integrated|we (?:use|support|added)|our (?:pipeline|integration))\b",
    "PUBLIC_HOSTED_API": r"\b(?:API|endpoint|SDK|subscribe|serverless)\b",
    "INDUSTRIAL_ADOPTION": r"\b(?:we (?:use|adopted|integrated)|our (?:product|service|customers))\b",
    "PRODUCTION_DEPLOYMENT": r"\b(?:in production|production deployment|production traffic|live customers)\b",
}
HYPOTHETICAL = re.compile(
    r"\b(?:how to|can be|could be|can deploy|you can|plan to|"
    r"would|could|might|guide|example|demo|not|never|don't|doesn't|didn't|isn't)\b",
    re.I,
)


def guard_public_request(url):
    """Check destinations before the client sends requests, including redirects."""
    if url.port not in {None, 80, 443} or url.username or url.password:
        raise ValueError("nonpublic_destination")
    if url.scheme == "https" and url.host in {"api.github.com", "huggingface.co", "api.tavily.com"}:
        return
    try:
        addresses = {entry[4][0] for entry in socket.getaddrinfo(url.host, None, type=socket.SOCK_STREAM)}
    except OSError as error:
        raise ValueError("destination_dns_error") from error
    if not addresses or any(
        not ipaddress.ip_address(address).is_global or ipaddress.ip_address(address).is_multicast
        for address in addresses
    ):
        raise ValueError("nonpublic_destination")


def search_queries(project):
    return [f'"{project}" {query}' for query in QUERIES]


def article(html):
    soup = BeautifulSoup(html, "html.parser")

    def meta(*keys):
        for key in keys:
            element = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
            if element and element.get("content"):
                return str(element["content"]).strip()
        return ""

    structured = {}
    for element in soup.find_all("script", type="application/ld+json"):
        try:
            raw = json.loads(element.string or "")
        except ValueError:
            continue
        rows = raw if isinstance(raw, list) else raw.get("@graph", [raw]) if isinstance(raw, dict) else []
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and (row.get("headline") or row.get("datePublished")):
                structured.update(row)
    visible_date = soup.find("time", attrs={"itemprop": "datePublished"})
    published = (
        meta("article:published_time", "datePublished")
        or structured.get("datePublished")
        or (visible_date.get("datetime") or visible_date.get_text(" ", strip=True) if visible_date else None)
    )
    modified = meta("article:modified_time", "dateModified") or structured.get("dateModified")
    publisher = structured.get("publisher")
    publisher = publisher.get("name") if isinstance(publisher, dict) else None
    title = meta("og:title") or (soup.title.get_text(" ", strip=True) if soup.title else "")
    publisher = meta("og:site_name") or (publisher if isinstance(publisher, str) else "")
    for tag in soup.select("script, style, nav, footer, aside, header, form, noscript, [role=navigation]"):
        tag.decompose()
    content = soup.select_one("article") or soup.select_one("main, [role=main]") or soup.body
    text = " ".join(content.stripped_strings) if content else ""
    return title, publisher, iso_date(published), iso_date(modified), text[:8000]


def iso_date(value):
    if not isinstance(value, str):
        return None
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value


def collect(ctx, paper, project):
    search = provider(
        ctx.web,
        ctx.settings,
        search_cache_days=ctx.config.search_cache_days,
        page_cache_days=ctx.config.page_cache_days,
    )
    leads = {}
    for query in search_queries(project)[: ctx.config.web_queries]:
        result = search.search(query, ctx.config.web_results)
        if result.status not in {"SUCCESS", "EMPTY"}:
            ctx.error("", result.failure_detail.get("error", result.status))
        if result.status in {"AUTH_REQUIRED", "ACCESS_DENIED", "RATE_LIMITED"}:
            break
        for rank, row in enumerate(result.results):
            if url := canonical_url(row.get("url")):
                lead = leads.setdefault(url, {"row": {**row, "url": url}, "queries": [], "rank": rank})
                lead["queries"].append(query)
                lead["rank"] = min(rank, lead["rank"])
    ctx.count("web_candidates", len(leads))
    ordered = sorted(leads.items(), key=lambda entry: (entry[1]["rank"], -len(entry[1]["queries"])))[
        : ctx.config.web_pages
    ]
    extracted = search.extract(url for url, _ in ordered)
    for url, reason in extracted.errors.items():
        ctx.error(url, reason)
    ctx.count("provider_extracted", len(extracted.pages))
    return [
        inspect(ctx, paper, project, url, lead, extracted.pages.get(url), search.name + "_search")
        for url, lead in ordered
    ]


def inspect(ctx, paper, project, url, lead, extracted, discovery):
    if extracted and len(extracted.text.strip()) >= 100:
        snapshot = extracted.snapshot
        title, publisher = extracted.title, extracted.publisher
        published, modified = iso_date(extracted.published_at), None
        text = extracted.text[:8000]
        body_source = "provider_extract"
    else:
        snapshot = ctx.snapshot(url, "public web article", cache_days=ctx.config.page_cache_days)
        title, publisher, published, modified, text = (
            article(snapshot[0].data) if snapshot else ("", "", None, None, "")
        )
        body_source = "direct_html" if snapshot else None
    source_url = (canonical_url(snapshot[0].url) or url) if snapshot else url
    basic = dict(
        title=title or lead["row"]["title"],
        publisher=publisher or urlsplit(source_url).hostname,
        published_at=published,
        details={
            "queries": lead["queries"],
            "modified_at": modified,
            "body_source": body_source,
            "search_url": url,
            "search_metadata": lead["row"],
        },
    )
    if snapshot and len(text) < 100:
        ctx.error(source_url, "article_body_unavailable")
    classification = (
        ctx.classify(
            "web_article",
            source_url,
            TYPES,
            {"article": text},
            project=project,
            target=paper.title,
            publisher=basic["publisher"],
        )
        if len(text) >= 100
        else None
    )
    if classification:
        result, _, quote = classification
        impact_type = result["impact_type"]
        names = re.compile(r"(?<![\w-])" + re.escape(project) + r"(?![\w-])", re.I)
        linked = bool(anchor(paper, quote) or names.search(quote))
        publisher_type = result.get("publisher_type")
        if publisher_type not in ("individual", "research_team", "company"):
            publisher_type = None
        verified = linked and impact_type in ACTION and re.search(ACTION[impact_type], quote, re.I)
        if impact_type in INDUSTRIAL:
            direct_claim = bool(
                verified
                and publisher_type == "company"
                and re.search(r"\b(?:we|our)\b", quote, re.I)
                and re.search(
                    r"\b(?:use|uses|using|deployed|adopted|integrated|runs?|running|serves?)\b", quote, re.I
                )
                and not HYPOTHETICAL.search(quote)
            )
            if direct_claim and not publisher and body_source == "provider_extract":
                metadata = ctx.snapshot(
                    source_url, "public web article", cache_days=ctx.config.page_cache_days
                )
                if metadata:
                    _, publisher, page_date, modified, _ = article(metadata[0].data)
                    basic.update(
                        publisher=publisher or basic["publisher"], published_at=published or page_date
                    )
                    basic["details"].update(modified_at=modified, metadata_snapshot=metadata[0].file)
            verified = direct_claim and bool(publisher)
        basic["details"]["use_case"] = str(result.get("use_case") or "")[:500]
        return ctx.case(
            paper,
            "web_article",
            source_url,
            discovery,
            impact_type=impact_type,
            description=str(result.get("summary") or "")[:500],
            evidence=snapshot,
            evidence_url=source_url,
            evidence_text=quote,
            publisher_type=publisher_type,
            confidence="medium" if verified else "low",
            verification_status="verified"
            if verified
            else "rejected"
            if impact_type == "MENTION_ONLY"
            else "candidate",
            **basic,
        )
    return ctx.case(
        paper,
        "web_article",
        source_url,
        discovery,
        impact_type="MENTION_ONLY",
        description="网页线索待核查",
        evidence=snapshot,
        **basic,
    )
