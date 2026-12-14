from __future__ import annotations

import csv
import json

from citationscope.analysis import priority, rule_findings
from citationscope.evaluation import evaluate
from citationscope.fulltext import Block, clean, page_order, pdf_blocks
from citationscope.locator import locate_detail
from citationscope.models import Author, Citation, Evidence, Excerpt, Kind, Paper, Status

from test_citation_scope import pdf


TARGET = Paper(title="Learning Robust Dialogue Representations with Structured Priors",
               year=2020, doi="10.5555/dialogue-test", authors=[Author(name="Kai Yu")])
CITING = Paper(title="Experiments on Open Dialogue Systems", year=2024)
EDGE = Citation(target=TARGET, paper=CITING, relations=["synthetic"])


def test_doi_numeric_appendix_and_false_contents_heading():
    blocks, _ = pdf_blocks(pdf(
        CITING.title, "Contents", "References", "Introduction",
        "The main paper mentions an earlier design [1] before the supplementary test.",
        "References", "[1] Kai Yu. An earlier title. doi:10.5555/dialogue-test. 2020.",
        "A DETAILS OF OPEN DIALOGUE", "We use the method described in [1] for training.",
    ))
    result = locate_detail(blocks, TARGET)
    assert result.reference and result.reference.method == "doi"
    assert [span.section for span in result.excerpts] == ["Introduction", "A DETAILS OF OPEN DIALOGUE"]
    assert all(span.location == "body" for span in result.excerpts)
    assert rule_findings(result.excerpts, EDGE)[0].label == Kind.ADOPTION


def test_title_abbreviation_requires_author_year_and_expansion():
    blocks, _ = pdf_blocks(pdf(
        CITING.title, "Introduction", "We trained a system using [1].", "References",
        "[1] Kai Yu. Learning Robust Dialogue Representations with Structured. 2020.",
    ))
    assert locate_detail(blocks, TARGET).reference is None
    expanded = locate_detail(blocks, TARGET, relaxed=True)
    assert expanded.reference and expanded.reference.method == "short_title_author_year"
    assert expanded.excerpts[0].anchor == "[1]"
    incorrect = TARGET.model_copy(update={"authors": [Author(name="Kai Zhang")]})
    assert not locate_detail(blocks, incorrect, relaxed=True).excerpts


def test_multicolumn_order_and_cross_page_span():
    records = [(325, 90, 550, 111, "right 1"), (32, 110, 271, 160, "left 2"),
               (35, 90, 270, 106, "left 1"), (325, 120, 550, 165, "right 2")]
    assert [record[4] for record, _ in page_order(records, 600)] == ["left 1", "left 2", "right 1", "right 2"]
    blocks = [
        Block(1, 0, "Method", "Our system integrates an established dialogue tracking method from", False, (0, 0, 0, 0)),
        Block(2, 1, "Method", "the prior publication [4] to model user states.", False, (0, 0, 0, 0)),
        Block(3, 2, "References", f"[4] Kai Yu. {TARGET.title}. 2020.", True, (0, 0, 0, 0)),
    ]
    span = locate_detail(blocks, TARGET).excerpts[0]
    assert (span.page, span.end_page, span.blocks) == (1, 2, [0, 1])
    assert clean("dialog-\nue POMDP-\nbased ﬁnal") == "dialogue POMDP-based final"


def test_grouped_and_negated_citations_do_not_imply_adoption():
    def sample(quote, anchor, grouped=False):
        return Excerpt(quote=quote, context=quote, anchor=anchor, page=1, section="Method",
                       span_id="S-1", marker_grouped=grouped)

    assert not rule_findings([sample("We use the method in [2, 5] for training.", "[2, 5]", True)], EDGE)
    assert not rule_findings([sample("We did not use the method in [2] for training.", "[2]")], EDGE)
    assert rule_findings([sample("We independently replicated the result in [2] on a new split.", "[2]")], EDGE)[0].label == Kind.VALIDATION


def test_expansion_isolates_named_comparison_without_splitting_group_markers():
    sentence = ("Alternatives include a binary representation [2], and the dialogue tracker of Yu et al. "
                "(2020) that is more scalable with the number of slots.")
    blocks = [Block(1, 1, "Methods", sentence + " We use the method in [1; 2] for training.", False, (0, 0, 1, 1)),
              Block(2, 2, "References", f"[1] Kai Yu. {TARGET.title}. 2020.\n[2] Alex Smith. Another paper. 2019.",
                    True, (0, 0, 1, 1))]
    initial = locate_detail(blocks, TARGET)
    assert all(span.marker_grouped for span in initial.excerpts)
    expanded = locate_detail(blocks, TARGET, expanded=True, relaxed=True)
    findings = rule_findings(expanded.excerpts, EDGE, "A dialogue tracker with shared parameters.")
    assert len(findings) == 1 and findings[0].label == Kind.PRAISE
    assert "number of slots" in findings[0].quote and "[2]" not in findings[0].quote


def test_priority_responds_to_actual_location():
    evidence = Evidence(evidence_id=EDGE.evidence_id, target=TARGET, citing=CITING, relations=EDGE.relations,
                        status=Status.NEEDS_REVIEW, reason="synthetic")
    located = evidence.model_copy(update={"excerpts": [
        Excerpt(quote="A fact [1].", context="", anchor="[1]", page=1, section="Method"),
    ]})
    assert priority(EDGE, [evidence], True)[0] > priority(EDGE, [located], True)[0]


def test_human_annotation_metrics_and_unreviewed_exclusion(tmp_path):
    (tmp_path / "candidates.jsonl").write_text('{"evidence_id":"a"}\n{"evidence_id":"b"}\n', encoding="utf-8")
    (tmp_path / "evidence.json").write_text(json.dumps([
        {"evidence_id": "a", "excerpts": [{"page": 2, "quote": "We use [1]."}], "labels": ["方法采用"]},
    ]), encoding="utf-8")
    annotations = tmp_path / "annotations.csv"
    with annotations.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["evidence_id", "review_status", "reviewer", "located", "pages", "anchor",
                         "citation_functions", "original_quote"])
        writer.writerow(["a", "human_verified", "synthetic reviewer", "yes", "3", "[1]", "METHOD_ADOPTION", "We use [1]."])
        writer.writerow(["b", "pending", "", "", "", "", "", ""])
    result = evaluate(tmp_path, annotations)
    assert result["human_verified"] == 1 and result["pending_human_review"] == 1
    assert result["location"]["false_positive"] == result["location"]["false_negative"] == 1
    assert result["semantic_micro"]["f1"] == 1
