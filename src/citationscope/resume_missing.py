"""Complete only missing classifications and missing paired cells for this study."""
import json
import os
from pathlib import Path
from .store import Store
from .models import Settings
from .analysis import inspect
from .discovery import load_discovery
from .http import Web
from .scholarly import Scholarly
from .llm import Model
from .audit import audit
from .reporting import export
from .paired import run
from .experiments import run as summarize


def main():
    name="kaiyu-qwen-study"
    folder=Path("outputs")/name
    settings=Settings()
    if settings.openai_model!="kimi-k3.1-pro" or not settings.llm_enabled:
        raise RuntimeError("Configure kimi-k3.1-pro first")
    os.environ["SCHOLAR_RESUME_ONLY"]="1"
    db=Store(Path("data"),name)
    model=Model(settings,db,2500)
    model.resume_successes()
    scholarly=Scholarly(Web(db,1,cache_only=True),settings)
    reps,_,edges=load_discovery(db)
    completed,people=db.read_evidence()
    contributions={r.paper.key:r.contribution for r in reps}
    pending=json.loads((folder/"pending.json").read_text(encoding="utf8"))
    for e in edges:
        k=e.evidence_id
        if k not in pending["main"] or db.get("resumed:"+k):
            continue
        result=inspect(e,scholarly,model,completed[k],contributions[e.target.key])
        if model.failures or not result.document:
            raise RuntimeError("Incomplete supplement")
        db.save_evidence(result,[a for a in people if a.evidence_id==k])
        db.put("resumed:"+k,True)
    audit(db,model)
    export(db,folder)
    original=json.loads((folder/"paired.json").read_text(encoding="utf8"))
    if original.get("skipped"):
        more=run(name,original["skipped"])
        for old,new in zip(original["rows"],more["rows"]):
            old[1:]=[x+y for x,y in zip(old[1:],new[1:])]
        original["details"].extend(more["details"])
        original.update(skipped=[],note="保留 qwen4-max 已有结果，kimi-k3.1-pro 仅补缺失请求，属于混合模型实验。")
        (folder/"paired.json").write_text(json.dumps(original,ensure_ascii=False,indent=2),encoding="utf8")
    pending.update(main=[],paired=[],status="已用 Kimi 补齐缺失请求，原 Qwen 结果保留。")
    (folder/"pending.json").write_text(json.dumps(pending,ensure_ascii=False,indent=2),encoding="utf8")
    summarize(name)


if __name__=="__main__":
    main()
