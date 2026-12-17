"""Fixed-document diagnosis. Reference labels never enter the agent input."""
import argparse
import json
from pathlib import Path
from .models import Settings, Citation, Evidence, Representative
from .evidence_validator import validation
from .analysis import inspect
from .store import Store
from .http import Web
from .llm import Model
from .scholarly import Scholarly
from .fulltext import read_document

CASES = {"E-61d6789e817d":"DATASET_REUSE", "E-1e07611a5bef":"DATASET_REUSE",
         "E-1f146a757a98":"BENCHMARK_COMPARISON","E-27685dbb4a16":"POSITIVE_EVALUATION"}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--level", type=int, choices=range(6), default=5)
    cli.add_argument("--limit", type=int, choices=range(1,5),default=4)
    cli.add_argument("--case",choices=CASES)
    cli.add_argument("--offline",action="store_true")
    args = cli.parse_args()
    settings = Settings(research_level=args.level, openai_model="deepseek-v4.1-flash-1214",
                        model_retries=1, research_steps=6,model_timeout=100)
    if not settings.llm_enabled:
        cli.error("model credentials missing")
    source = Path("outputs/kaiyu-qwen-study/evidence.json")
    rows = {x["evidence_id"]:x for x in json.loads(source.read_text(encoding="utf8"))}
    db = Store(Path("data"),f"micro-deepseek-v4-h{args.level}")
    web = Web(db,1,cache_only=True)
    model = Model(settings,db,6 if args.case else 24)
    if args.offline:
        model.budget = 0  # Model.ask checks cache before budget
    results = []
    reps, groups, checked = {}, {}, {}
    db.put("research_profiles",{})
    db.put("representatives",[])
    try:
        for key in ([args.case] if args.case else list(CASES)[:args.limit]):
            old = Evidence.model_validate(rows[key])
            if not old.document or not read_document(old.document,old.citing,db):
                raise ValueError("missing local document: "+key)
            edge = Citation(target=old.target,paper=old.citing,relations=old.relations,author_overlap=old.author_overlap)
            item = inspect(edge,Scholarly(web,settings),model,old)
            if not args.level:
                from .audit import audit
                db.save_evidence(item,[])
                audit(db,model)
                item = db.read_evidence()[0][key]
            reps[edge.target.key] = Representative(paper=edge.target,reason="固定文档",attribution="诊断").model_dump(mode="json")
            groups.setdefault(edge.target.key,[]).append(edge.model_dump(mode="json"))
            db.put("candidate:"+edge.target.key,{"sample":groups[edge.target.key]})
            db.put("representatives",list(reps.values()))
            checked[key] = item
            trace = db.get("research:"+key) or {}
            labels = [x.function for x in item.labels]
            roles = [x["role"] for x in trace.get("claims",[])]
            ok = CASES[key] in labels and (key!="E-27685dbb4a16" or "DATASET_REUSE" not in labels)
            ok = ok and (key!="E-1f146a757a98" or "retraining" in roles)
            row = dict(id=key,labels=labels,roles=roles,hit=ok,stop=trace.get("stop",item.stage),
                       tools=[x["action"] for x in trace.get("steps",[])])
            print(row,model.calls,flush=True)
            results.append(dict(**row,source=old.document.url,sha256=old.document.sha256,
                                claims=trace.get("claims",[]),findings=[f.model_dump(mode="json") for f in item.findings]))
            Path("data",db.run+("-"+args.case if args.case else "")+("-replay" if args.offline else "")+".json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
            if not args.offline and (model.blocked or model.calls>=model.budget):
                break
        checks = validation(db,checked,"")
        print("PDF validation",checks,flush=True)
        if not checks["valid"]:
            raise RuntimeError("Local evidence validation failed")
    finally:
        web.client.close()
        db.close()


if __name__=="__main__":
    main()

