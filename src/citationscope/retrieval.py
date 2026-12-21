"""Query tools return typed observations and unverified publication leads."""

from dataclasses import dataclass
import json
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from pydantic import BaseModel, Field, ValidationError, field_validator

from .models import Author, Paper, PDFLink, canonical_doi
from .scholarly import OA, S2, CR, S2_FIELDS, arxiv_id, crossref_paper, open_alex_paper, semantic_paper
from .source_health import ToolResult, ToolStatus, error_status
from .web_search import TAVILY_URL, provider


class Query(BaseModel):
    source: str
    query: str = Field(min_length=2, max_length=240)
    limit: int = Field(default=10, ge=1, le=20)
    author: str = Field(default="", max_length=120)

    @field_validator("query", mode="before")
    @classmethod
    def normalize_space(cls, value):
        return " ".join(value.split()) if isinstance(value, str) else value


@dataclass(frozen=True)
class Source:
    url: str
    coverage: str
    operations: tuple[str, ...] = (
        "search_papers_by_query",
        "search_publications",
        "search_related_papers",
        "search_author_publications",
    )


SOURCES = {
    "openalex": Source(OA + "/works", "Multidisciplinary graph and publications"),
    "semantic": Source(S2 + "/paper/search", "Multidisciplinary publications"),
    "crossref": Source(CR, "Registered scholarly DOI metadata"),
    "dblp": Source("https://dblp.org/search/publ/api", "Computer science bibliography"),
    "europe_pmc": Source("https://www.ebi.ac.uk/europepmc/webservices/rest/search", "Life sciences"),
    "arxiv": Source(
        "https://export.arxiv.org/api/query",
        "Open preprints in covered disciplines",
        ("search_preprints", "find_public_versions", "search_papers_by_query"),
    ),
    "tavily": Source(
        TAVILY_URL + "/search", "Public web and official profile discovery", ("search_public_web",)
    ),
}


def pick(value, *path):
    for part in path:
        value = value[part]
    if not isinstance(value, list):
        raise ValueError("results must be an array")
    return value


def dblp(row, url):
    info = row["info"]
    authors = (info.get("authors") or {}).get("author") or []
    authors = authors if isinstance(authors, list) else [authors]
    return Paper(
        title=info["title"].rstrip("."),
        year=info.get("year"),
        doi=canonical_doi(info.get("doi")),
        authors=[Author(name=a["text"] if isinstance(a, dict) else a) for a in authors],
        landing=[info["ee"]] if isinstance(info.get("ee"), str) else [],
        sources=[info.get("url") or url],
    )


def pmc(row, url):
    pmcid = row.get("pmcid")
    landing = [f"https://europepmc.org/articles/{pmcid}"] if pmcid else []
    authors = [
        Author(name=a["fullName"])
        for a in (row.get("authorList") or {}).get("author", [])
        if a.get("fullName")
    ]
    if not authors:
        authors = [
            Author(name=name.strip().rstrip("."))
            for name in (row.get("authorString") or "").split(",")
            if name.strip()
        ]
    return Paper(
        title=row["title"].rstrip("."),
        year=row.get("pubYear"),
        doi=canonical_doi(row.get("doi")),
        abstract=row.get("abstractText") or "",
        landing=landing,
        sources=landing or [url],
        authors=authors,
    )


ATOM = {"a": "http://www.w3.org/2005/Atom"}


def atom_rows(data):
    root = ET.fromstring(data)
    if root.tag != f"{{{ATOM['a']}}}feed":
        raise ValueError("missing Atom feed")
    return root.findall("a:entry", ATOM)


def preprint(row, url):
    link = row.findtext("a:id", "", ATOM)
    identifier = arxiv_id(link)
    if not identifier:
        raise ValueError("missing arXiv ID")
    date = row.findtext("a:published", "", ATOM)[:10]
    return Paper(
        title=" ".join(row.findtext("a:title", "", ATOM).split()),
        arxiv_id=identifier,
        year=int(date[:4]),
        published=date,
        abstract=" ".join(row.findtext("a:summary", "", ATOM).split()),
        authors=[Author(name=a.text) for a in row.findall("a:author/a:name", ATOM) if a.text],
        landing=[link],
        sources=[url],
        pdf_links=[PDFLink(url=f"https://arxiv.org/pdf/{identifier}", source="arXiv")],
    )


