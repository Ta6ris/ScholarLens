"""Post-run diagnostic only. No calls to the agent, databases or model."""
import argparse
import json
import re
from pathlib import Path
from .models import Kind

# Citing title, target DOI, expected core action. Not an exhaustive annotation.
TARGETS = ["10.18653/v1/d18-1299","10.18653/v1/2021.acl-long.198","10.18653/v1/2022.emnlp-main.449",
           "10.1609/aaai.v38i17.29872","10.18653/v1/2025.acl-long.313"]
REFERENCE = [
 (0,"Neural Approaches to Conversational AI",Kind.PRAISE),
 (0,"Domain Transfer in Dialogue Systems without Turn-Level Supervision",Kind.EXTENSION),
 (1,"Ar-Spider: Text-to-SQL in Arabic",Kind.EXTENSION),
 (1,"Assessing the Utility of Text-to-SQL Approaches for Satisfying Software Developer Information Needs",Kind.BASELINE),
 (2,"AutoDroid: LLM-powered Task Automation in Android",Kind.BASELINE),
 (2,"CoCo-Agent: A Comprehensive Cognitive MLLM Agent for Smartphone GUI Automation",Kind.RESOURCE),
 (2,"OS-Kairos: Adaptive Interaction for MLLM-Powered GUI Agents",Kind.RESOURCE),
 (3,"Towards Effective and Efficient Continual Pre-training of Large Language Models",Kind.RESOURCE),
 (3,"Evaluating and Challenging the Reasoning Capabilities of Generative Artificial Intelligence for Technology-Assisted Chemistry Education",Kind.PRAISE),
 (3,"SciDFM: A Large Language Model with Mixture-of-Experts for Science",Kind.RESOURCE),
 (4,"F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization",Kind.EXTENSION),
 (4,"DiTReducio: A Training-Free Acceleration for DiT-Based TTS via Progressive Calibration",Kind.EXTENSION),
 (4,"DEFINE: Exemplar-Guided Accent Control for Zero-Shot TTS",Kind.EXTENSION),
]


def norm(title):
    return re.sub("[^a-z0-9]","",title.lower())


def evaluate(folder):
    def rows(name):
        f = folder / (name+".jsonl")
        return [json.loads(x) for x in f.read_text(encoding="utf8").splitlines() if x] if f.exists() else []
    candidates = rows("candidates")
    evidence = {e["evidence_id"]:e for e in json.loads((folder/"evidence.json").read_text(encoding="utf8"))}
    selected = {x["paper"]["doi"].lower() for x in json.loads((folder/"representatives.json").read_text(encoding="utf8"))}
    traces = {r["evidence_id"]:r for r in rows("research_traces")}
    cases = []
    for i,(target,title,label) in enumerate(REFERENCE,1):
        ids = [e["evidence_id"] for e in candidates if e["target"]["doi"].lower()==TARGETS[target]
               and norm(e["paper"]["title"])==norm(title)]
        attempted = [evidence[k] for k in ids if k in evidence]
        hit = any(e["status"]=="VERIFIED" and label.value in e["labels"]
                  and (i!=5 or any(c["role"]=="retraining" for c in traces.get(e["evidence_id"],{}).get("claims",[])))
                  and (i!=9 or Kind.RESOURCE.value not in e["labels"])
                  and (i!=10 or e["author_overlap"]=="标识符确认作者重合") for e in attempted)
        cases.append(dict(case=f"E{i:02}",selected=TARGETS[target] in selected,candidate=bool(ids),
                          attempted=bool(attempted),core_hit=hit, self_citation_control=i==10,ids=ids))
    failures = [t for t in traces.values() if t["initial"]]
    return dict(cases=cases,counts={k:sum(c[k] for c in cases) for k in ("selected","candidate","attempted","core_hit")},
                initial_gaps=len(failures), recovered=sum(bool(x["claims"]) for x in failures),
                stopped_without_claims=[x["evidence_id"] for x in traces.values() if not x["claims"]])


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder",type=Path)
    print(json.dumps(evaluate(cli.parse_args().folder),ensure_ascii=False,indent=2))

