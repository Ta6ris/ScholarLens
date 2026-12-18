import csv
import json

import httpx

from citationscope.analysis import freeze, interpret, rule_findings
from citationscope.contributions import build_profile
from citationscope.discovery import sample_citations
from citationscope.evaluation import evaluate_recall
from citationscope.fulltext import Block
from citationscope.gaps import diagnose
from citationscope.http import Web
from citationscope.identity import Identities
from citationscope.locator import mine_fulltext
from citationscope.llm import Model
from citationscope.models import Author, Citation, Document, Evidence, Gap, Kind, Paper, ReferenceMatch, Scope, Settings, Stance, Status
from citationscope.research_profiles import ResearchProfiles
from citationscope.scholarly import Scholarly
from citationscope.store import Store


TARGET = Paper(title="Universal Dialogue Tracking with Shared States", year=2018)
EDGE = Citation(target=TARGET, paper=Paper(title="Follow-up dialogue methods"), relations=["test"])
DOC = Document(source="test", url="https://example.org/paper.pdf", sha256="test", file="test")
REF = ReferenceMatch(reference_id="R-test", method="title_author", page=8, number=4, text=TARGET.title)


def block(page, number, section, text, reference=False):
    return Block(page, number, section, text, reference, (0, 0, 10, 10))


def test_profile_from_intro_method_and_history():
    blocks = [block(2, 0, "Introduction", "We propose StateNet, a universal tracker that solves dialogue state estimation."),
              block(4, 1, "Method", "Our key contributions include a novel slot sharing mechanism and a reusable state encoder."),
              block(5, 2, "Method", "Our model was previously called SlotTrack in the preliminary version."),
              block(9, 3, "References", "We propose FakeNet, an unrelated framework.", True)]
    profile = build_profile(TARGET, DOC, blocks)
    assert {a["name"] for a in profile["aliases"]} == {"StateNet", "SlotTrack"}
    assert any(t["page"] == 4 and "encoder" in t["name"] for t in profile["technical_terms"])
    assert all(point["quote"] in blocks[point["block"]].text for point in profile["contributions"])


def test_distant_and_adjacent_claims_bind_to_independent_citation():
    profile = {"aliases": [{"name": "StateNet"}], "technical_terms": [{"name": "slot sharing mechanism"}]}
    blocks = [block(1, 0, "Introduction", "StateNet [4] is a prior dialogue tracker."),
              block(1, 1, "Introduction", "This method is particularly effective for previously unseen domains."),
              block(4, 2, "Method", "We adopt StateNet to track our dialogue states."),
              block(6, 3, "Experiments", "We use a slot sharing mechanism for our model."),
              block(8, 4, "References", "StateNet is a remarkable method.", True)]
    spans = mine_fulltext(blocks, TARGET, REF, profile)
    assert {s.probe_source for s in spans} == {"fulltext_linked_name", "fulltext_linked_context", "fulltext_unbound"}
    findings = rule_findings(spans, EDGE, "StateNet shares tracking parameters.")
    assert {(f.label, f.effective_stance) for f in findings} == {
        (Kind.PRAISE, Stance.EXPLICIT_POSITIVE), (Kind.ADOPTION, Stance.IMPLICIT_POSITIVE)}
    assert all(s.binding_page == 1 and s.binding_anchor == "[4]" for s in spans if s.probe_source != "fulltext_unbound")
    ambiguous_blocks = blocks + [block(5, 5, "Related Work", "StateNet [8] denotes a different architecture.")]
    assert not rule_findings(mine_fulltext(ambiguous_blocks, TARGET, REF, profile), EDGE, "StateNet uses shared states.")


def test_group_witness_does_not_verify_and_no_positive_requires_complete_search():
    blocks = [block(1, 0, "Introduction", "StateNet [4, 5] is a prior dialogue tracker."),
              block(2, 1, "Method", "We adopt StateNet to track dialogue states.")]
    spans = mine_fulltext(blocks, TARGET, REF, {"aliases": [{"name": "StateNet"}]})
    assert spans and all(s.probe_source == "fulltext_unbound" for s in spans)
    gaps, _ = diagnose(DOC, REF, spans, [], {}, False)
    assert gaps == [Gap.ANCHOR_MISSING]
    missing = Evidence(evidence_id=EDGE.evidence_id, target=TARGET, citing=EDGE.paper, relations=EDGE.relations,
                       status=Status.UNVERIFIABLE, reason="missing")
    assert missing.positive_search_status == "INCONCLUSIVE"
    located = spans[0].model_copy(update={"probe_source": "citation_marker"})
    resolved = missing.model_copy(update={"document": DOC, "reference": REF, "search_complete": True, "excerpts": [located]})
    assert resolved.positive_search_status == "NO_POSITIVE_EVIDENCE_FOUND"
    assert resolved.model_copy(update={"gaps": [Gap.SEMANTIC_UNCLEAR]}).positive_search_status == "INCONCLUSIVE"
    assert diagnose(None, None, [], [], {"pdf": "pdf_no_text"}, False)[0] == [Gap.PARSE_FAILED]


