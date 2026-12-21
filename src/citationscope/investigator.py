"""Single investigator with persistent original observations and local binding."""

from .intents import RUBRIC
from .observation import material, index_pages, resolve
from .pdf_tools import norm, INTENTS
from .fact_matching import duplicate

TASK = (
    RUBRIC
    + """
Find all distinct supported citation purposes. Inspect continuations, especially cause, benefit and pronoun-linked actions. Check unresolved target mentions if they could change the result. No credit by association. Group repeated comparisons. Never treat a survey's third-party report as use by the survey.
Choose JSON {"next":"page","query":3,"gap":"specific question"} or next="search" with query copied as an actual short literal phrase, or {"next":"finish","facts":[{"intent":"background","statement":"one self-contained claim","ids":["P2S1"]}],"identity":"","coverage":"","gap":""}. Link multiple IDs as needed, include attribution and the target link. Report all supported actions at finish. Stop when sufficient, exhausted or remaining=1. During repair submit only corrected rejected items. Do not invent evidence or use bibliography alone."""
)


def neighbors(spans, keys):
    order = list(spans)
    return {
        j
        for i, k in enumerate(order)
        if k in keys
        for j in order[max(0, i - 1) : i + 3]
        if spans[j]["page"] == spans[k]["page"]
    }


def run(info, pages, call, arm="full"):
    memoryless = arm == "memory"
    fixed = arm == "planning"
    plain = arm == "grounding"
    base = {
        k: v
        for k, v in info.items()
        if k not in ("anchors", "initial", "contribution_types", "reference", "focus_name")
    }
    if arm == "observation":
        spans = index_pages(pages)
        seen = set(list(spans)[:6])
        agenda = []
    else:
        spans, anchors, hints = material(info, pages)
        seen = neighbors(spans, anchors)
        base.update(reference=info.get("reference"), mentions=hints)
        agenda = list(
            dict.fromkeys([str(v["page"]) for v in info["anchors"]] + [str(v["page"]) for v in hints])
        )
    schedule = [p for p in agenda if any(k not in seen and v["page"] == p for k, v in spans.items())][:2]
    prompt = TASK
    if plain:
        prompt = prompt.replace(
            '"ids":["P2S1"]', '"evidence":[{"page":2,"quote":"exact continuous original text"}]'
        ).replace("Link multiple IDs", "Link multiple quotes")
    trace, saved = [], []
    repair = None
    for i in range(8):
        visible = {k: v for k, v in spans.items() if k in seen}
        data = dict(
            base,
            visible=list(visible.values()) if plain else visible,
            remaining=8 - i,
            history=[(t["action"], t["query"], t["added"]) for t in trace],
            partially_read=[
                p for p in agenda if any(k not in seen and v["page"] == p for k, v in spans.items())
            ],
        )
        if memoryless:
            # Keep only static task inputs and this observation. No prior actions,
            # dynamic coverage map, saved facts or rejected payloads.
            data.pop("history")
            if i:
                data.pop("partially_read")
        if repair:
            data["repair"] = repair
        instruction = prompt
        if memoryless:
            instruction = (
                instruction.split("During repair")[0]
                + " Only the current observation is available. Each tool result replaces it. On validation error submit the entire report again from current visible IDs."
            )
        if fixed:
            instruction += (
                " Observe only; return JSON {gap}. Reading is scheduled."
                if i < len(schedule)
                else " Return final report now."
            )
        q = call(i, instruction, data)
        action = q.get("next")
        term = str(q.get("query", "")).strip()
        if fixed:
            action, term = ("page", schedule[i]) if i < len(schedule) else ("finish", "")
        step = dict(
            action=action or "missing",
            query=term,
            visible=list(visible),
            gap=q.get("gap") or "",
            coverage=q.get("coverage") or "",
            errors=[],
            added=0,
        )
        trace.append(step)
        if action not in ("search", "page") or i == 7 or repair:
            raw = q.get("facts")
            if not isinstance(raw, list) or action != "finish":
                step["errors"].append("expected finish and facts")
            for f in raw if isinstance(raw, list) else []:
                if plain:
                    # No quote matching or online receipts. Preserve even fabricated quotes for external scoring.
                    if isinstance(f, dict) and f.get("intent") in INTENTS and f.get("statement"):
                        if not any(duplicate(f, old) for old in saved):
                            saved.append(
                                dict(
                                    intent=f["intent"],
                                    statement=f["statement"],
                                    evidence=f.get("evidence") or [],
                                )
                            )
                    continue
                fact, error = resolve(f, visible)
                if error:
                    step["errors"].append([f, error])
                elif not any(duplicate(fact, old) for old in saved):
                    saved.append(fact)
            if not plain and step["errors"] and not repair and i < 7:
                repair = dict(rejected=step["errors"], accepted=[z["statement"] for z in saved])
                if memoryless:
                    repair = dict(
                        errors=[str(e[1]).split(":")[0] if isinstance(e, list) else e for e in step["errors"]]
                    )
                    saved.clear()
                continue
            step["stop"] = "incomplete" if step["errors"] else "complete"
            break
        if action == "page":
            new = [k for k, v in spans.items() if v["page"] == term and (memoryless or k not in seen)][:40]
        else:
            hits = [k for k, v in spans.items() if len(norm(term)) >= 3 and norm(term) in norm(v["quote"])][
                :18
            ]
            new = neighbors(spans, hits) if arm != "observation" else hits
        step["added"] = len(set(new) - seen)
        if memoryless:
            seen = set(new)
        else:
            seen.update(new)
    return dict(facts=saved, trace=trace, identity=q.get("identity", ""))