class Retrieval:
    def __init__(self, scholarly):
        self.web, self.settings = scholarly.web, scholarly.settings

    def catalog(self, operation="search_papers_by_query"):
        output = {}
        for name, source in SOURCES.items():
            if operation not in source.operations:
                continue
            health = (
                self.web.health.snapshot(urlsplit(source.url).hostname)
                if self.web.health
                else {"available": True}
            )
            if name == "tavily" and not provider(self.web, self.settings).available:
                health.update(available=False, status=ToolStatus.AUTH_REQUIRED)
            output[name] = {**health, "coverage": source.coverage}
        return output

    def credentials(self, name):
        secret = getattr(self.settings, name)
        return secret.get_secret_value().strip() if secret else ""

    def request(self, query, operation):
        q, n = query.query, query.limit
        source = query.source
        if source == "openalex":
            params = {"search": q, "per_page": n}
            if operation == "search_author_publications":
                params["filter"] = "author.id:" + query.author.rsplit("/", 1)[-1].upper()
            if key := self.credentials("openalex_api_key"):
                params["api_key"] = key
            return params, {}, ("results",), lambda row, _: open_alex_paper(row)
        if source == "semantic":
            key = self.credentials("semantic_scholar_api_key")
            return (
                {"query": q, "limit": n, "fields": S2_FIELDS},
                {"x-api-key": key} if key else {},
                ("data",),
                lambda row, _: semantic_paper(row),
            )
        if source == "crossref":
            params = {"query.bibliographic": q, "rows": n}
            if operation == "search_author_publications":
                params["query.author"] = query.author
            return (params, {}, ("message", "items"), lambda row, _: crossref_paper(row))
        if source == "dblp":
            return (
                {"q": (query.author + " " if query.author else "") + q, "h": n, "format": "json"},
                {},
                ("result", "hits", "hit"),
                dblp,
            )
        if source == "europe_pmc":
            return ({"query": q, "format": "json", "pageSize": n}, {}, ("resultList", "result"), pmc)
        if source == "arxiv":
            return {"search_query": 'all:"' + q.replace('"', "") + '"', "max_results": n}, {}, (), preprint
        raise ValueError(f"unsupported publication search source {source}")

    def search(
        self, source, query, limit=10, *, operation="search_papers_by_query", author="", cache_days=None
    ):
        try:
            parsed = Query(source=source, query=query, limit=limit, author=author)
            spec = SOURCES[parsed.source]
            if operation not in spec.operations:
                raise KeyError(operation)
        except (ValidationError, KeyError):
            return ToolResult(status=ToolStatus.INVALID_INPUT, source=str(source), query=str(query)[:240])
        if operation == "search_author_publications":
            valid = (
                bool(re.fullmatch(r"(?:https://openalex\.org/)?A\d+", parsed.author, re.I))
                if source == "openalex"
                else (source in {"crossref", "dblp"} and bool(parsed.author.strip()))
            )
            if not valid:
                return ToolResult(
                    status=ToolStatus.INVALID_INPUT,
                    source=source,
                    query=parsed.query,
                    failure_detail={"error": "missing supported author identifier or name"},
                )
        if source == "tavily":
            return provider(self.web, self.settings, search_cache_days=cache_days or 3).search(
                parsed.query, parsed.limit
            )
        params, headers, path, convert = self.request(parsed, operation)

        def rows(data):
            if source == "arxiv":
                try:
                    return atom_rows(data)
                except ET.ParseError as error:
                    raise ValueError("invalid Atom feed") from error
            value = json.loads(data)
            if source == "dblp" and isinstance(value, dict):
                hits = (value.get("result") or {}).get("hits") or {}
                if str(hits.get("@total")) == "0":
                    return []
            if source == "semantic" and isinstance(value, dict) and value.get("total") == 0:
                return []
            try:
                return pick(value, *path)
            except (KeyError, TypeError) as error:
                raise ValueError("missing results field") from error

        reply = self.web.get(
            spec.url, source, params=params, headers=headers, validate=rows, cache_days=cache_days
        )
        common = dict(
            source=source,
            query=parsed.query,
            coverage={
                "domain": spec.coverage,
                "limit": limit,
                "operation": operation,
                "author": parsed.author,
            },
            limitations=[
                "Search metadata is a lead. Citation and identity require independent verification."
            ],
        )
        if not reply:
            return ToolResult(
                **common,
                status=error_status(self.web.last_error),
                retry_after=self.web.last_retry_after,
                failure_detail={"error": self.web.last_error},
            )
        data = rows(reply.data)
        results, invalid = [], 0
        for item in data[:limit]:
            try:
                value = convert(item, reply.url)
                if isinstance(value, Paper):
                    if not value.title.strip():
                        raise ValueError("missing title")
                    value = value.model_dump(mode="json")
                elif not all(isinstance(value.get(k), str) and value[k].strip() for k in ("title", "url")):
                    raise ValueError("missing web result fields")
                results.append(value)
            except (ValueError, KeyError, AttributeError, TypeError):
                invalid += 1
        status = (
            (ToolStatus.PARTIAL if results else ToolStatus.PARSE_ERROR)
            if invalid
            else (ToolStatus.SUCCESS if results else ToolStatus.EMPTY)
        )
        return ToolResult(
            **common,
            status=status,
            results=results,
            failure_detail={"invalid_rows": invalid} if invalid else {},
            provenance=[
                dict(
                    url=reply.url,
                    sha256=reply.sha256,
                    snapshot=reply.file,
                    fetched_at=self.web.last_fetched_at,
                )
            ],
        )
