"""Read-only replay of archived decisions; never infer a missing finding from prose."""
import csv
import json
from collections import Counter
from pathlib import Path
from .models import Settings

H = Path("outputs/kaiyu-deepseek-h5")
V = Path("outputs/kaiyu-v5-top5-all-20261217")


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def rows(p, name):
    with (p / (name + ".jsonl")).open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def last(p, name="research_traces"):
    return {r["evidence_id"]: r for r in rows(p, name)}


def write_csv(p, data):
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        if data:
            out = csv.DictWriter(f, fieldnames=list(data[0]))
            out.writeheader()
            out.writerows(data)


def reason(q, spans):
    if q.get("finding_id"):
        return "mapped"
    if q.get("kind") in {"COMPONENT_REUSE", "MODEL_REUSE", "CODE_REUSE", "PROTOCOL_REUSE"}:
        return "unmapped_type"
    span = spans.get(q.get("anchor_id"))
    scope = q.get("attribution_scope")
    if not span or not scope:
        return "unknown"
    if scope == "uncertain" or (scope == "joint" or span.get("marker_grouped")) and q.get("kind") not in {
        "BENCHMARK_COMPARISON", "BACKGROUND_MENTION", "BASELINE_RETRAINING"
    }:
        return "attribution_gate"
    return "unknown"


def audit(root):
    if root.resolve() in (V.resolve(), H.resolve()):
        raise ValueError("read-only archive")
    root.mkdir(parents=True, exist_ok=True)
    ev, tr = last(V, "evidence"), last(V)
    scores = read(V/"research_evaluation.json")
    cases = read(V/"high_value_evidence.json")
    output = []
    for i, r in tr.items():
        e = ev.get(i, {})
        spans = {x["span_id"]: x for x in e.get("excerpts", [])}
        for q in r["claims"]:
            if q.get("verification_status") != "VERIFIED":
                continue
            fid = q.get("finding_id")
            linked = [x["case_id"] for x in cases if fid and x["evidence_id"] == i and fid in x["supporting_finding_ids"]]
            output.append(dict(evidence_id=i, claim=q["claim_id"], direct_kind=q["kind"],
                               scope=q["attribution_scope"], finding=fid or "unknown",
                               old_projection=reason(q, spans), retained_direct=True,
                               case_ids=";".join(linked), case_exclusion="" if linked else (
                                   reason(q, spans) if not fid else "unknown"),
                               work=scores["work_index"].get(i,"unknown")))
    write_csv(root/"projection_audit.csv",output)
    events = list(rows(V,"events"))
    actions = [s for r in tr.values() for s in r["steps"] if s["action"]=="submit"]
    unknown = [tr[i] for i,e in ev.items() if e["stage"]=="located_unknown"]
    config = Settings()
    source = {k:bool(getattr(config,k)) for k in ("openalex_api_key","semantic_scholar_api_key","brave_search_api_key")}
    active = scores["active_lead_outcomes"]
    mobile = read(V/"representatives.json")[3]["paper"]
    cand = [r for r in rows(V,"candidates") if r["target"]["title"] == mobile["title"]]
    history = {}
    for p in (H,V):
        history[p.name] = dict(final=len(last(p)), requests=sum(e["event"]=="llm" for e in rows(p,"events")))
    save(root/"audit.json",dict(history=history,official=len(ev), located=len(unknown)+sum(e["stage"]=="classified" for e in ev.values()),
         classified=sum(e["stage"]=="classified" for e in ev.values()),unknown_stops=Counter(r["stop"] for r in unknown),
         submits=len(actions), stalled=sum(s["progress"]=="NO_PROGRESS" for s in actions),
         all_submit=sum(len(r["steps"])==8 and all(s["action"]=="submit" for s in r["steps"]) for r in tr.values()),
         verified=len(output),projection=Counter(r["old_projection"] for r in output),
         native_cases=len(cases), high_works=len({r["work"] for r in output if r["case_ids"]}),
         current_configured_only=source, historical_auth=[e for e in events if e["event"]=="identity_tool_status"],
         retrieval=scores["retrieval"], outcomes=Counter(x["stage"] for x in active),
         missing_lead_reasons="unknown: no per-lead elimination log",
         http=scores["runtime"]["http"], tools="local fixed PDF only; web, identity and alternate versions disabled",
         mobile={**{k:mobile.get(k) for k in ("title","doi","openalex_id","arxiv_id","semantic_id")},
                 "candidates":[r["evidence_id"] for r in cand],"formal":[r["evidence_id"] for r in cand if r["evidence_id"] in ev],
                 "outcome":[x for x in active if x["evidence_id"] in {r["evidence_id"] for r in cand}]}))
