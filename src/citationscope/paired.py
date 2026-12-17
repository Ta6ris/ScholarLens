"""Paired, fixed-cohort evidence review without changing historical results."""
from pathlib import Path
import json
import sys
import os

from .analysis import interpret, POSITIVE
from .audit import agrees
from .gaps import packet
from .models import Evidence, Citation, Settings
from .store import Store
from .llm import Model


def _one(args):
    name,row = args
    return run(name,records=[row])["details"][0]


def run(name, ids=None,records=None):
    settings = Settings()
    if not settings.llm_enabled:
        raise ValueError("Configure a model")
    folder = Path("outputs") / name
    store = Store(Path("data"), "paired-" + name)
    model = Model(settings, store, 10000)
    if os.getenv("SCHOLAR_RESUME_ONLY"):
        model.resume_successes()
        settings.model_timeout = 300
    details = []
    workers = int(os.getenv("SCHOLAR_WORKERS","1")) if os.getenv("SCHOLAR_BATCH") else 1
    if records is None:
        records = json.loads((folder/"evidence.json").read_text(encoding="utf8"))
        if workers>1:
            from concurrent.futures import ProcessPoolExecutor
            todo = [(name,r) for r in records if r["excerpts"] and (not ids or r["evidence_id"] in ids)]
            # On resumption process new records first. Existing identical model requests hit the digest cache.
            seen = {e["evidence_id"] for e in store.events("model_validation")}
            if seen:
                todo.reverse()
                todo.sort(key=lambda item:item[1]["evidence_id"] in seen)
            with ProcessPoolExecutor(workers) as pool:
                details = sorted(pool.map(_one,todo), key=lambda d:d["id"])
            records = []
    for row in records:
        e = Evidence.model_validate(row)
        if not e.excerpts or ids and e.evidence_id not in ids:
            continue
        edge = Citation(target=e.target,paper=e.citing,relations=e.relations)
        cells, gaps = [], []
        for i in range(4):
            spans = e.excerpts if i else [s.model_copy(update={"context":s.quote}) for s in e.excerpts]
            data = packet(edge,e.reference,spans) if i==3 else None
            hits, _, reason = interpret(spans,model,edge,i>=2,contribution=e.target.abstract if i>=2 else "",
                                        evidence=data)
            if model.blocked or model.failures:
                raise RuntimeError("Incomplete response, see local request log")
            if i==3 and (reason or not hits):
                pending = [s for s in spans if not s.marker_grouped and s.span_id not in {f.span_id for f in hits}]
                if pending:
                    more,_,reason = interpret(pending,model,edge,True,contribution=e.target.abstract,
                                             feedback=reason or "核查动作归属",evidence=packet(edge,e.reference,pending,reason))
                    hits.extend(more)
            cells.append(hits)
            gaps.append(reason)
        final = []
        for f in hits:
            if f.label not in POSITIVE:
                final.append(f)
                continue
            s = next(s for s in spans if s.span_id==f.span_id)
            reply = model.ask("attribution",dict(target=e.target.title,citing=e.citing.title,
                                                 quote=f.quote,context=s.context,anchor=s.anchor))
            if agrees(reply,f):
                final.append(f)
        if model.blocked or model.failures:
            raise RuntimeError("Incomplete verification")
        cells.append(final)
        gaps.append(reason)
        details.append(dict(id=e.evidence_id,cells=[[f.model_dump(mode="json") for f in cell] for cell in cells],gaps=gaps))
        print(e.evidence_id,model.calls,flush=True)
    rows = []
    for i,label in enumerate(["B0 引用句","B1 上下文","B2 加贡献","B3 版本与补证","B4 盲审"]):
        cells = [d["cells"][i] for d in details]
        rows.append([label,len(cells),sum(map(bool,cells)),sum(any(f["label"] in POSITIVE for f in c) for c in cells)])
    result = dict(name="固定样本配对复核",note=f"{settings.openai_model}，已定位关系。合格输出不等于准确率。",rows=rows,
                  columns=["方案","关系","合格输出","正向候选"],details=details)
    store.close()
    return result


if __name__=="__main__":
    result=run(sys.argv[1],sys.argv[2:])
    path=Path("outputs")/(sys.argv[1]+"-qwen"+("-diagnostic" if sys.argv[2:] else ""))
    path.mkdir(exist_ok=True)
    (path/"paired.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(result["rows"])
