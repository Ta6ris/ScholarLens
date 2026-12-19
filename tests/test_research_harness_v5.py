import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import httpx
import pymupdf
import pytest

from citationscope.active_search import expand
from citationscope.analysis import analyze, inspect
from citationscope.claims import validate
from citationscope.entities import independence, reconcile, work_binding
from citationscope.fulltext import pdf_blocks
from citationscope.http import Web
from citationscope.llm import Model
from citationscope.locator import Location, locate_detail
from citationscope.models import Author, Citation, Document, Evidence, Kind, Paper, Scope, Settings, Status
from citationscope.person_research import verify_title
from citationscope.research_experiments import FixedPair, LabInput
from citationscope.research_runtime import investigate
from citationscope.research_state import DocumentIndex, ResearchState
from citationscope.retrieval import Retrieval
from citationscope.scholarly import Scholarly
from citationscope.source_health import ToolStatus
from citationscope.store import Store

TARGET = Paper(title="A Stable Template for Sparse Graph Reasoning", year=2020,
               doi="10.1234/target", authors=[Author(name="Alice Baker", orcid="1111")])
CITING = Paper(title="A New Graph Inference Framework", year=2023, doi="10.1234/citing",
               authors=[Author(name="Evan Fox", orcid="2222")])
EDGE = Citation(target=TARGET, paper=CITING, relations=["fixture"])
METHOD = "We adopt the sparse graph algorithm [4] and replace its encoder with a gated module."
COMPARE = "We compare with Baker's original algorithm [4] in our experiments."
NEGATIVE = "The original algorithm [4] is unreliable on disconnected graphs."
CLUE = "We trained the original sparse graph baseline ourselves using the same data."


def fixture_pdf(title=CITING.title, *, heading=True):
    doc = pymupdf.open()
    page = doc.new_page()
    rows = [(60, title), (110, "Methods"), (133, METHOD), (175, "Experiments"), (195, COMPARE),
            (218, CLUE), (258, "Discussion"), (278, NEGATIVE)]
    if heading:
        rows.append((330, "References"))
    rows.append((350, "[4] Alice Baker. 2020. " + TARGET.title + ". doi:" + TARGET.doi))
    for y, content in rows:
        page.insert_text((50, y), content, fontsize=10)
    return doc.tobytes()


def archived(store, data=None):
    data = data or fixture_pdf()
    digest, path = store.blob(data)
    return Document(source="fixture", url="https://example.edu/paper.pdf", sha256=digest, file=path.as_posix()), pdf_blocks(data)[0]


def settings(version="V5", **kw):
    return Settings(_env_file=None, harness_version=version, openai_api_key="fixture-key", openai_model="fixture",
                    research_steps=8, model_retries=0, **kw)


def scripted(store, fn):
    return SimpleNamespace(store=store, settings=settings(), ask=fn, calls=0, budget=40)


def proposal(anchor, **updates):
    return {"kind": "METHOD_ADOPTION", "actor": "current", "object": "method", "role": "backbone",
            "sentiment": "neutral", "attribution_scope": "unique", "action": "Adopts the sparse graph algorithm",
            "contribution": "Original sparse graph algorithm", "reason": "Current-paper first person usage",
            "alternative": "Possible comparison without implementation", "supporting_evidence_ids": [anchor],
            "anchor_id": anchor, **updates}


def reviewer(payload):
    if payload["completeness"]:
        return {"verdict": "ACCEPT"}
    return {"claim_reviews": [{"claim_id": c["claim_id"], "verdict": "accept", "actor": c["actor"],
             "attribution_scope": c["attribution_scope"], "beneficiary": c["beneficiary"],
             "evidence_id": c["supporting_evidence_ids"][-1], "proof": c["evidence_fragments"][-1]["text"][:250]}
            for c in payload["claims"]]}