def test_strata_allocate_distinct_fulltext_slots():
    pool = [(Paper(title=f"Citing study {i}", cited_by_count=i,
                   authors=[Author(name="Alex Smith")] if i == 2 else []), [f"source {i}"]) for i in range(12)]
    rows = sample_citations(TARGET, pool, Scope(candidates_per_work=8), important={"people": [{"names": ["Alex Smith"]}]})
    assert {row.sample_group for row in rows} == {"identity", "high_citation", "method", "long_tail"}
    scores = {row.evidence_id: {"score": row.paper.cited_by_count} for row in rows}
    plan = freeze(rows, scores, 4, [])
    assert len(plan) == 4 and len({row.sample_group for row in rows if row.evidence_id in plan}) == 4


def test_official_roster_detects_unconfigured_author_and_archives_candidate_identity(tmp_path):
    def response(request):
        if request.url.path == "/roster":
            return httpx.Response(200, text="<table><tr><td>Alex Smith</td><td>Example University</td></tr></table>")
        return httpx.Response(404)

    store = Store(tmp_path, "test")
    web = Web(store, 12, transport=httpx.MockTransport(response))
    scholarly = Scholarly(web, Settings())
    author = Author(name="Alex Smith", affiliations=["Example University"], semantic_id="identified")
    edge = EDGE.model_copy(update={"paper": EDGE.paper.model_copy(update={"authors": [author]})})
    result = ResearchProfiles(scholarly).scan([edge], Identities(scholarly, 0),
                                              {"rosters": [("ACM Fellow", "https://example.org/roster")]})
    assert result["people"][0]["status"] == Status.VERIFIED
    assert result["people"][0]["distinctions"][0]["snapshot"]
    assert result["authors"][0]["papers"][0]["identity"]["identifiers"]["semantic_id"] == "identified"
    web.client.close()
    store.close()


def test_reported_benchmark_win_is_only_a_candidate():
    profile = {"aliases": [{"name": "StateNet"}]}
    blocks = [block(1, 0, "Introduction", "StateNet [4] is a prior dialogue tracker."),
              block(4, 1, "Results", "Our model outperforms other systems on the StateNet benchmark.")]
    spans = mine_fulltext(blocks, TARGET, REF, profile)
    assert len(spans) == 1 and spans[0].binding_anchor == "[4]"
    assert not rule_findings(spans, EDGE, "StateNet provides a tracking system.")


def test_model_checks_separate_binding_and_stance(tmp_path):
    profile = {"aliases": [{"name": "StateNet"}], "technical_terms": [{"name": "slot sharing mechanism"}]}
    blocks = [block(1, 0, "Introduction", "StateNet [4] is a prior dialogue tracker."),
              block(2, 1, "Method", "We adopt StateNet to track our dialogue states."),
              block(3, 2, "Method", "We use a slot sharing mechanism to track our dialogue states.")]
    spans = mine_fulltext(blocks, TARGET, REF, profile)

    def response(request):
        payload = json.loads(json.loads(request.content)["messages"][1]["content"])
        assert payload["target_profile"]["technical_terms"][0]["name"] == "slot sharing mechanism"
        findings = [dict(citation_function="METHOD_ADOPTION", span_id=span.span_id, evidence_span=span.quote,
                         reasoning="Explicit claim", confidence=.9, ambiguity=False, verification_status="VERIFIED",
                         target_contribution="Tracking", citing_action="Runs a dialogue tracker", stance="NEUTRAL",
                         evidence_location={"page": span.page, "section": span.section}) for span in spans]
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"action": "accept", "findings": findings})}}]})

    store = Store(tmp_path, "model")
    settings = Settings(openai_model="fixture", openai_api_key="test-key", openai_requests_per_minute=0)
    model = Model(settings, store, 1, transport=httpx.MockTransport(response))
    findings, _, gap = interpret(spans, model, EDGE, True, profile=profile)
    assert len(findings) == 1 and findings[0].stance == Stance.NEUTRAL
    assert "missing_anchor" in gap
    store.close()


def test_recall_requires_signed_gold_and_counts_missed_candidate(tmp_path):
    data = {"coverage.json": {"pdf_obtained": 1, "attempted": 2, "pdf_coverage_of_attempts": .5},
            "evidence.json": [], "high_value_evidence.json": [], "important_people.json": []}
    for name, value in data.items():
        (tmp_path / name).write_text(json.dumps(value), encoding="utf-8")
    (tmp_path / "candidates.jsonl").write_text('{"evidence_id":"E-found"}\n', encoding="utf-8")
    annotations = tmp_path / "gold.csv"
    with annotations.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows([
            ("task", "evidence_id", "subject_id", "gold", "reviewer", "page", "verbatim"),
            ("candidate", "E-found", "", "yes", "independent", "", ""),
            ("candidate", "E-missed", "", "yes", "independent", "", ""),
            ("candidate", "E-pending", "", "yes", "", "", ""),
        ])
    report = evaluate_recall(tmp_path, annotations)
    assert report["candidate"]["recall"] == .5 and report["candidate"]["precision"] == 1
    assert report["pending_human_review"] == 1 and report["positive_evidence"]["recall"] is None
