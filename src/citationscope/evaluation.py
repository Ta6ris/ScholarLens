from __future__ import annotations

import csv
import json
from argparse import ArgumentParser
from pathlib import Path

from .models import Kind

FUNCTIONS = {kind.function for kind in Kind if kind != Kind.UNKNOWN}


def metrics(tp: int, fp: int, fn: int) -> dict:
    return {
        "true_positive": tp, "false_positive": fp, "false_negative": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
    }


def evaluate(run: Path, annotations: Path) -> dict:
    candidate_ids = {json.loads(line)["evidence_id"]
                     for line in (run / "candidates.jsonl").read_text(encoding="utf-8").splitlines()}
    predictions = {row["evidence_id"]: row for row in json.loads((run / "evidence.json").read_text(encoding="utf-8"))}
    locations: list[tuple[bool, bool]] = []
    semantics: list[tuple[set[str], set[str]]] = []
    seen: set[str] = set()
    pending = 0
    with annotations.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = row["evidence_id"]
            if key in seen or key not in candidate_ids:
                raise ValueError(f"重复或未知样本：{key}")
            seen.add(key)
            if row["review_status"] != "human_verified":
                pending += 1
                continue
            if not row["reviewer"].strip() or row["located"] not in {"yes", "no"}:
                raise ValueError(f"{key} 缺少审核者或明确定位标签")
            expected = row["located"] == "yes"
            predicted = predictions.get(key) or {}
            pages = {int(page) for page in row["pages"].split("|") if page.strip()}
            if expected and (not pages or not row["anchor"].strip() or min(pages) < 1):
                raise ValueError(f"{key} 缺少核查过的页码或引用锚点")
            excerpts = predicted.get("excerpts") or []
            # Page and anchor must belong to the same predicted excerpt.
            found = any(pages.intersection(range(span["page"], (span.get("end_page") or span["page"]) + 1))
                        and row["anchor"].strip().casefold() in span["quote"].casefold() for span in excerpts)
            if expected and excerpts and not found:
                locations.append((True, False))  # a wrong position is a false prediction and a miss
            locations.append((found if expected else bool(excerpts), expected))
            labels = {value.strip() for value in row["citation_functions"].split("|") if value.strip()}
            if labels and (not expected or not labels <= FUNCTIONS or not row["original_quote"].strip()):
                raise ValueError(f"{key} 的用途标签或人工原文不完整")
            if labels:
                actual = {Kind(value).function for value in predicted.get("labels", [])}
                semantics.append((actual, labels))

    def location_score() -> dict | None:
        if not locations:
            return None
        return metrics(sum(pred and gold for pred, gold in locations),
                       sum(pred and not gold for pred, gold in locations),
                       sum(gold and not pred for pred, gold in locations))

    def semantic_score() -> dict | None:
        if not semantics:
            return None
        return metrics(sum(len(pred & gold) for pred, gold in semantics),
                       sum(len(pred - gold) for pred, gold in semantics),
                       sum(len(gold - pred) for pred, gold in semantics))

    return {
        "sample_size": len(seen), "pending_human_review": pending, "human_verified": len(seen) - pending,
        "location": location_score(), "semantic_micro": semantic_score(), "semantic_gold_count": len(semantics),
        "status": "evaluated" if len(seen) > pending else "awaiting_human_annotations",
    }


def evaluate_impact(run: Path, annotations: Path) -> dict:
    evidence = {row["evidence_id"]: row for row in json.loads((run / "evidence.json").read_text(encoding="utf-8"))}
    cases = run / "high_value_evidence.json"
    supporting = None
    if cases.is_file():
        supporting = {(row["evidence_id"], finding_id)
                      for row in json.loads(cases.read_text(encoding="utf-8"))
                      if row["evidence_type"] == "SUBSTANTIVE_POSITIVE_IMPACT"
                      for finding_id in row["supporting_finding_ids"]}
    indexes = {}
    for task, filename, field in (("person", "important_people.json", "person_id"),
                                  ("team", "important_teams.json", "team_id")):
        rows = json.loads((run / filename).read_text(encoding="utf-8"))
        indexes[task] = {(row["evidence_id"], row[field]) for row in rows if row["status"] == "VERIFIED"}
    positive = {"POSITIVE_EVALUATION", "METHOD_ADOPTION", "METHOD_EXTENSION"}
    stats = {task: [0, 0, 0, 0] for task in ("impact", "person", "team", "quote")}
    pending = 0
    with annotations.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if not row["reviewer"].strip() or not row["gold"].strip():
                pending += 1
                continue
            task, key = row["task"], row["evidence_id"]
            if task not in {"impact", "person", "team"} or row["gold"] not in {"yes", "no"}:
                raise ValueError(f"Invalid impact annotation for {key}")
            record = evidence.get(key) or {}
            findings = [finding for finding in record.get("findings", [])
                        if finding.get("citation_function") in positive and (supporting is None
                            or (key, finding.get("finding_id")) in supporting)]
            actual = (bool(findings) if task == "impact" else (key, row["subject_id"]) in indexes[task])
            expected = row["gold"] == "yes"
            counts = stats[task]
            counts[0] += actual and expected
            counts[1] += actual and not expected
            counts[2] += expected and not actual
            counts[3] += not actual and not expected
            if task == "impact" and expected and findings:
                span_pages = {span["span_id"]: span["page"] for span in record.get("excerpts", [])}
                quote = row["verbatim"].strip()
                if not quote or not row["page"]:
                    raise ValueError(f"Missing reviewed verbatim evidence for {key}")
                matches = any(quote in finding["evidence_span"] and str(span_pages.get(finding["span_id"])) == row["page"]
                              for finding in findings)
                stats["quote"][0 if matches else 1] += 1
    result = {"pending_human_review": pending}
    for task, (tp, fp, fn, tn) in stats.items():
        n = tp + fp + fn + tn
        result[task] = {"reviewed": n, "accuracy": (tp + tn) / n if n else None,
                        **metrics(tp, fp, fn)}
    return result


def main() -> None:
    parser = ArgumentParser(description="Evaluate a run against independently human-reviewed labels.")
    parser.add_argument("run", type=Path)
    parser.add_argument("annotations", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--impact", action="store_true")
    args = parser.parse_args()
    evaluator = evaluate_impact if args.impact else evaluate
    result = json.dumps(evaluator(args.run, args.annotations), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(result + "\n", encoding="utf-8")
    else:
        print(result)


if __name__ == "__main__":
    main()