def test_rate_limit_alternative_and_unconfirmed_lead(tmp_path):
    store = Store(tmp_path, "first")
    calls = []

    def transport(request):
        calls.append(request.url.host)
        if request.url.host == "api.openalex.org":
            return httpx.Response(429, headers={"Retry-After": "60"})
        return httpx.Response(200, json={"result": {"hits": {"hit": [{"info": {"title": CITING.title,
                             "year": "2023", "doi": CITING.doi}}]}}})

    def ask(_, data):
        if not data["observations"]:
            return {"action": "search", "source": "openalex", "query": "sparse graph dependent work"}
        assert "openalex" not in data["available_sources"]
        if len(data["observations"]) == 1:
            return {"action": "search", "source": "dblp", "query": "graph inference"}
        return {"action": "select", "indices": [0], "reason": "Relevant method"}

    web = Web(store, 5, transport=httpx.MockTransport(transport), health_rpm=60)
    model = scripted(store, ask)
    scholarly = Scholarly(web, model.settings)
    result = expand(model, scholarly, Scope(), TARGET, dict(sample=[], pool=[], source_counts={}))
    assert calls == ["api.openalex.org", "dblp.org"]
    assert result["sample"][0]["relations"] == ["research_search_unverified"]
    assert not result["citation_graph_candidates"]
    assert result["research_queries"][0]["ready_at"]
    other = Store(tmp_path, "second")
    shared = Web(other, 5, transport=httpx.MockTransport(transport), health_rpm=60)
    assert Retrieval(Scholarly(shared, model.settings)).search("openalex", "other query").status == ToolStatus.RATE_LIMITED
    assert len(calls) == 2
    shared.client.close()
    other.close()
    web.client.close()
    store.close()


@pytest.mark.parametrize(("status", "body", "expected"), [
    (200, '{"message":{"items":[]}}', ToolStatus.EMPTY),
    (200, '{"unexpected":[]}', ToolStatus.PARSE_ERROR),
    (403, '{}', ToolStatus.ACCESS_DENIED),
    (401, '{}', ToolStatus.AUTH_REQUIRED),
    (400, '{}', ToolStatus.INVALID_INPUT),
    (200, '{"message":{"items":[{"title":["Sparse graph method"]},{}]}}', ToolStatus.PARTIAL),
])
def test_source_outcomes(tmp_path, status, body, expected):
    store = Store(tmp_path, "response")
    web = Web(store, 3, transport=httpx.MockTransport(lambda _: httpx.Response(status, text=body)), health_rpm=60)
    result = Retrieval(Scholarly(web, settings())).search("crossref", "graph method")
    assert result.status == expected
    web.client.close()
    store.close()


def test_expired_query_retried_with_distinct_provenance(tmp_path):
    store = Store(tmp_path, "resume")
    key = "retrieval:" + TARGET.key
    store.put(key, {"finished": True, "leads": [], "selected": [], "queries": [
        {"source": "openalex", "query": "graph inference", "question": "reuse", "ready_at": 0,
         "observations": [{"status": "RATE_LIMITED"}]}]})
    web = Web(store, 4, transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"results": []})), health_rpm=60)
    model = scripted(store, lambda *_: {"action": "stop", "reason": "No suitable lead"})
    cohort = expand(model, Scholarly(web, model.settings), Scope(), TARGET, dict(sample=[], pool=[], source_counts={}))
    assert [o["status"] for o in cohort["research_queries"][0]["observations"]] == ["RATE_LIMITED", "EMPTY"]
    assert store.events("retrieval_query")[0]["retry"]
    web.client.close()
    store.close()


def test_citation_graph_can_fill_a_live_gap_from_verified_raw_cache(tmp_path):
    store = Store(tmp_path, "large")
    target = TARGET.model_copy(update={"openalex_id": "https://openalex.org/W1234"})
    cached_url = ("https://api.openalex.org/works?filter=cites%3AW1234%2Cfrom_publication_date%3A2020-01-01"
                  "%2Cto_publication_date%3A2026-12-31&sort=cited_by_count%3Adesc&page=1&per_page=50")
    raw = {"results": [{"id": "https://openalex.org/W5678", "display_name": "A Valid Follow-up Work",
                       "publication_year": 2024}]}
    digest, relative = store.blob(json.dumps(raw).encode())
    with store.db:
        store.db.execute("INSERT INTO cache VALUES (?, ?, ?, ?)", ("archived", relative.as_posix(), cached_url, "2026-12-13"))
    web = Web(store, 5, transport=httpx.MockTransport(lambda _: httpx.Response(429)), health_rpm=60)
    scholarly = Scholarly(web, settings())
    papers, counts = scholarly.citations(target, Scope(candidates_per_work=1))
    assert counts["OpenAlex cached metadata supplement"] == 1
    assert papers[0][0].openalex_id.endswith("/W5678") and cached_url in papers[0][1][0]
    assert store.events("citation_graph_snapshot")[0]["sha256"] == digest
    assert Scope(fulltext_limit=350).fulltext_limit == 350
    web.client.close()
    store.close()


