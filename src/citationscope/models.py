from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from enum import StrEnum
from typing import Literal
from urllib.parse import unquote

from pydantic import BaseModel, Field, HttpUrl, SecretStr, model_serializer, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Status(StrEnum):
    VERIFIED = "VERIFIED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    UNVERIFIABLE = "UNVERIFIABLE"


class Kind(StrEnum):
    ADOPTION = "方法采用"
    EXTENSION = "方法扩展"
    PRAISE = "明确正面评价"
    RESOURCE = "数据集复用"
    BASELINE = "基线比较"
    NEGATIVE = "负面引用"
    BACKGROUND = "背景引用"
    UNKNOWN = "无法判断"
    VALIDATION = "性能验证"

    @property
    def function(self) -> str:
        return {
            Kind.ADOPTION: "METHOD_ADOPTION", Kind.EXTENSION: "METHOD_EXTENSION",
            Kind.VALIDATION: "PERFORMANCE_VALIDATION", Kind.BASELINE: "BENCHMARK_COMPARISON",
            Kind.RESOURCE: "DATASET_REUSE", Kind.PRAISE: "POSITIVE_EVALUATION",
            Kind.NEGATIVE: "NEGATIVE_CITATION", Kind.BACKGROUND: "BACKGROUND_MENTION",
            Kind.UNKNOWN: "UNKNOWN",
        }[self]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    openai_api_key: SecretStr | None = None
    openai_base_url: HttpUrl = HttpUrl("https://api.openai.com/v1")
    openai_model: str = ""
    openai_requests_per_minute: int = Field(default=0, ge=0, le=600)
    openalex_api_key: SecretStr | None = None
    semantic_scholar_api_key: SecretStr | None = None
    scholarly_email: str = ""
    model_timeout: int = Field(default=120, ge=5, le=300)
    model_retries: int = Field(default=2, ge=0, le=5)
    research_level: int = Field(default=0, ge=0, le=5)
    research_steps: int = Field(default=9, ge=2, le=24)
    disable_thinking: bool = False
    harness_version: Literal["legacy", "V0", "V1", "V2", "V3", "V4", "V5", "V6", "V6.1", "V6.2", "V6.3", "V6.4", "V6.5", "V6.6", "V6.7", "V6.8", "V9.0", "V9.1", "V9.2", "V9.3", "V9.4", "V9.5", "V9.6", "V9.7","V9.8"] = "legacy"
    harness_disable: set[Literal["retrieval", "progress", "claims", "people", "entities"]] = Field(default_factory=set)
    citation_graph_limit: int = Field(default=50, ge=1, le=200)
    research_workers: int = Field(default=1, ge=1, le=8)
    openalex_requests_per_minute: int = Field(default=60, ge=1, le=600)
    source_wait_seconds: float = Field(default=5, ge=0, le=30)
    web_search_provider: Literal["tavily"] = "tavily"
    tavily_api_key: SecretStr | None = None
    github_token: SecretStr | None = None
    hf_token: SecretStr | None = None

    @model_validator(mode="after")
    def versioned_level(self) -> Settings:
        if self.harness_version != "legacy":
            self.research_level = 5
        return self

    def mechanism(self, name: str) -> bool:
        if self.harness_version in {"V6","V6.1", "V6.2", "V6.3", "V6.4", "V6.5", "V6.6", "V6.7", "V6.8", "V9.0", "V9.1", "V9.2", "V9.3", "V9.4", "V9.5", "V9.6", "V9.7","V9.8"}:
            return name in {"retrieval", "progress", "people", "entities"} and name not in self.harness_disable
        versions = {"retrieval": 1, "progress": 2, "claims": 3, "people": 4, "entities": 5}
        return (self.harness_version != "legacy" and int(self.harness_version[1:]) >= versions[name]
                and name not in self.harness_disable)

    @property
    def llm_enabled(self) -> bool:
        key = self.openai_api_key.get_secret_value().strip() if self.openai_api_key else ""
        return bool(key and key.isascii() and not any(ch.isspace() for ch in key) and self.openai_model)


