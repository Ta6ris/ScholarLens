"""Run an equal-opportunity selection test without reusing pilot papers."""
import json
import sys
from pathlib import Path

from .analysis import rule_findings, SUBSTANTIVE, interpret, POSITIVE
from .llm import Model
from .fulltext import read_document
from .models import Document
from .fulltext import known_links, try_links
from .http import Web
from .locator import locate_detail
from .models import Citation, Paper, Settings, same_paper
from .prefetch import prefetch
from .scholarly import Scholarly
from .store import Store


def run(name):
    data = Path("data")
    source = Store(data, name)
    store = Store(data, "holdout-" + name)
    web = Web(store, 180)
    scholarly = Scholarly(web, Settings())
    rows = [r for r in source.get("representative_ranking") if r.get("signals")]
    pilot = [Paper.model_validate(p["paper"]) for r in rows
             for p in source.get("pilot:" + Paper.model_validate(r["paper"]).key)["probes"]]
    tests = {}
    for r in rows:
        target = Paper.model_validate(r["paper"])
        cohort = source.get("candidate:" + target.key)
        pool = cohort.get("holdout", cohort["sample"])
        edges = [Citation.model_validate(e) for e in pool]
        tests[target.key] = sorted(edges, key=lambda e: (not known_links(e.paper),
                                    -(e.paper.cited_by_count or 0), e.evidence_id))[:3]
    assert all(not any(same_paper(e.paper, p) for p in pilot) for group in tests.values() for e in group)
    store.put("test_ids", {k: [e.evidence_id for e in v] for k, v in tests.items()})
    prefetch(web, [e.paper for group in tests.values() for e in group])
    observed = {}
    model = Model(Settings(), store, max(60, 10*len(rows)))
    if not model.settings.llm_enabled:
        raise RuntimeError("Model configuration required")
    for key, group in tests.items():
        observed[key] = []
        for e in group:
            result = store.get(model.settings.openai_model + ":" + e.evidence_id)
            if result is None:
                doc, blocks = try_links(e.paper, known_links(e.paper), scholarly, {})
                spans = locate_detail(blocks, e.target, expanded=True, relaxed=True).excerpts if doc else []
                findings = rule_findings(spans, e) if spans else []
                result = dict(id=e.evidence_id, title=e.paper.title, pdf=doc.model_dump(mode="json") if doc else None,
                              located=bool(spans), substantive=any(f.label in SUBSTANTIVE for f in findings),
                              findings=[f.model_dump(mode="json") for f in findings])
                store.put(model.settings.openai_model + ":" + e.evidence_id, result)
            if "classified" not in result:
                accepted = []
                gap = ""
                if result["located"]:
                    blocks = read_document(Document.model_validate(result["pdf"]), e.paper, store)
                    if not blocks:
                        raise RuntimeError("Missing holdout document")
                    spans = locate_detail(blocks, e.target, expanded=True, relaxed=True).excerpts
                    accepted, _, gap = interpret(spans[:8], model, e, True, contribution=e.target.abstract)
                result.update(classified=[f.model_dump(mode="json") for f in accepted], gap=gap,
                              positive=any(f.label in POSITIVE for f in accepted),
                              use=any(f.label in SUBSTANTIVE for f in accepted))
                if not gap or accepted:
                    store.put(model.settings.openai_model + ":" + e.evidence_id, result)
            observed[key].append(result)
    count = sum(r["selected"] for r in rows)
    table = []
    for label, score in [("S0 被引量", lambda r:r["paper"]["cited_by_count"] or 0),
                         ("S1 学术综合", lambda r:r["score"]),
                         ("S2 多维", lambda r:r["multidimensional"]),
                         ("S3 试查与组合", lambda r:r["selected"])]:
        chosen = sorted(rows, key=score, reverse=True)[:count]
        items = [test for r in chosen for test in observed[Paper.model_validate(r["paper"]).key]]
        table.append([label, len(items), sum(bool(x["pdf"]) for x in items), sum(x["located"] for x in items),
                      sum(x["substantive"] for x in items), sum(x["use"] for x in items),
                      sum(x["positive"] for x in items), " / ".join(r["paper"]["title"][:12] for r in chosen)])
    group = dict(name="代表作选择", note=f"同一 {len(rows)} 篇入围作品，各取隔离试查后的公开入口优先、被引靠前的 3 条。缺失计入分母。对同一批原文分别用规则和 {model.settings.openai_model}（每条前 8 片段）提取实质线索。正向候选仍需身份核查。S3 另耗 {len(pilot)} 条试查。各组样本可重叠。",
                 columns=["方案","关系","全文","定位","规则实质","模型实质","模型正向","作品题名前缀"],rows=table,details=observed)
    (Path("outputs") / name / "holdout.json").write_text(json.dumps(group, ensure_ascii=False, indent=2),encoding="utf8")


if __name__ == "__main__":
    run(sys.argv[1])