def test_all_candidates_keeps_graph_rows_alongside_active_leads(tmp_path):
    from citationscope.discovery import sample_citations

    store = Store(tmp_path, "all-candidates")
    web = Web(store, 2, cache_only=True, health_rpm=60)
    model = scripted(store, lambda *_: {"action": "select", "indices": [0], "reason": "A different technical lead"})
    graph_rows = [(CITING.model_copy(update={"title": f"Graph study {i}", "doi": f"10.1234/graph-{i}"}), ["graph"])
                  for i in range(4)]
    scope = Scope(candidates_per_work=2, all_candidates=True)
    sample = sample_citations(TARGET, graph_rows, scope)
    lead = CITING.model_copy(update={"title": "Additional independently retrieved study"})
    store.put("retrieval:" + TARGET.key, {"queries": [], "leads": [{"paper": lead.model_dump(), "index": 0,
              "paths": [{"source": "crossref"}]}], "selected": [], "finished": False})
    cohort = {"sample": [row.model_dump() for row in sample],
              "pool": [{"paper": p.model_dump(), "relations": paths} for p, paths in graph_rows], "source_counts": {}}
    result = expand(model, Scholarly(web, model.settings), scope, TARGET, cohort)
    rows = [Citation.model_validate(row) for row in result["sample"]]
    assert len(rows) == 5 and sum(row.active_lead for row in rows) == 1
    assert {row.paper.doi for row in rows if not row.active_lead} == {p.doi for p, _ in graph_rows}
    web.client.close()
    store.close()


def test_same_title_is_not_a_work_binding_and_versions_keep_documents(tmp_path):
    a = CITING
    b = CITING.model_copy(update={"doi": "10.1234/alias"})
    c = CITING.model_copy(update={"doi": "10.1234/separate", "authors": [Author(name="Other Author")]})
    assert not work_binding(a, b)
    assert not work_binding(a, c, "hash", "hash")
    assert work_binding(a, b, "hash", "hash") == "pdf_sha256_and_work_frontmatter"
    store = Store(tmp_path, "version")
    pdf, _ = archived(store)
    def row(paper, doc):
        edge = EDGE.model_copy(update={"paper": paper})
        return edge.evidence_id, Evidence(evidence_id=edge.evidence_id, target=TARGET, citing=paper, relations=["graph"],
                                         status=Status.NEEDS_REVIEW, reason="Test", document=doc)
    result = dict([row(a, pdf), row(b, pdf.model_copy(update={"url": "https://archive.example.edu/b"})), row(c, pdf)])
    _, works = reconcile(result)
    assert sorted(len(w["relations"]) for w in works) == [1, 2]
    assert sorted(len(w["documents"]) for w in works) == [1, 2]
    store.close()


def test_target_self_citation_uses_scholar_identifier_even_with_missing_target_metadata():
    edge = EDGE.model_copy(update={"target": TARGET.model_copy(update={"authors": []}),
                                  "paper": CITING.model_copy(update={"authors": [Author(name="Alice Baker", orcid="1111")]})})
    assert independence(edge, {"configured_orcid": "https://orcid.org/1111"})["status"] == "TARGET_SELF_CITATION"
    assert independence(edge, {"scholar": "Alice Baker"})["status"] == "POSSIBLE_OVERLAP"


