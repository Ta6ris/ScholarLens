"""Independent A/B/C experiment inputs and offline evaluation exports."""
from collections import Counter, defaultdict
import hashlib
from importlib.resources import files
import json
from pathlib import Path
import subprocess
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import Citation, Document, Paper, Representative, Settings, Status


class FixedPair(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edge: Citation
    document: Document


class SourceSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_url: str
    response_url: str
    file: str
    sha256: str
    fetched_at: str
    pdf: bool = False


class LabInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    layer: Literal["B", "C"]
    works: list[Paper] = Field(min_length=1, max_length=10)
    pairs: list[FixedPair] = Field(default_factory=list, max_length=250)
    sources: list[SourceSnapshot] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def validate_layer(self):
        if (self.layer == "C") != bool(self.pairs):
            raise ValueError("Only layer C accepts and requires fixed pairs")
        if self.layer == "B" and self.sources:
            raise ValueError("Source snapshots require layer C")
        keys = {p.key: p for p in self.works}
        if len(keys) != len(self.works):
            raise ValueError("Distinct work identifiers are required")
        if any(pair.edge.target != keys.get(pair.edge.target.key) for pair in self.pairs):
            raise ValueError("Fixed pairs must bind the exact frozen target work")
        if len({p.edge.evidence_id for p in self.pairs}) != len(self.pairs):
            raise ValueError("Duplicate relations")
        return self

    def install(self, store, directory):
        if store.get("lab_input_installed"):
            return
        representatives = [Representative(paper=paper, reason="固定代表作实验输入", attribution="experiment_input",
                                           contribution=paper.abstract[:1600]) for paper in self.works]
        cohorts = defaultdict(list)
        documents = {}
        snapshots = []
        from .http import Web, public_url
        for entry in self.sources:
            if not Web.supported(entry.request_url) or not Web.supported(entry.response_url):
                raise ValueError("Source snapshot requires public HTTP(S) URLs")
            request = public_url(entry.request_url)
            response = public_url(entry.response_url)
            if entry.request_url != request or entry.response_url != response:
                raise ValueError("Source snapshot URLs must omit credentials")
            data = verified_bytes(directory, entry.file, entry.sha256)
            _, path = store.blob(data)
            digest = hashlib.sha256((request + ("#pdf" if entry.pdf else "")).encode()).hexdigest()
            snapshots.append((digest, path.as_posix(), response, entry.fetched_at))
        for pair in self.pairs:
            doc = pair.document
            data = verified_bytes(directory, doc.file, doc.sha256)
            _, path = store.blob(data)
            documents[pair.edge.evidence_id] = doc.model_copy(update={"file": path.as_posix()}).model_dump()
            cohorts[pair.edge.target.key].append(pair.edge.model_dump(mode="json"))
        for target, rows in cohorts.items():
            store.put("candidate:" + target, {"sample": rows, "source_counts": {"fixed_input": len(rows)},
                "deduplicated_pool": len(rows), "pool": [{"paper": x["paper"], "relations": x["relations"]} for x in rows]})
        for key, doc in documents.items():
            store.put("fixed_document:" + key, doc)
        if snapshots:
            with store.db:
                store.db.executemany("""INSERT OR IGNORE INTO fixed_cache VALUES (?, ?, ?, ?, ?)""",
                                     [(store.run, *row) for row in snapshots])
        store.put("representatives", [r.model_dump(mode="json") for r in representatives])
        if self.layer == "C":
            store.put("analysis_plan", list(documents))
        store.put("lab_input_installed", True)


def verified_bytes(directory, relative, expected):
    path = (directory / relative).resolve()
    if not path.is_relative_to(directory.resolve()):
        raise ValueError("Experiment files must be within the input directory")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Experiment snapshot hash mismatch")
    return data


def signature(settings: Settings, fixture: LabInput | None = None):
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in files("citationscope.prompts").iterdir() if p.name.endswith(".md")}
    try:
        repo = Path(__file__).resolve().parents[2]
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    modules = Path(__file__).parent
    code = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(modules.glob("*.py")))).hexdigest()
    return {
        "harness": settings.harness_version, "disabled": sorted(settings.harness_disable),
        "layer": fixture.layer if fixture else "A", "git_commit": commit, "source_sha256": code,
        "prompt_sha256": hashes, "tool_version": code,
        "input_sha256": hashlib.sha256(fixture.model_dump_json().encode()).hexdigest() if fixture else "",
        "model_parameters": {"disable_thinking": settings.disable_thinking, "timeout": settings.model_timeout,
                             "retries": settings.model_retries, "rpm": settings.openai_requests_per_minute,
                             "endpoint": str(settings.openai_base_url).split("?")[0]},
        "source_parameters": {"openalex_rpm": settings.openalex_requests_per_minute,
                              **({"citation_graph_limit":settings.citation_graph_limit} if settings.harness_version in {"V6.8", "V9.0", "V9.1"} else {}),
                              "retry_wait": settings.source_wait_seconds},
        "workers": settings.research_workers, "mixed_models": False,
    }


