import csv
import json

import httpx

from citationscope.analysis import freeze, interpret, rule_findings
from citationscope.contributions import enrich_contributions
from citationscope.discovery import sample_citations
from citationscope.evaluation import evaluate
from citationscope.fulltext import Block
from citationscope.http import Web
from citationscope.identity import Identities
from citationscope.locator import locate_detail, model_alias
from citationscope.llm import Model
from citationscope.models import Author, Citation, Kind, Paper, ReferenceMatch, Representative, Scope, Settings, Status
from citationscope.research_runtime import find_location
from citationscope.research_profiles import ResearchProfiles
from citationscope.scholarly import Scholarly
from citationscope.store import Store


TARGET = Paper(title="StateNet: Universal Dialogue Tracking with Shared States", year=2018)
EDGE = Citation(target=TARGET, paper=Paper(title="Follow-up dialogue methods"), relations=["test"])
REF = ReferenceMatch(reference_id="R-test", method="title_author", page=8, number=4, text=TARGET.title)


def block(page, number, section, text, reference=False):
    return Block(page, number, section, text, reference, (0, 0, 10, 10))


def test_contribution_uses_verbatim_target_abstract(tmp_path):
    abstract = ("We propose StateNet, a universal tracker for dialogue states. "
                "Its slot sharing mechanism uses a reusable state encoder. "
                "The preliminary version was called SlotTrack.")
    paper = TARGET.model_copy(update={"abstract": abstract, "sources": ["https://example.org/paper"]})
    representative = Representative(paper=paper, reason="fixture", attribution="fixture", score=1)
    store = Store(tmp_path, "recall")
    web = Web(store, 0, cache_only=True)
    try:
        enrich_contributions(Scholarly(web, Settings()), [representative])
        archived = store.get("contribution_sources")[paper.key]
    finally:
        web.client.close()
        store.close()
    assert model_alias(paper) == "StateNet"
    assert "encoder" in archived["summary"] and archived["summary"] in abstract
    assert "SlotTrack" in archived["abstract_excerpt"]


def test_distant_and_adjacent_claims_bind_to_independent_citation():
    blocks = [block(1, 0, "Introduction", "The highly effective model StateNet [4] works on unseen domains."),
              block(1, 1, "Introduction", "The remainder of this paper uses several settings."),
              block(4, 2, "Method", "We adopt the StateNet model [4] to track our dialogue states."),
              block(6, 3, "Experiments", "We use a slot sharing mechanism for our model."),
              block(8, 4, "References", "StateNet is a remarkable method.", True)]
    spans = locate_detail(blocks, TARGET, binding=REF, expanded=True).excerpts
    assert {s.page for s in spans} == {1, 4}
    findings = rule_findings(spans, EDGE, "StateNet shares tracking parameters.")
    assert {f.label for f in findings} == {Kind.PRAISE, Kind.ADOPTION}
    assert all(s.anchor == "[4]" and s.reference_id == REF.reference_id for s in spans)
    ambiguous_blocks = [block(5, 5, "Related Work", "We adopt the StateNet model [8] for a different architecture.")]
    assert not locate_detail(ambiguous_blocks, TARGET, binding=REF).excerpts


def test_group_witness_does_not_verify_and_no_positive_requires_complete_search():
    blocks = [block(1, 0, "Introduction", "StateNet [4, 5] is a prior dialogue tracker."),
              block(2, 1, "Method", "We adopt StateNet to track dialogue states.")]
    spans = locate_detail(blocks, TARGET, binding=REF, expanded=True).excerpts
    assert spans and all(s.marker_grouped for s in spans)
    assert not rule_findings(spans, EDGE)
    assert find_location([], EDGE).reason == "no_pdf"
    assert locate_detail(blocks[1:], TARGET, binding=REF).reason == "anchor_not_found"


def test_strata_allocate_distinct_fulltext_slots():
    pool = [(Paper(title=f"Citing study {i}", cited_by_count=i,
                   authors=[Author(name="Alex Smith")] if i == 2 else []), [f"source {i}"]) for i in range(12)]
    rows = sample_citations(TARGET, pool, Scope(candidates_per_work=8))
    assert len({row.sample_reason for row in rows}) == 3
    scores = {row.evidence_id: {"score": row.paper.cited_by_count} for row in rows}
    plan = freeze(rows, scores, 4, [])
    assert len(plan) == len(set(plan)) == 4