def test_official_title_needs_more_than_same_name():
    person = {"name": "Alice Baker", "identifiers": {"orcid": "1111"}, "affiliations": ["Example University"], "papers": []}
    proof = "Alice Baker is an ACM Fellow."
    identity = "Alice Baker ORCID 1111"
    assert verify_title(person, proof + " " + identity, proof, identity, "ACM Fellow")
    assert not verify_title(person, proof + " " + identity, proof, identity, "ACM Fellow", homonyms=2)
    assert not verify_title(person, proof, proof, proof, "ACM Fellow")


@pytest.mark.parametrize(("update", "error"), [
    ({"actor": "other"}, "current_paper_actor_required"),
    ({"kind": "PROTOCOL_REUSE", "object": "model"}, "inconsistent_action_object"),
    ({"kind": "METHOD_EXTENSION", "role": "extension"}, "missing_citing_modification"),
    ({"kind": "BASELINE_RETRAINING", "role": "retraining"}, "missing_adjacent_training_evidence"),
    ({"kind": "POSITIVE_EVALUATION", "role": "discussion", "sentiment": "positive", "beneficiary": "citing"},
     "unconfirmed_evaluation_beneficiary"),
    ({"proof": "We fabricated a quotation [4]."}, "quote_or_marker_mismatch"),
])
def test_claim_admission_explains_failure(tmp_path, update, error):
    store = Store(tmp_path, "claim")
    doc, blocks = archived(store)
    index = DocumentIndex(doc, blocks, locate_detail(blocks, TARGET, expanded=True))
    span = next(s for s in index.bound.values() if "adopt" in s.quote)
    claim, issues = validate(proposal(span.span_id, **update), index, ResearchState(EDGE.evidence_id), EDGE)
    assert claim is None and error in {x["code"] for x in issues}
    store.close()


def test_joint_reference_has_exact_decomposed_clause(tmp_path):
    store = Store(tmp_path, "joint")
    doc, blocks = archived(store)
    span = locate_detail(blocks, TARGET, expanded=True).excerpts[0]
    span = span.model_copy(update={"marker_grouped": True})
    index = DocumentIndex(doc, blocks, Location([span], None, ""))
    claim, issues = validate(proposal(span.span_id, attribution_scope="decomposed", attributed_clause=span.quote),
                             index, ResearchState(EDGE.evidence_id), EDGE)
    assert not issues and claim["attribution_scope"] == "decomposed"
    assert claim["evidence_fragments"][0]["document_id"] == doc.sha256
    store.close()


def test_retraining_uses_separate_readable_sentence_with_provenance(tmp_path):
    store = Store(tmp_path, "retraining")
    doc, blocks = archived(store)
    loc = locate_detail(blocks, TARGET, expanded=True)
    index = DocumentIndex(doc, blocks, loc)
    anchor = next(s.span_id for s in loc.excerpts if "compare" in s.quote)
    context = index.read("read_section", "Experiments", set())
    support = next(row for row in context if row["text"] == CLUE)
    state = ResearchState(EDGE.evidence_id, observed={support["evidence_id"]})
    raw = proposal(anchor, kind="BASELINE_RETRAINING", role="retraining",
                   supporting_evidence_ids=[anchor, support["evidence_id"]])
    record, issues = validate(raw, index, state, EDGE)
    assert not issues and len(record["supporting_evidence_ids"]) == 2
    assert record["evidence_fragments"][1]["page"] == 1 and record["evidence_fragments"][1]["text"] == CLUE
    state.observed.clear()
    assert validate(raw, index, state, EDGE)[1][0]["code"] == "unknown_or_unread_evidence_id"
    store.close()


def test_valid_protocol_reuse_remains_distinct_from_model_reuse_and_legacy_adoption(tmp_path):
    from citationscope.claims import findings
    store = Store(tmp_path, "orthogonal")
    doc, blocks = archived(store)
    loc = locate_detail(blocks, TARGET, expanded=True)
    index = DocumentIndex(doc, blocks, loc)
    anchor = loc.excerpts[0].span_id
    state = ResearchState(EDGE.evidence_id)
    a, _ = validate(proposal(anchor, kind="PROTOCOL_REUSE", object="protocol", role="experimental"), index, state, EDGE)
    b, _ = validate(proposal(anchor, kind="MODEL_REUSE", object="model", role="component"), index, state, EDGE)
    assert a["claim_id"] != b["claim_id"]
    assert not findings({a["claim_id"]: a, b["claim_id"]: b}, index)
    store.close()


