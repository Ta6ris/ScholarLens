from __future__ import annotations

import json
import re

import httpx
import pymupdf
from typer.testing import CliRunner

from citationscope.analysis import analyze, interpret
from citationscope.cli import app
from citationscope.discovery import discover, load_discovery, sample_citations
from citationscope.evidence_validator import validation
from citationscope.fulltext import pdf_blocks
from citationscope.locator import locate
from citationscope.http import Web, public_url
from citationscope.llm import Model
from citationscope.models import Author, Citation, Excerpt, Kind, Paper, Scope, Settings, Status, same_paper
from citationscope.reporting import export, statistics
from citationscope.scholarly import Scholarly
from citationscope.store import Store

TARGET = "Learning Robust Dialogue Representations"
CITING = "Experiments on Open Dialogue Systems"
TARGET_DOI = "10.1234/synthetic-target"
CITING_DOI = "10.1234/synthetic-citing"


def pdf(*lines: str) -> bytes:
    with pymupdf.open() as document:
        page = document.new_page()
        for y, line in enumerate(lines, 1):
            page.insert_text((56, y * 35), line, fontsize=10)
        return document.tobytes()


def paper_work(title: str, doi: str, author: str, identifier: str, year: int, count: int) -> dict:
    return {"id": f"https://openalex.org/{identifier}", "display_name": title, "doi": f"https://doi.org/{doi}",
            "publication_year": year, "publication_date": f"{year}-05-01", "cited_by_count": count,
            "authorships": [{"author": {"id": "https://openalex.org/A1" if author == "Kai Yu" else "https://openalex.org/A2",
                                        "display_name": author},
                             "institutions": [{"display_name": "Shanghai Jiao Tong University" if author == "Kai Yu"
                                              else "Example University"}]}]}


def test_normalization_dedup_and_credential_redaction():
    left = Paper(title="Meta-GUI: Towards Mobile Agents", year=2022, doi="10.12/accepted", authors=[Author(name="A. Lee")])
    right = Paper(title="META GUI – Towards Mobile Agents", year=2021, arxiv_id="2210.00001",
                  authors=[Author(name="Alice Lee")])
    assert same_paper(left, right)
    assert not same_paper(left, right.model_copy(update={"authors": [Author(name="Alice Young")]}))
    redacted = public_url("https://user:pass@api.example.test/a?api_key=sensitive&email=profile&rows=3")
    assert redacted == "https://api.example.test/a?rows=3"


def test_numeric_and_preprint_author_year():
    target = Paper(title=TARGET, year=2022, arxiv_id="2107.01234", authors=[Author(name="Kai Yu")])
    blocks, _ = pdf_blocks(pdf(
        CITING, "2 Related Work", "Prior systems [3, 6-9] operate on text.",
        "Yu et al. (2021) introduced an alternative dialogue task.", "References",
        "[7] Kai Yu. Dialogue representational preprint, 2021. arXiv:2107.01234.",
        "[8] John Smith. A different paper, 2021.",
    ))
    found, bibliography = locate(blocks, target)
    assert bibliography
    assert [item.anchor for item in found] == ["[3, 6-9]", "Yu et al. (2021)"]
    assert all(item.page == 1 and item.section == "2 Related Work" for item in found)


def test_homonym_in_bibliography_is_not_a_body_anchor():
    target = Paper(title=TARGET, year=2022, authors=[Author(name="Kai Yu")])
    blocks, _ = pdf_blocks(pdf(
        CITING, "Introduction", "Yu et al. (2022) proposed a system.", "References",
        "Kai Yu and Yi Li. 2022. Other Dialogue Research.", f"Kai Yu and Yu Li. 2022. {TARGET}.",
    ))
    found, bibliography = locate(blocks, target)
    assert bibliography and found == []


