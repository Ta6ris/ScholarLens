"""Paired classification experiment on frozen, already-located excerpts."""
import json
from pathlib import Path
import sys

from .analysis import interpret, rule_findings, POSITIVE
from .llm import Model
from .models import Evidence, Citation, Settings
from .store import Store


def run(run_id, archive="kaiyu-impact-verified"):
    folder = Path("outputs") / run_id
    records = json.loads((folder.parent / archive / "evidence.json").read_text(encoding="utf8"))
    store = Store(Path("data"), "ablation-" + run_id)
    settings = Settings()
    if not settings.llm_enabled:
        raise RuntimeError("Model configuration required")
    model = Model(settings, store, 90)
    results = []
    for row in records:
        item = Evidence.model_validate(row)
        spans = item.excerpts
        if not spans:
            continue
        edge = Citation(target=item.target, paper=item.citing, relations=item.relations)
        contribution = item.target.abstract
        cells = [rule_findings(spans, edge)]
        gaps = [""]
        for i in range(1, 4):
            excerpts = [s.model_copy(update={"context": s.quote}) for s in spans] if i == 1 else spans
            findings, _, feedback = interpret(excerpts, model, edge, False,
                                               contribution=contribution if i == 3 else "")
            cells.append(findings)
            gaps.append(feedback)
        if feedback or not findings:
            findings, _, feedback = interpret(spans, model, edge, True, contribution=contribution,
                                               feedback=feedback or "未返回可核查的引用，请按原文重新核查。")
        cells.append(findings)
        gaps.append(feedback)
        # Preserve already validated spans and only add newly supported ones.
        covered = {f.span_id for f in cells[3]}
        cells.append(cells[3] + [f for f in findings if f.span_id not in covered])
        gaps.append(feedback)
        results.append(dict(id=item.evidence_id, gaps=gaps, cells=[
            [f.model_dump(mode="json") for f in cell] for cell in cells]))
        print(len(results), model.calls, flush=True)
    rows = []
    for i, name in enumerate(["H0 规则", "H1 引用句", "H2 上下文", "H3 加目标摘要", "H4a 复核替换", "H4b 复核补缺"]):
        cells = [item["cells"][i] for item in results]
        rows.append([name, len(cells), sum(map(bool, cells)), sum(bool(item["gaps"][i]) for item in results),
                     sum(any(f["label"] in POSITIVE for f in cell) for cell in cells)])
    data = dict(name="引用语义消融", note=f"{archive} 的已定位关系，模型为 {settings.openai_model}。各组共用定位结果，H4 两种策略复用 H3 首轮和相同复核输出，补缺策略为事后分析。待核查与部分通过可重叠，均非准确率。",
                columns=["条件","关系","有合格片段","有反馈缺口","正向候选"], rows=rows,
                details=results, requests=len(store.events("llm")))
    (folder / "ablation.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    run(*sys.argv[1:])