def test_discovery_access_challenge_does_not_trigger_retries(tmp_path):
    store = Store(tmp_path, "anti-bot")
    response = lambda _: httpx.Response(202, html="<h1>Please verify access</h1>")
    web = Web(store, 5, transport=httpx.MockTransport(response), health_rpm=60)
    tool = Retrieval(Scholarly(web, settings()))
    assert tool.search("dblp", "graph").status == ToolStatus.ACCESS_DENIED
    assert not tool.catalog()["dblp"]["available"]
    assert tool.search("dblp", "another query").status == ToolStatus.ACCESS_DENIED and web.calls == 1
    web.client.close()
    store.close()


def test_fixed_sources_exclude_global_http_cache(tmp_path):
    from citationscope.research_experiments import SourceSnapshot
    store = Store(tmp_path, "source-control")
    doc_bytes = fixture_pdf()
    (tmp_path / "fixture.pdf").write_bytes(doc_bytes)
    pair = FixedPair(edge=EDGE, document=Document(source="fixture", url="https://example.edu/fixed.pdf",
                     sha256=hashlib.sha256(doc_bytes).hexdigest(), file="fixture.pdf"))
    raw = b'{"message":{"items":[]}}'
    (tmp_path / "snapshot.json").write_bytes(raw)
    url = "https://api.crossref.org/works?query.bibliographic=graph&rows=2"
    snapshot = SourceSnapshot(request_url=url, response_url=url, file="snapshot.json",
                              sha256=hashlib.sha256(raw).hexdigest(), fetched_at="2026-01-01T00:00:00Z")
    fixture = LabInput(layer="C", works=[TARGET], pairs=[pair], sources=[snapshot])
    fixture.install(store, tmp_path)
    store.put("research_config", {"layer": "C"})
    web = Web(store, 1, cache_only=True, health_rpm=60)
    tool = Retrieval(Scholarly(web, settings()))
    assert tool.search("crossref", "graph", 2).status == ToolStatus.EMPTY
    assert tool.search("crossref", "different", 2).status == ToolStatus.SOURCE_UNAVAILABLE
    assert web.calls == 0
    web.client.close()
    store.close()


def test_multi_claims_review_asks_for_omission_and_survives_failure(tmp_path):
    store = Store(tmp_path, "investigate")
    doc, blocks = archived(store)

    def ask(name, packet):
        if name == "claim_review":
            if packet["completeness"]:
                return {"verdict": "INVESTIGATE", "potential_missing_claims": [
                    {"question": "Did the citing work extend the encoder?", "section": "Methods"}]}
            return reviewer(packet)
        spans = {s["text"]: s["evidence_id"] for s in packet["evidence"]}
        first = next(v for k, v in spans.items() if "adopt" in k)
        if not packet["verified_claims"]:
            return {"action": "submit", "claims": [proposal(first)]}
        if len(packet["verified_claims"]) == 1 and not packet["feedback"]:
            return {"action": "stop", "status": "VERIFIED", "reason": "Initial adoption verified"}
        if len(packet["verified_claims"]) == 1:
            comparison = next(v for k, v in spans.items() if "compare" in k)
            negative = next(v for k, v in spans.items() if "unreliable" in k)
            return {"action": "submit", "claims": [
                proposal(first, kind="METHOD_EXTENSION", role="extension", modification="Replaces the original encoder"),
                proposal(comparison, kind="BENCHMARK_COMPARISON", role="comparison"),
                proposal(negative, kind="NEGATIVE_EVALUATION", role="discussion", sentiment="negative")]}
        return None  # failure after independently accepted claims

    _, _, _, findings, _ = investigate(EDGE, None, scripted(store, ask), doc, blocks, {}, TARGET.abstract)
    assert {f.label for f in findings} == {Kind.ADOPTION, Kind.EXTENSION, Kind.BASELINE, Kind.NEGATIVE}
    result = store.get("research:" + EDGE.evidence_id)
    assert result["stop"] == "TOOL_FAILURE" and result["review_returns"] == 1
    assert len(store.get("research_checkpoint:" + EDGE.evidence_id)["state"]["claims"]) == 4
    resumed = scripted(store, lambda *_: {"action": "stop", "status": "VERIFIED", "reason": "Reviewed the material"})
    _, _, _, again, _ = investigate(EDGE, None, resumed, doc, blocks, {}, TARGET.abstract)
    assert {f.finding_id for f in again} == {f.finding_id for f in findings}
    store.close()