def test_author_year_suffix_and_table_comparison():
    target = Paper(title=TARGET, year=2025, arxiv_id="2401.01234", authors=[Author(name="Kai Yu")])
    blocks, _ = pdf_blocks(pdf(
        CITING, "Yu et al. (2025) published a different model.", "Table 9: Dialogue Benchmark",
        "Open Dialogue (Yu et al., 2024c) 1.25 | 2.14 | 3.3; B (Li et al., 2025) 1.2 | 1.1 | 0.8",
        "References", "Hang Yu, Jin Reader. A different model, 2025.",
        "Kai Yu, Hong Lee. An earlier title. arXiv:2401.01234, 2024c.",
    ))
    found, bibliography = locate(blocks, target)
    assert bibliography and len(found) == 1
    assert found[0].anchor == "Yu et al., 2024c)"
    assert found[0].table_comparison


def test_model_requires_verbatim_quote(tmp_path):
    store = Store(tmp_path, "mock")
    response = {"action": "review", "findings": [{"citation_function": "METHOD_ADOPTION", "span_id": "S-1",
                "evidence_span": "We explicitly adopted the algorithm [1].", "reasoning": "明确采用。",
                "target_contribution": "该算法", "citing_action": "采用算法",
                "evidence_location": {"page": 1, "section": "Introduction"},
                "confidence": .95, "ambiguity": False, "verification_status": "VERIFIED"}]}
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, json={
        "choices": [{"message": {"content": json.dumps(response)}}],
    }))
    settings = Settings(openai_api_key="fake", openai_model="fixture")
    classifier = Model(settings, store, 2, transport)
    edge = Citation(target=Paper(title=TARGET), paper=Paper(title=CITING), relations=["synthetic"])
    span = Excerpt(quote="Several related approaches exist [1].", context="", page=1, section="Introduction",
                   anchor="[1]", span_id="S-1")
    findings, source, _ = interpret([span], classifier, edge, False)
    assert (findings, source) == ([], "llm")
    assert interpret([span.model_copy(update={"quote": response["findings"][0]["evidence_span"]})], classifier, edge, False)[0]
    store.close()


def test_sampling_is_seeded_and_capped():
    target = Paper(title=TARGET, year=2020)
    pool = [(Paper(title=f"Article {i}", year=2024, cited_by_count=i), [str(i)]) for i in range(20)]
    scope = Scope(candidates_per_work=6)
    first = sample_citations(target, pool, scope)
    second = sample_citations(target, list(reversed(pool)), scope)
    assert len(first) == 6
    assert [item.evidence_id for item in first] == [item.evidence_id for item in second]