HUMAN = ("claim_precision", "reference_evidence_recall", "citation_attribution_accuracy", "evidence_faithfulness",
         "false_stop_rate", "false_positive_attribution_rate", "adoption_extension_accuracy", "identity_disambiguation_accuracy")


def fraction(n, d):
    return {"numerator": n, "denominator": d, "rate": n / d if d else None}


def metrics(store, cohorts, evidence, cases):
    from .entities import entity_counts, reconcile

    queries = [q for cohort in cohorts.values() for q in cohort.get("research_queries", []) if isinstance(q, dict)]
    success = {"SUCCESS", "EMPTY", "PARTIAL"}
    sources = defaultdict(set)
    leads, overlaps = 0, 0
    for key, cohort in cohorts.items():
        for lead in cohort.get("active_retrieval_leads", []):
            leads += 1
            overlaps += bool(lead["overlaps_graph"])
            for path in lead["paths"]:
                if not lead["overlaps_graph"]:
                    sources[path["source"]].add((key, lead["index"]))
    active = {r["evidence_id"]: r for r in store.events("active_lead_outcome")}
    history = store.events("research_result")
    traces = {r["evidence_id"]: r for r in history}
    actions = [s for trace in traces.values() for s in trace["steps"]]
    valid = [s for s in actions if not s.get("error")]
    tools = [s for s in actions if s.get("action") not in {"submit", "stop", "stop_review"}]
    positive = {case.evidence_id for case in cases}
    by_work = defaultdict(set)
    work_index, works = reconcile(evidence)
    for key in positive:
        by_work[evidence[key].target.key].add(work_index[key])
    claim_count = sum(len(row["claims"]) for key, row in traces.items() if key in evidence)
    review_returned = [row for row in traces.values() if row.get("review_returns")]
    revisions = store.events("claim_revision")
    revised = {r["previous"]["claim_id"] for r in revisions}
    prior_claims = {claim["claim_id"] for row in history for claim in row["claims"] if claim.get("claim_id")}
    retained = {claim["claim_id"] for row in traces.values() for claim in row["claims"] if claim.get("claim_id")}
    returned_new = [(row["evidence_id"], c) for row in review_returned for c in row["claims"]
                    if c.get("accepted_step", 0) > row.get("review_return_step", 0)]
    returned_findings = {(eid, c.get("finding_id")) for eid, c in returned_new}
    read_counts = Counter(str(o["status"]) for q in queries for o in q["observations"])
    http_events = store.events("http")
    model_events = store.events("llm")
    model_calls = [r for r in model_events if r.get("attempt")]
    rels = {key: value for key in evidence if (value := store.get("independence:" + key))}
    legacy_verified = {key for key, value in evidence.items() if value.status == Status.VERIFIED}
    verified = legacy_verified | {key for key, value in traces.items() if key in evidence and
                                  any(row.get("verification_status") == "VERIFIED" and
                                      row.get("attribution_scope") in {"unique", "decomposed"} for row in value["claims"])}
    coverage_rel = len(evidence)
    candidate_relations = sum(len(cohort.get("sample", [])) for cohort in cohorts.values())
    return {
        "protocol": store.get("research_config"),
        "retrieval": {"queries_proposed": len(queries) + len(store.events("retrieval_invalid_action")),
                      "query_success": fraction(sum(any(o["status"] in success for o in q["observations"]) for q in queries), len(queries)),
                      "executions": dict(read_counts), "source_contribution": {k: len(v) for k, v in sources.items()},
                      "qualified_leads": leads, "graph_overlap": fraction(overlaps, leads),
                      "new_unverified_candidates": leads - overlaps,
                      "new_confirmed_relations": sum(r["confirmed"] for r in active.values()),
                      "incremental_share_of_confirmed": fraction(sum(r["confirmed"] for r in active.values()), coverage_rel),
                      "new_high_value_works": len({work_index[key] for key in active.keys() & positive})},
        "documents": {"pdf": fraction(sum(bool(e.document) for e in evidence.values()), coverage_rel),
                      "candidate_relations": candidate_relations, "scheduled_relations": len(store.get("analysis_plan") or []),
                      "bibliography": fraction(sum(bool(e.reference) for e in evidence.values()),
                                               sum(bool(e.document) for e in evidence.values())),
                      "body_located": fraction(sum(bool(e.excerpts) for e in evidence.values()),
                                               sum(bool(e.document) for e in evidence.values())),
                      "end_to_end": fraction(len(verified), coverage_rel),
                      "legacy_label_resolution": fraction(len(legacy_verified), coverage_rel),
                      "resolved_of_located": fraction(len(verified), sum(bool(e.excerpts) for e in evidence.values()))},
        "agent": {"valid_tool_actions": fraction(sum(not s.get("error") for s in tools), len(tools)),
                  "duplicate_actions": fraction(sum("duplicate" in s.get("error", "") for s in actions), len(actions)),
                  "no_progress": fraction(sum(s.get("progress") == "NO_PROGRESS" for s in valid), len(valid)),
                  "retrieval_recovery": fraction(sum(len(q["observations"]) > 1 and q["observations"][-1]["status"] in success
                                                     for q in queries), sum(len(q["observations"]) > 1 for q in queries)),
                  "local_recovery": fraction(sum(bool(row.get("initial")) and row["evidence_id"] in verified for row in traces.values()),
                                             sum(bool(row.get("initial")) for row in traces.values())),
                  "stop_review_returns": fraction(len(review_returned), sum(any("completion_review" in s for s in t["steps"])
                                                                           for t in traces.values())),
                  "new_claims_after_review_return": len(returned_new),
                  "new_high_value_claims_after_review_return": len({(case.evidence_id, fid) for case in cases
                      for fid in case.supporting_finding_ids if (case.evidence_id, fid) in returned_findings}),
                  "step_limit": fraction(sum(r.get("reached_step_limit") is True or r["stop"] == "LIMIT_REACHED"
                                             for r in traces.values()), len(traces)),
                  "claim_revisions": len(revisions),
                  "unintentional_overwrites": len(prior_claims - retained - revised),
                  "stop_reasons": dict(Counter(r["stop"] for r in traces.values()))},
        "outcomes": {**entity_counts(evidence, cases, work_index, rels), "verified_claims": claim_count,
                     "high_value_per_target": {key: len(group) for key, group in by_work.items()},
                     "method_adoption_or_extension": sum(c["kind"] in {"METHOD_ADOPTION", "METHOD_EXTENSION"}
                         for key, row in traces.items() if key in evidence for c in row["claims"])},
        "runtime": {"http": dict(Counter(r["result"] for r in http_events)), "model_requests": len(model_calls),
                    "model_outcomes": dict(Counter(r["result"] for r in model_calls)),
                    "model_retries": sum(r["attempt"] > 1 for r in model_calls), "model_cache_hits": len(store.events("model_cache")),
                    "model_names": sorted({r["model"] for r in model_calls}), "mixed_models": len({r["model"] for r in model_calls}) > 1},
        "human_quality": {key: {"status": "PENDING_HUMAN_REVIEW", "value": None} for key in HUMAN},
        "work_index": work_index, "works": works, "independence": rels, "active_lead_outcomes": list(active.values()),
    }