def test_zero_references_expansion_and_duplicate_read(tmp_path):
    store = Store(tmp_path, "reparse")
    doc, blocks = archived(store, fixture_pdf(heading=False))
    actions = iter([{"action": "reparse"}, {"action": "read_page", "arg": "1"},
                    {"action": "read_page", "arg": "01"},
                    {"action": "stop", "status": "INSUFFICIENT_EVIDENCE", "reason": "No specific use confirmed"}])
    model = scripted(store, lambda name, _: {"verdict": "ACCEPT"} if name == "claim_review" else next(actions))
    _, spans, ref, _, _ = investigate(EDGE, None, model, doc, blocks, {}, "")
    trace = store.get("research:" + EDGE.evidence_id)
    assert ref and spans and trace["steps"][1]["hits"]
    assert trace["steps"][2]["error"] == "duplicate_action"
    assert trace["stop"] == "INSUFFICIENT_EVIDENCE"
    store.close()


def test_tools_blocked_are_not_evidence_absence(tmp_path):
    store = Store(tmp_path, "blocked")
    model = scripted(store, lambda *_: dict(action="stop", status="INSUFFICIENT_EVIDENCE", reason="No accessible source"))
    investigate(EDGE, None, model, None, [], {"https://example.edu/paper.pdf": "http_403"}, "")
    assert store.get("research:" + EDGE.evidence_id)["stop"] == "ACCESS_BLOCKED"
    store.close()


def test_explicit_revision_has_prior_claim_and_new_counterevidence(tmp_path):
    from citationscope.research_runtime import submit

    store = Store(tmp_path, "revisions")
    doc, blocks = archived(store)
    loc = locate_detail(blocks, TARGET, expanded=True)
    index = DocumentIndex(doc, blocks, loc)
    anchor = next(s.span_id for s in loc.excerpts if "adopt" in s.quote)
    negative = next(s.span_id for s in loc.excerpts if "unreliable" in s.quote)

    def ask(_, packet):
        response = reviewer(packet)
        if packet["revision_candidates"]:
            response["claim_reviews"][0].update(revision_supported=True, issue="Independent counterevidence")
        return response

    state = ResearchState(EDGE.evidence_id)
    model = scripted(store, ask)
    assert submit(model, EDGE, state, index, [proposal(anchor)], True)[1]
    prior = next(iter(state.claims))
    replacement = proposal(negative, kind="NEGATIVE_EVALUATION", role="discussion", sentiment="negative",
                           counter_evidence_ids=[negative], revises=prior)
    assert submit(model, EDGE, state, index, [replacement], True)[1]
    assert prior not in state.claims
    assert store.events("claim_revision")[0]["previous"]["claim_id"] == prior
    store.close()


def test_v0_and_leave_one_out_settings_are_explicit():
    baseline = settings("V0")
    assert baseline.research_level == 5 and not baseline.mechanism("retrieval")
    ablation = settings(harness_disable={"claims"})
    assert ablation.mechanism("progress") and ablation.mechanism("entities") and not ablation.mechanism("claims")