def test_mock_end_to_end_with_fallback_and_resume(tmp_path, monkeypatch):
    monkeypatch.setattr("citationscope.http.time.sleep", lambda _: None)
    settings = Settings(openai_api_key=None, openai_model="", scholarly_email="unit@example.test")
    scope = Scope(homepage="https://fixture.test/scholar", representatives=1, candidates_per_work=1, fulltext_limit=1)
    store = Store(tmp_path / "data", "mock-test")
    store.put("manifest", {"scope": scope.model_dump(mode="json"), "run_id": store.run})
    target = paper_work(TARGET, TARGET_DOI, "Kai Yu", "W1", 2020, 100)
    citing = paper_work(CITING, CITING_DOI, "Alice Reader", "W2", 2024, 20)
    citing["locations"] = [{"is_oa": True, "pdf_url": "https://fixture.test/broken.pdf"}]
    bio = (
        "<h1>Kai Yu</h1><h3>Selected Publications</h3><h4>Dialogue</h4>"
        f"<ul><li><b>{TARGET}</b><br>Kai Yu<br>ACL 2020</li></ul>"
    )
    author_a = {"id": "https://openalex.org/A1", "display_name": "Kai Yu",
                "last_known_institutions": [{"display_name": "Shanghai Jiao Tong University"}]}
    author_b = {"id": "https://openalex.org/A2", "display_name": "Alice Reader",
                "last_known_institutions": [{"display_name": "Example University"}]}
    fixture = pdf(CITING, "3 Experiments", "We use the method proposed in [7] to train our system.",
                  "References", f"[7] Kai Yu. {TARGET}. 2020.")

    def handler(request: httpx.Request) -> httpx.Response:
        url = request.url
        if url.path == "/scholar":
            return httpx.Response(200, text=bio)
        if url.host == "api.openalex.org" and url.path == "/authors":
            return httpx.Response(200, json={"results": [author_b if "filter" in url.params else author_a]})
        if url.host == "api.openalex.org" and url.path == "/works":
            return httpx.Response(200, json={"results": [citing if url.params.get("filter", "").startswith("cites:") else target]})
        if url.host == "api.unpaywall.org":
            return httpx.Response(200, json={"oa_locations": [{"url_for_pdf": "https://fixture.test/open.pdf"}]})
        if url.path == "/open.pdf":
            return httpx.Response(200, content=fixture)
        if url.host == "api.semanticscholar.org":
            return httpx.Response(429)
        return httpx.Response(404)

    web = Web(store, 50, transport=httpx.MockTransport(handler))
    scholarly = Scholarly(web, settings)
    model = Model(settings, store, 1)
    discover(store, scholarly, model, scope)
    analyze(store, scholarly, model, scope)
    reps, _, candidates = load_discovery(store)
    evidence, identities = store.read_evidence()
    record = evidence[candidates[0].evidence_id]
    assert reps[0].paper.title == TARGET
    assert record.status == Status.VERIFIED and record.kind == Kind.ADOPTION
    assert record.document.source == "Unpaywall OA"
    assert identities[0].status == Status.VERIFIED
    assert any(item["trigger"] == "pdf_missing" for item in store.events("decision"))
    before = web.calls
    analyze(store, scholarly, model, scope)
    assert web.calls == before
    output = tmp_path / "outputs"
    export(store, output)
    assert json.loads((output / "validation.json").read_text(encoding="utf-8"))["valid"]
    assert statistics(store)["substantive"] == 1
    assert re.search(rf'id="{record.evidence_id}"', (output / "report.html").read_text(encoding="utf-8"))
    assert f'href="#{record.evidence_id}"' in (output / "explore.html").read_text(encoding="utf-8")
    damaged = record.model_copy(update={"excerpts": [record.excerpts[0].model_copy(update={"page": 800})]})
    invalid = validation(store, {record.evidence_id: damaged}, (output / "report.md").read_text(encoding="utf-8"),
                         {**statistics(store), "body_located": 123})
    assert not invalid["valid"]
    assert any("页码" in item for item in invalid["errors"])
    assert any("统计" in item for item in invalid["errors"])
    assert "unit@example.test" not in (output / "raw_sources.jsonl").read_text(encoding="utf-8")
    web.client.close()
    store.close()


def test_cli_commands_present():
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert all(name in result.stdout for name in ("run", "discover", "analyze", "report", "stats"))


def test_pdf_download_budget_rejects_large_documents(tmp_path):
    store = Store(tmp_path, "mock-pdf-budget")
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, content=b"%PDF-1.6",
                                                                     headers={"Content-Length": "34967666"}))
    web = Web(store, 1, transport=transport)
    assert web.get("https://fixture.test/big.pdf", "fixture", pdf=True) is None
    assert web.last_error == "body_size_limit"
    assert len(store.events("http")) == 1
    web.client.close()
    store.close()


def test_configured_model_failure_keeps_semantics_unverified(tmp_path):
    store = Store(tmp_path, "mock-invalid-key")
    model = Model(Settings(openai_api_key="fake", openai_model="synthetic"), store, 3,
                  httpx.MockTransport(lambda _request: httpx.Response(401)))
    edge = Citation(target=Paper(title=TARGET), paper=Paper(title=CITING), relations=["synthetic"])
    quote = "We explicitly adopted the algorithm [1]."
    span = Excerpt(quote=quote, context=quote, page=1, section="Methods", anchor="[1]", span_id="S-1")
    assert interpret([span], model, edge, False)[0:2] == ([], "llm")
    assert interpret([span], model, edge, True)[0:2] == ([], "llm")
    assert model.calls == 1
    store.close()