class Scope(BaseModel):
    scholar: str = Field(default="Kai Yu", min_length=1)
    scholar_zh: str = "俞凯"
    institution: str = "Shanghai Jiao Tong University"
    institution_zh: str = "上海交通大学"
    homepage: HttpUrl | None = HttpUrl("https://x-lance.sjtu.edu.cn/~kaiyu/")
    orcid: str = ""
    from_year: int = Field(default=2005, ge=1800, le=2100)
    to_year: int = Field(default_factory=lambda: date.today().year, ge=1800, le=2100)
    focus: str = ""
    representatives: int = Field(default=3, ge=1, le=10)
    candidates_per_work: int = Field(default=15, ge=1, le=100)
    all_candidates: bool = False
    fulltext_limit: int = Field(default=20, ge=1, le=1000)
    pilot_works: int = Field(default=0, ge=0, le=20)
    pilot_size: int = Field(default=4, ge=1, le=8)
    http_budget: int = Field(default=380, ge=1, le=5000)
    llm_budget: int = Field(default=45, ge=0, le=5000)
    metadata_pool: int = Field(default=35, ge=3, le=250)
    author_followups: int = Field(default=18, ge=0, le=50)
    seed: int = 42
    directions: list[str] = Field(default_factory=list)
    representative_titles: list[str] = Field(default_factory=list)
    representative_overrides: dict[str, str] = Field(default_factory=dict)
    representative_exclusions: list[str] = Field(default_factory=list)
    research_sources: str = ""
    ecosystem_impact: dict | None = None
    scholar_impact: dict | None = None

    @model_validator(mode="after")
    def ordered_years(self) -> Scope:
        if self.from_year > self.to_year:
            raise ValueError("from_year must not exceed to_year")
        return self


class Author(BaseModel):
    name: str
    affiliations: list[str] = Field(default_factory=list)
    orcid: str = ""
    openalex_id: str = ""
    semantic_id: str = ""


class PDFLink(BaseModel):
    url: str
    source: str


class Paper(BaseModel):
    title: str
    year: int | None = None
    published: str = ""
    doi: str = ""
    openalex_id: str = ""
    semantic_id: str = ""
    arxiv_id: str = ""
    authors: list[Author] = Field(default_factory=list)
    cited_by_count: int | None = None
    count_source: str = ""
    venue: str = ""
    landing: list[str] = Field(default_factory=list)
    pdf_links: list[PDFLink] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    topic: str = ""
    citation_history: dict[int, int] = Field(default_factory=dict)
    citation_percentile: float | None = None
    fwci: float | None = None
    work_type: str = ""
    metrics_retrieved_at: str = ""
    abstract: str = ""
    entity_key: str = ""

    @model_serializer(mode="wrap")
    def serialize_entity_key(self, handler):
        output = handler(self)
        if not self.entity_key:
            output.pop("entity_key", None)
        return output

    @property
    def key(self) -> str:
        return self.entity_key or self.doi or self.arxiv_id or normalized(self.title)


class Representative(BaseModel):
    paper: Paper
    reason: str
    attribution: str
    contribution: str = ""
    contribution_source: str = ""
    selection_basis: dict = Field(default_factory=dict)


class Citation(BaseModel):
    target: Paper
    paper: Paper
    relations: list[str]
    sample_reason: str = ""
    author_overlap: str = ""

    @property
    def evidence_id(self) -> str:
        pair = f"{self.target.key}\n{self.paper.key}"
        return "E-" + hashlib.sha256(pair.encode()).hexdigest()[:12]

    @property
    def active_lead(self) -> bool:
        return self.relations == ["research_search_unverified"]


class Excerpt(BaseModel):
    quote: str
    context: str
    page: int = Field(ge=1)
    section: str
    anchor: str
    span_id: str = ""
    block: int = 0
    table_comparison: bool = False
    location: str = "body"
    end_page: int | None = None
    blocks: list[int] = Field(default_factory=list)
    marker_grouped: bool = False
    reference_id: str = ""
    table_caption: str = ""
    probe_source: str = ""


class Document(BaseModel):
    source: str
    url: str
    sha256: str
    file: str


class Finding(BaseModel):
    label: Kind
    span_id: str
    quote: str = Field(min_length=12, max_length=950)
    reason: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)
    source: str = ""
    target_contribution: str = ""
    citing_action: str = ""
    limitations: str = ""

    @property
    def finding_id(self) -> str:
        digest = hashlib.sha256(f"{self.span_id}\n{self.label.function}\n{self.quote}".encode()).hexdigest()[:12]
        return f"F-{digest}"


class ReferenceMatch(BaseModel):
    reference_id: str
    method: str
    text: str
    page: int
    number: int | None = None
    author_key: str = ""
    year_key: str = ""


class Evidence(BaseModel):
    evidence_id: str
    target: Paper
    citing: Paper
    relations: list[str]
    document: Document | None = None
    excerpts: list[Excerpt] = Field(default_factory=list)
    kind: Kind = Kind.UNKNOWN
    status: Status
    reason: str
    confidence: float = Field(default=0, ge=0, le=1)
    classifier: str = ""
    labels: list[Kind] = Field(default_factory=list)
    support: dict[Kind, list[str]] = Field(default_factory=dict)
    findings: list[Finding] = Field(default_factory=list)
    reference: ReferenceMatch | None = None
    stage: str = ""
    author_overlap: str = ""


class EvidenceType(StrEnum):
    DISTINGUISHED = "DISTINGUISHED_CITER_POSITIVE"
    SUBSTANTIVE = "SUBSTANTIVE_POSITIVE_IMPACT"