def test_official_roster_detects_unconfigured_author_and_archives_candidate_identity(tmp_path):
    def response(request):
        if request.url.host == "www.aclweb.org":
            return httpx.Response(200, text="<table><tr><td><strong>Alex Smith</strong></td><td>Example University, ACL Fellow</td></tr></table>")
        return httpx.Response(404)

    store = Store(tmp_path, "test")
    web = Web(store, 12, transport=httpx.MockTransport(response))
    scholarly = Scholarly(web, Settings())
    author = Author(name="Alex Smith", affiliations=["Example University"], semantic_id="identified")
    edge = EDGE.model_copy(update={"paper": EDGE.paper.model_copy(update={"authors": [author]})})
    result = ResearchProfiles(scholarly).scan([edge], Identities(scholarly, 0), {})
    assert result["people"][0]["status"] == Status.VERIFIED
    assert result["people"][0]["distinctions"][0]["snapshot"]
    assert result["authors"][0]["identifiers"]["semantic_id"] == "identified"
    web.client.close()
    store.close()


def test_reported_benchmark_win_is_only_a_candidate():
    blocks = [block(1, 0, "Introduction", "StateNet [4] is a prior dialogue tracker."),
              block(4, 1, "Results", "Our model outperforms other systems on the StateNet benchmark.")]
    spans = locate_detail(blocks, TARGET, binding=REF).excerpts
    assert len(spans) == 1 and spans[0].anchor == "[4]"
    assert not rule_findings(spans, EDGE, "StateNet provides a tracking system.")


def test_model_checks_separate_binding_and_stance(tmp_path):
    blocks = [block(1, 0, "Introduction", "StateNet [4] is a prior dialogue tracker."),
              block(2, 1, "Method", "We adopt StateNet [4] to track our dialogue states."),
              block(3, 2, "Method", "We use a slot sharing mechanism to track our dialogue states.")]
    spans = locate_detail(blocks, TARGET, binding=REF).excerpts

    def response(request):
        payload = json.loads(json.loads(request.content)["messages"][1]["content"])
        assert "slot sharing mechanism" in payload["target_contribution"]
        findings = [dict(citation_function="METHOD_ADOPTION", span_id=span.span_id, evidence_span=span.quote.replace(" [4]", "") if span.page == 1 else span.quote,
                         reasoning="Explicit claim", confidence=.9, ambiguity=False, verification_status="VERIFIED",
                         target_contribution="Tracking", citing_action="Runs a dialogue tracker", stance="NEUTRAL",
                         evidence_location={"page": span.page, "section": span.section}) for span in spans]
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"action": "accept", "findings": findings})}}]})

    store = Store(tmp_path, "model")
    settings = Settings(openai_model="fixture", openai_api_key="test-key", openai_requests_per_minute=0)
    model = Model(settings, store, 1, transport=httpx.MockTransport(response))
    findings, _, gap = interpret(spans, model, EDGE, True, contribution="The slot sharing mechanism tracks dialogue states.")
    assert len(findings) == 1 and findings[0].label == Kind.ADOPTION
    assert "missing_anchor" in gap and "non_verbatim" in gap
    store.close()


def test_recall_requires_signed_gold_and_counts_missed_candidate(tmp_path):
    data = {"evidence.json": [{"evidence_id": "E-found", "excerpts": [{"page": 1, "quote": "StateNet [4]"}]}]}
    for name, value in data.items():
        (tmp_path / name).write_text(json.dumps(value), encoding="utf-8")
    (tmp_path / "candidates.jsonl").write_text(''.join(json.dumps({"evidence_id": key}) + '\n'
        for key in ('E-found', 'E-missed', 'E-pending')), encoding="utf-8")
    annotations = tmp_path / "gold.csv"
    with annotations.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows([
            ("evidence_id", "review_status", "located", "reviewer", "pages", "anchor", "citation_functions", "original_quote"),
            ("E-found", "human_verified", "yes", "independent", "1", "[4]", "", ""),
            ("E-missed", "human_verified", "yes", "independent", "2", "[4]", "", ""),
            ("E-pending", "pending", "yes", "", "", "", "", ""),
        ])
    report = evaluate(tmp_path, annotations)
    assert report["location"]["recall"] == .5 and report["location"]["precision"] == 1
    assert report["pending_human_review"] == 1 and report["semantic_micro"] is None