def compare(paths):
    rows = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    if len({row["protocol"]["layer"] for row in rows}) != 1:
        raise ValueError("Compare runs in the same experiment layer")
    fields = ("layer", "model", "input_sha256", "model_parameters", "scope_sha256", "steps", "workers",
              "source_parameters")
    matched = all(all(row["protocol"].get(k) == rows[0]["protocol"].get(k) for k in fields) for row in rows)
    return {"matched_controls": matched, "comparisons": [
        {k: r[k] for k in ("protocol", "retrieval", "documents", "agent", "outcomes", "runtime", "human_quality")}
        for r in rows]}


def read_human_scores(path):
    """Offline, reviewer-signed metric observations for held-out sets."""
    import csv
    by_metric = defaultdict(dict)
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            metric = row.get("metric")
            if metric not in HUMAN or not row.get("reviewer", "").strip() or not row.get("case_id", "").strip():
                continue
            if row.get("numerator") not in {"0", "1"}:
                continue
            case, result = row["case_id"], int(row["numerator"])
            if case in by_metric[metric] and by_metric[metric][case] != result:
                raise ValueError(f"Conflicting human annotations for {metric}/{case}")
            by_metric[metric][case] = result
    return {name: {"status": "HUMAN_REVIEWED", **fraction(sum(rows.values()), len(rows))}
            for name, rows in by_metric.items()}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--human-scores", help="Optional held-out CSV with metric,case_id,numerator,reviewer")
    args = parser.parse_args()
    outcome = compare(args.paths)
    if args.human_scores:
        outcome["holdout_human_scores"] = read_human_scores(args.human_scores)
    print(json.dumps(outcome, ensure_ascii=False, indent=2))
