from __future__ import annotations

import httpx

from citationscope.analysis import priority, rule_findings
from citationscope.discovery import representative_shortlist, select_representatives
from citationscope.high_value import case_counts, collect_high_value, linked_profiles
from citationscope.http import Web
from citationscope.identity import Identities
from citationscope.llm import Model
from citationscope.models import Author, Citation, Document, Evidence, EvidenceType, Excerpt, Kind, Paper, ReferenceMatch, Scope, Settings, Status
from citationscope.research_profiles import ResearchProfiles, person_key
from citationscope.scholarly import Scholarly
from citationscope.store import Store


def test_selection_audit_and_manual_choice(tmp_path):
    classic = Paper(title="Speech decoding method", doi="10.5555/classic", year=2005,
                    cited_by_count=950, citation_history={2023: 11, 2024: 16, 2025: 23},
                    citation_percentile=.9, count_source="OpenAlex")
    recent = Paper(title="Multi-modal visual interaction", doi="10.5555/recent", year=2025,
                   cited_by_count=130, abstract="This paper introduces a reading interface.")
    scope = Scope(to_year=2026, representatives=2, representative_overrides={recent.key: "保留多模态方向"})
    store = Store(tmp_path, "test-selection")
    choices = [(classic, "主页列出该作"), (recent, "主页列出该作")]
    rows = representative_shortlist(choices, scope)
    assert set(rows[0]["components"]) >= {"recent_growth", "normalized_percentile", "annualized_citations"}
    representatives, ranked = select_representatives(choices, scope, Model(Settings(), store, 0))
    assert representatives[0].selection_basis["manual_reason"] == "保留多模态方向"
    assert {row["domain"] for row in ranked} == {"语音与音频", "多模态与交互"}
    assert sum(row["selected"] for row in ranked) == 2
    alternate = classic.model_copy(update={"doi": "10.48550/arxiv.2001.12345", "arxiv_id": "2001.12345"})
    rerun = Scope(to_year=2026, representatives=1, representative_exclusions=[classic.doi, alternate.arxiv_id])
    representatives, ranked = select_representatives(choices + [(alternate, "主页列出该作")], rerun,
                                                    Model(Settings(), store, 0))
    assert [rep.paper for rep in representatives] == [recent]
    assert len([row for row in ranked if "排除" in row["selection_reason"]]) == 2
    store.close()


def test_identity_claim_team_link_and_homonym(tmp_path):
    def page(request):
        if request.url.path == "/faculty":
            return httpx.Response(200, text="<main><h1>Alex Smith</h1><p>Alex Smith is an ACM Fellow at Example University.</p></main>")
        if request.url.path == "/project":
            return httpx.Response(200, text='<main>Dialogue Lab at Example University <a href="https://arxiv.org/abs/2401.12345">paper</a></main>')
        return httpx.Response(404)

    store = Store(tmp_path, "test-profiles")
    web = Web(store, 20, transport=httpx.MockTransport(page))
    scholarly = Scholarly(web, Settings())
    target = Paper(title="Target dialogue method")
    correct = Author(name="Alex Smith", affiliations=["Example University"], semantic_id="1")
    different = Author(name="Alex Smith", affiliations=["Different Institute"], semantic_id="2")
    edge = Citation(target=target, paper=Paper(title="Technical extension of dialogue", arxiv_id="2401.12345",
                                              authors=[correct]), relations=["fixture"])
    homonym = Citation(target=target, paper=Paper(title="Other paper", authors=[different]), relations=["fixture"])
    hints = {
        "people": [{"names": ["Alex Smith"], "affiliations": ["Example University"], "distinctions": ["ACM Fellow"],
                    "sources": ["https://academic.example/faculty"]}],
        "teams": [{"arxiv_ids": ["2401.12345"], "url": "https://academic.example/project", "key": "lab",
                   "name": "Dialogue Lab", "institution": "Example University", "project": "Dialogue Lab", "research": "Dialogue"}],
    }
    result = ResearchProfiles(scholarly).scan([edge, homonym], Identities(scholarly, 0), hints)
    assert [person["status"] for person in result["people"]] == [Status.VERIFIED, Status.NEEDS_REVIEW]
    assert result["people"][0]["distinctions"][0]["raw"].find("ACM Fellow") >= 0
    assert result["teams"][0]["evidence_id"] == edge.evidence_id
    scores = result["priorities"][edge.evidence_id]
    assert priority(edge, False, scores)[0] > priority(edge, False)[0]
    assert [event["trigger"] for event in store.events("decision")].count("team_publication_match") == 1
    web.client.close()
    store.close()


