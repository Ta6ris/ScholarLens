"""Shared budgets, evidence matching and records for ecosystem collection."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel, Field, model_validator

from .ecosystem import PROJECTS
from .http import SECRET_PARAMS
from .store import timestamp


class ImpactConfig(BaseModel, extra="forbid"):
    enabled: bool = False
    fork_list: int = Field(30, ge=1, le=100)
    fork_depth: int = Field(5, ge=1, le=30)
    issue_list: int = Field(50, ge=1, le=100)
    issue_depth: int = Field(5, ge=1, le=30)
    issue_comments: int = Field(5, ge=1, le=30)
    hf_search: int = Field(30, ge=1, le=100)
    hf_cards: int = Field(10, ge=1, le=50)
    hf_base_models: int = Field(3, ge=1, le=10)
    web_queries: int = Field(4, ge=1, le=4)
    web_results: int = Field(5, ge=1, le=20)
    web_pages: int = Field(8, ge=1, le=20)
    github_cache_days: int = Field(3, ge=1, le=30)
    hf_cache_days: int = Field(7, ge=1, le=30)
    search_cache_days: int = Field(3, ge=1, le=30)
    page_cache_days: int = Field(7, ge=1, le=30)
    http_budget: int = Field(900, ge=1, le=5000)
    llm_budget: int = Field(120, ge=0, le=500)
    project_aliases: dict[str, list[str]] = Field(default_factory=dict)


class ImpactEvidence(BaseModel):
    case_id: str
    impact_type: str
    title: str
    publisher: str | None = None
    publisher_type: str | None = None
    source_url: str
    evidence_url: str | None = None
    evidence_text: str = ""
    description: str = ""
    metrics: dict = Field(default_factory=dict)
    details: dict = Field(default_factory=dict)
    confidence: Literal["high", "medium", "low"] = "low"
    verification_status: Literal["verified", "candidate", "rejected"] = "candidate"
    discovery_method: str
    published_at: str | None = None
    collected_at: str
    evidence_snapshot: str | None = None
    evidence_sha256: str | None = None

    @model_validator(mode="after")
    def verify_provenance(self):
        if not canonical_url(self.source_url):
            raise ValueError("public source URL required")
        if self.verification_status == "verified" and not (
            self.evidence_text.strip()
            and self.evidence_url
            and canonical_url(self.evidence_url)
            and self.evidence_snapshot
            and self.evidence_sha256
        ):
            raise ValueError("verified case requires original evidence and snapshot")
        return self


class EcosystemImpactCase(ImpactEvidence):
    target_work: str
    target_work_id: str
    source_type: Literal["github_fork", "github_issue", "huggingface_model", "web_article"]


def canonical_url(url):
    if not isinstance(url, str):
        return ""
    try:
        parts = urlsplit(url.strip())
        port = parts.port
    except ValueError:
        return ""
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or any(char.isspace() for char in parts.netloc)
    ):
        return ""
    host = parts.hostname.lower()
    host = f"[{host}]" if ":" in host else host
    if port and port != (443 if parts.scheme == "https" else 80):
        host += f":{port}"
    params = sorted(
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() not in SECRET_PARAMS | {"fbclid", "gclid"} and not key.lower().startswith("utm_")
    )
    return urlunsplit((parts.scheme, host, parts.path.rstrip("/") or "/", urlencode(params), ""))


def slug(value):
    return (
        value
        if isinstance(value, str)
        and re.fullmatch(r"[\w.-]+/[\w.-]+", value, re.ASCII)
        and all(part not in {".", ".."} for part in value.split("/"))
        else ""
    )


def project_names(config, paper, assets):
    mapped = PROJECTS.get(paper.arxiv_id, ("", ""))[1]
    names = [*config.project_aliases.get(paper.key, []), *config.project_aliases.get(paper.title, []), mapped]
    names.extend(asset["name"].split("/")[-1] for asset in assets if asset["platform"] == "GitHub")
    names.append(paper.title.split(":")[0])
    return list(dict.fromkeys(re.sub(r'["\r\n]+', " ", n).strip()[:160] for n in names if n.strip()))


def items(value):
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def as_dict(value):
    return value if isinstance(value, dict) else {}


def exact_excerpt(proposed, text):
    """Match whitespace-normalized text and return the passage as archived."""
    if not isinstance(proposed, str) or not 12 <= len(proposed.strip()) <= 800:
        return ""
    pattern = r"\s+".join(map(re.escape, proposed.split()))
    found = re.search(pattern, text, re.IGNORECASE)
    return found.group() if found else ""


class Collector:
    def __init__(self, web, model, settings, config):
        self.web, self.model, self.settings, self.config = web, model, settings, config
        self.errors = []
        self.stats = {}

    def count(self, name, n=1):
        self.stats[name] = self.stats.get(name, 0) + n

    def error(self, url, reason):
        self.errors.append({"url": canonical_url(url) or None, "reason": str(reason)})

    def get(self, url, source, *, structured=False, **kwargs):
        fetch = self.web.json if structured else self.web.get
        reply = fetch(url, source, **kwargs)
        if reply is None:
            self.error(url, self.web.last_error or "empty_response")
        return reply

    def github(self, path, *, params=None, readme=False, snapshot=False):
        return self.github_api("repos/" + path, params=params, readme=readme, snapshot=snapshot)

    def github_api(self, path, *, params=None, readme=False, snapshot=False):
        headers = {"Accept": "application/vnd.github.raw+json" if readme else "application/vnd.github+json"}
        if self.settings.github_token:
            headers["Authorization"] = "Bearer " + self.settings.github_token.get_secret_value()
        url = "https://api.github.com/" + path
        options = dict(headers=headers, params=params, cache_days=self.config.github_cache_days)
        if snapshot:
            return self.snapshot(url, "GitHub", validate=json.loads, **options)
        return self.get(url, "GitHub", structured=not readme, **options)

    def hf(self, path, *, params=None, card=False):
        token = self.settings.hf_token
        headers = {"Authorization": "Bearer " + token.get_secret_value()} if token else {}
        return self.get(
            "https://huggingface.co/" + path,
            "Hugging Face",
            structured=not card,
            headers=headers,
            params=params,
            redirects=False,
            cache_days=self.config.hf_cache_days,
        )

    def classify(self, kind, url, allowed, documents, *, prompt="ecosystem_impact", **context):
        if not self.settings.llm_enabled or not self.config.llm_budget:
            return None
        reply = self.model.ask(
            prompt,
            dict(
                source_type=kind,
                allowed=sorted(allowed),
                documents=[{"id": key, "text": value} for key, value in documents.items()],
                **context,
            ),
        )
        reply = as_dict(reply)
        category, doc_id = reply.get("impact_type"), reply.get("document_id")
        if (
            isinstance(doc_id, str)
            and isinstance(category, str)
            and category in allowed
            and doc_id in documents
        ):
            if quote := exact_excerpt(reply.get("evidence_text"), documents[doc_id]):
                return reply, doc_id, quote
        self.error(url, "model_output_or_quote_invalid")
        return None

    def case(self, paper, source_type, source_url, discovery_method, *, evidence=None, **fields):
        identity = f"{paper.key}\n{source_type}\n{canonical_url(source_url)}"
        return EcosystemImpactCase(
            case_id="EI-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            target_work=paper.title,
            target_work_id=paper.key,
            source_type=source_type,
            source_url=source_url,
            discovery_method=discovery_method,
            collected_at=evidence[1] if evidence else timestamp(),
            evidence_snapshot=evidence[0].file if evidence else None,
            evidence_sha256=evidence[0].sha256 if evidence else None,
            **fields,
        )

    def snapshot(self, url, source, **kwargs):
        page = self.get(url, source, **kwargs)
        return (page, self.web.last_fetched_at) if page else None