def test_gateway_reply_without_action_retains_evidence_validation(tmp_path):
    from citationscope.research_runtime import normalize_reply, submit

    store = Store(tmp_path, "gateway-envelope")
    doc, blocks = archived(store)
    index = DocumentIndex(doc, blocks, locate_detail(blocks, TARGET, expanded=True))
    anchor = next(s.span_id for s in index.bound.values() if "adopt" in s.quote)
    raw = proposal(anchor)
    raw["competing_alternative"] = raw.pop("alternative")
    raw["excerpt"] = "Fabricated assertion [4]."
    recovered = normalize_reply({"claims": [raw], "stop": {"status": "VERIFIED", "reason": "Done"}})
    assert recovered["action"] == "submit"
    state = ResearchState(EDGE.evidence_id)
    result, accepted = submit(scripted(store, lambda *_: pytest.fail("Review must follow evidence validation")),
                              EDGE, state, index, recovered["claims"], True)
    assert not accepted and result[0]["code"] == "quote_or_marker_mismatch"
    assert normalize_reply({"stop": {"status": "ACCESS_BLOCKED", "reason": "No PDF"}})["action"] == "stop"
    assert normalize_reply({"action": "reparse"}) == {"action": "reparse"}
    store.close()


def test_completion_reply_recovers_nested_verdict_and_checks_conflicts():
    from citationscope.research_runtime import completion_result

    missing = [{"question": "Check the method", "section": "Methods"}]
    result = completion_result({"claim_reviews": [], "completeness_review": {
        "verdict": " investigate ", "potential_missing_claims": missing}})
    assert result == {"verdict": "INVESTIGATE", "potential_missing_claims": missing}
    assert completion_result({"verdict": "ACCEPT", "completeness_review": {"verdict": "REJECT"}}) is None
    assert completion_result({"claim_reviews": []}) is None
    assert completion_result({"verdict": "ACCEPT", "potential_missing_claims": "text"}) is None


def test_completion_reply_retry_uses_fresh_cache_key(tmp_path):
    from citationscope.research_runtime import completion

    store = Store(tmp_path, "completion-retry")
    doc, blocks = archived(store)
    index = DocumentIndex(doc, blocks, locate_detail(blocks, TARGET, expanded=True))
    calls = []
    def ask(_, packet):
        calls.append(packet)
        if packet.get("response_format_correction"):
            return {"verdict": "INVESTIGATE", "potential_missing_claims": [
                {"question": "Check the method", "section": "Methods"},
                {"question": "Imaginary evidence", "section": "Other paper"}]}
        return {"claim_reviews": []}
    check, missing = completion(scripted(store, ask), EDGE, ResearchState(EDGE.evidence_id), index, "Stop", True)
    assert len(calls) == 2 and check["verdict"] == "INVESTIGATE" and missing == ["Check the method"]
    store.close()


def test_quota_pause_skips_new_requests_and_keeps_cached_results(tmp_path):
    store = Store(tmp_path, "quota")
    answers = iter([httpx.Response(200, json={"choices": [{"message": {"content": '{"action":"stop"}'}}]}),
                    httpx.Response(402, json={"error": "balance"})])
    model = Model(settings(), store, 5, transport=httpx.MockTransport(lambda _: next(answers)))
    assert model.ask("relation_research", {"first": True})
    assert model.ask("relation_research", {"later": True}) is None
    assert model.blocked and model.ask("relation_research", {"new": True}) is None
    assert model.ask("relation_research", {"first": True}) and model.calls == 2
    store.close()


def test_concurrent_identical_model_requests_and_version_scoped_cache(tmp_path):
    calls = []

    def serve(request):
        calls.append(json.loads(request.content)["model"])
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"action":"stop"}'}}]})

    def work(model_name, prompt):
        store = Store(tmp_path, "concurrent")
        try:
            model = Model(settings().model_copy(update={"openai_model": model_name}), store, 6,
                          transport=httpx.MockTransport(serve))
            return model.ask(prompt, {"same": True})
        finally:
            store.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda _: work("fixture", "relation_research"), range(2))) == [{"action": "stop"}] * 2
    work("other-model", "relation_research")
    work("fixture", "research")
    assert calls == ["fixture", "other-model", "fixture"]