class HighValueEvidence(BaseModel):
    author_overlap: str = ""
    case_id: str
    evidence_id: str
    target_paper_id: str
    citing_paper_id: str
    evidence_type: EvidenceType
    impact_types: list[str]
    important_person_ids: list[str] = Field(default_factory=list)
    important_team_ids: list[str] = Field(default_factory=list)
    identity_evidence_ids: list[str] = Field(default_factory=list)
    supporting_finding_ids: list[str]
    span_id: str
    evidence_span: str
    context: str
    page: int
    section: str
    pdf_sha256: str
    source_url: str
    citation_marker: str
    attribution_scope: str
    target_contribution: str
    citing_action: str
    attribution_reason: str
    confidence: float
    verification_status: Status
    limitations: list[str]


class Decision(BaseModel):
    trigger: str
    observation: str
    action: str
    tool: str
    result: str
    decision: str
    evidence_ids: list[str] = Field(default_factory=list)


class Identity(BaseModel):
    evidence_id: str
    author: str
    publication_affiliations: list[str] = Field(default_factory=list)
    independent_affiliations: list[str] = Field(default_factory=list)
    public_roles: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    status: Status
    reason: str
    person_id: str = ""
    identifiers: dict[str, str] = Field(default_factory=dict)
    author_position: int | None = None
    distinctions: list[dict] = Field(default_factory=list)


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    return " ".join(re.findall(r"[^\W_]+", value))


def canonical_doi(value: str | None) -> str:
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", unquote(value or "").strip(),
                  flags=re.I).lower()


def title_matches(left: str, right: str) -> bool:
    a, b = normalized(left), normalized(right)
    if a == b:
        return bool(a)
    short, long = sorted((a, b), key=len)
    return len(short.split()) >= 6 and long.startswith(short + " ") and len(short) >= .80 * len(long)


def same_paper(left: Paper, right: Paper) -> bool:
    for value in ("doi", "arxiv_id", "openalex_id", "semantic_id"):
        first, second = getattr(left, value), getattr(right, value)
        if first and first == second:
            return True
    if left.doi and right.doi and not any(doi.startswith("10.48550/") for doi in (left.doi, right.doi)):
        return False
    if not title_matches(left.title, right.title):
        # A homepage may omit a short project acronym before the subtitle.
        long, short = sorted((left.title, right.title), key=len, reverse=True)
        prefix, sep, body = long.partition(":")
        if not (sep and re.fullmatch(r"[A-Za-z0-9-]{2,16}", prefix.strip())
                and len(normalized(body).split()) >= 5 and normalized(body) == normalized(short)
                and left.year and left.year == right.year and left.authors and right.authors
                and normalized(left.authors[0].name)
                and normalized(left.authors[0].name) == normalized(right.authors[0].name)):
            return False
    if left.year and right.year and abs(left.year - right.year) > 3:
        return False
    first = {normalized(author.name).split()[-1] for author in left.authors if normalized(author.name)}
    second = {normalized(author.name).split()[-1] for author in right.authors if normalized(author.name)}
    return not first or not second or bool(first & second)


def merge_papers(left: Paper, right: Paper) -> Paper:
    authors = left.authors or right.authors
    if left.authors and right.authors:
        other = {normalized(author.name): author for author in right.authors}
        authors = []
        for author in left.authors:
            match = other.get(normalized(author.name))
            if match:
                author = author.model_copy(update={
                    "affiliations": list(dict.fromkeys(author.affiliations + match.affiliations)),
                    "orcid": author.orcid or match.orcid,
                    "openalex_id": author.openalex_id or match.openalex_id,
                    "semantic_id": author.semantic_id or match.semantic_id,
                })
            authors.append(author)
    values = {
        field: getattr(left, field) or getattr(right, field)
        for field in ("year", "published", "doi", "openalex_id", "semantic_id", "arxiv_id", "venue", "topic")
    }
    if values["doi"].startswith("10.48550/") and right.doi and not right.doi.startswith("10.48550/"):
        values["doi"] = right.doi
        values["year"] = right.year or left.year
    count = left if left.cited_by_count is not None else right
    return left.model_copy(update={
        **values,
        "authors": authors,
        "cited_by_count": count.cited_by_count,
        "count_source": count.count_source,
        "metrics_retrieved_at": count.metrics_retrieved_at,
        "abstract": left.abstract or right.abstract,
        "citation_history": left.citation_history or right.citation_history,
        "citation_percentile": left.citation_percentile if left.citation_percentile is not None else right.citation_percentile,
        "fwci": left.fwci if left.fwci is not None else right.fwci,
        "work_type": left.work_type or right.work_type,
        "landing": list(dict.fromkeys(left.landing + right.landing)),
        "sources": list(dict.fromkeys(left.sources + right.sources)),
        "pdf_links": list({link.url: link for link in reversed(left.pdf_links + right.pdf_links)}.values()),
    })