def test_positive_attribution_boundaries():
    target = Paper(title="ExampleDFM: Domain Model", authors=[Author(name="Alex Smith")])
    edge = Citation(target=target, paper=Paper(title="Example later paper"), relations=["fixture"])

    def evaluate(quote, anchor="[1]", grouped=False):
        span = Excerpt(quote=quote, context=quote, page=1, section="Methods", anchor=anchor,
                       span_id="S-example", marker_grouped=grouped)
        return {finding.label for finding in rule_findings([span], edge)}

    assert Kind.PRAISE in evaluate("ExampleDFM (Smith et al., 2024) pioneers robust machine dialogue.", "Smith et al., 2024)")
    assert Kind.ADOPTION in evaluate("We use the method [1] to decode the text.")
    assert Kind.EXTENSION in evaluate("We extend the original model [1] to new domains.")
    assert Kind.RESOURCE in evaluate("We use the evaluation dataset [1] in our experiments.")
    assert Kind.ADOPTION not in evaluate("We use the evaluation dataset [1] in our experiments.")
    assert not evaluate("We use the method [1, 3] to decode the text.", "[1, 3]", grouped=True)
    assert not evaluate("We did not use the method [1] to decode the text.")


def test_high_value_requires_matching_authorship_and_deduplicates_paper():
    author = Author(name="Alex Smith", semantic_id="1")
    citing = Paper(title="Dialogue Model Adaptation in Three Domains", arxiv_id="2401.12345", authors=[author])
    target = Paper(title="An Original Dialogue Tracker")
    edge = Citation(target=target, paper=citing, relations=["fixture"])
    quote = "We extend the original model [1] to new domains."
    span = Excerpt(quote=quote, context=quote, anchor="[1]", page=2, section="Method", span_id="S-test")
    findings = rule_findings([span], edge, "A trainable dialogue tracker.")
    evidence = Evidence(evidence_id=edge.evidence_id, target=target, citing=citing, relations=edge.relations,
                        status=Status.VERIFIED, reason="fixture", excerpts=[span], findings=findings,
                        reference=ReferenceMatch(text="[1] An Original Dialogue Tracker.", page=5, number=1,
                                                 reference_id="R-test", method="exact_title"),
                        document=Document(source="fixture", url="https://example.org/paper.pdf", sha256="hash", file="file"))
    second = evidence.model_copy(update={"evidence_id": "E-version", "target": Paper(title="Another Work"),
                                         "citing": citing.model_copy(update={"doi": "10.5555/citing"})})
    identity = {"evidence_id": evidence.evidence_id, "status": Status.VERIFIED, "author_position": 1,
                "person_id": person_key(author), "identifiers": {"semantic_id": "1"}, "affiliations": ["Example University"],
                "distinctions": [{"source": "https://example.org/faculty", "raw": "ACM Fellow", "snapshot": "blob"}]}
    rows = {evidence.evidence_id: evidence, second.evidence_id: second}
    cases = collect_high_value(rows, linked_profiles({"people": [identity]}))
    assert [case.evidence_type for case in cases] == [EvidenceType.SUBSTANTIVE, EvidenceType.DISTINGUISHED,
                                                    EvidenceType.SUBSTANTIVE]
    assert case_counts(cases, rows) == {"a_papers": 1, "b_papers": 1, "overlap_papers": 1, "distinct_papers": 1,
                                      "a_relations": 1, "b_relations": 2}
    for overlap in ("标识符确认作者重合","存在同名作者，待核验"):
        flagged = evidence.model_copy(update={"author_overlap":overlap})
        checked = collect_high_value({flagged.evidence_id:flagged},linked_profiles({"people":[identity]}))
        assert len(checked)==1 and checked[0].author_overlap==overlap
        assert checked[0].evidence_type == EvidenceType.SUBSTANTIVE
    wrong = linked_profiles({"people": [{**identity, "person_id": "P-homonym"}]})
    assert all(case.evidence_type == EvidenceType.SUBSTANTIVE for case in collect_high_value(rows, wrong))
    grouped = evidence.model_copy(update={"excerpts": [span.model_copy(update={"marker_grouped": True})]})
    assert not collect_high_value({evidence.evidence_id: grouped}, linked_profiles({"people": [identity]}))