@pytest.mark.parametrize("workers", [1, 2])
def test_fixed_document_concurrent_validation_and_export(tmp_path, workers):
    from citationscope.reporting import export
    from citationscope.research_experiments import signature

    store = Store(tmp_path, "integration")
    config = settings(research_workers=workers)
    pairs = []
    for i, title in enumerate((CITING.title, "A Parallel Sparse Inference Study")):
        edge = EDGE.model_copy(update={"paper": CITING.model_copy(update={"title": title, "doi": f"10.1234/citing-{i}"})})
        data = fixture_pdf(title)
        file = Path(f"fixed-{i}.pdf")
        (tmp_path / file).write_bytes(data)
        pairs.append(FixedPair(edge=edge, document=Document(source="fixture", url=f"https://example.edu/{i}.pdf",
                               sha256=hashlib.sha256(data).hexdigest(), file=str(file))))
    fixture = LabInput(layer="C", works=[TARGET], pairs=pairs)
    fixture.install(store, tmp_path)
    store.put("research_config", {**signature(config, fixture), "model": config.openai_model})
    scope = Scope(scholar="Alice Baker", homepage=None, from_year=2017, representatives=1,
                  llm_budget=24, author_followups=0, orcid="1111")
    store.put("manifest", {"run_id": store.run, "scope": scope.model_dump(mode="json")})
    store.put("scholar", {"scholar": scope.scholar, "configured_orcid": scope.orcid})

    def response(request):
        body = json.loads(request.content)
        packet = json.loads(body["messages"][1]["content"])
        if "completeness" in packet:
            answer = reviewer(packet)
        elif packet["verified_claims"]:
            answer = {"action": "stop", "status": "VERIFIED", "reason": "Independent review complete"}
        else:
            span = next(s for s in packet["evidence"] if "adopt" in s["text"])
            answer = {"action": "submit", "claims": [proposal(span["evidence_id"])]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(answer)}}]})

    web = Web(store, 8, cache_only=True, health_rpm=60)
    model = Model(config, store, 24, transport=httpx.MockTransport(response))
    analyze(store, Scholarly(web, config), model, scope, fixed=True)
    evidence, _ = store.read_evidence()
    assert len(evidence) == 2 and all(v.labels == [Kind.ADOPTION] for v in evidence.values())
    calls = model.calls
    analyze(store, Scholarly(web, config), model, scope, fixed=True)
    assert model.calls == calls == 8 and web.calls == 0
    output = tmp_path / "report"
    export(store, output)
    assert json.loads((output / "validation.json").read_text(encoding="utf-8"))["valid"]
    metrics = json.loads((output / "research_evaluation.json").read_text(encoding="utf-8"))
    assert metrics["outcomes"]["verified_claims"] == 2 and metrics["protocol"]["layer"] == "C"
    store.close()
    web.client.close()


def test_cli_fixed_layer_resume_reuses_completed_work(tmp_path, monkeypatch):
    from typer.testing import CliRunner
    from citationscope.cli import app

    data = fixture_pdf()
    (tmp_path / "paper.pdf").write_bytes(data)
    doc = Document(source="fixture", url="https://example.edu/paper.pdf", sha256=hashlib.sha256(data).hexdigest(),
                   file="paper.pdf")
    case = LabInput(layer="C", works=[TARGET], pairs=[FixedPair(edge=EDGE, document=doc)])
    manifest = tmp_path / "input.json"
    manifest.write_text(case.model_dump_json(), encoding="utf-8")
    monkeypatch.setenv("HARNESS_VERSION", "V5")
    monkeypatch.setenv("OPENAI_MODEL", "test-cli")
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")
    calls = []

    def ask(_, prompt, packet):
        calls.append(prompt)
        if prompt == "claim_review":
            return {"verdict": "ACCEPT"}
        return {"action": "stop", "status": "INSUFFICIENT_EVIDENCE", "reason": "No semantic commitment in CLI smoke test"}

    monkeypatch.setattr(Model, "ask", ask)
    run = ["--run-id", "fixed-test", "--data-dir", str(tmp_path / "state"),
           "--output-dir", str(tmp_path / "output")]
    first = CliRunner().invoke(app, [*run, "--research-input", str(manifest), "run"])
    assert first.exit_code == 0, first.exception or first.stdout
    assert calls == ["inquiry", "relation_research", "claim_review"]
    second = CliRunner().invoke(app, [*run, "run"])
    assert second.exit_code == 0, second.exception or second.stdout
    assert len(calls) == 3
