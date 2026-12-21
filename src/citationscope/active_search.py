"""Model-directed queries, durable cooldown retries and candidate provenance."""

import time

from .models import Author, Citation, Paper, normalized
from .retrieval import Retrieval
from .source_health import ToolStatus

TRANSIENT = {ToolStatus.RATE_LIMITED, ToolStatus.TIMEOUT, ToolStatus.SOURCE_UNAVAILABLE}


def expand(model, scholarly, scope, target, cohort):
    from .discovery import author_overlap

    tools = Retrieval(scholarly)
    store = model.store
    state_key = "retrieval:" + target.key
    state = store.get(state_key) or {"queries": [], "leads": [], "selected": [], "finished": False}
    matches = scholarly.matches_work
    graph = [
        Paper.model_validate(x["paper"])
        for x in cohort["pool"]
        if x["relations"] != ["research_search_unverified"]
    ]

    joint = True
    if joint and not state["leads"] and not state["finished"]:
        from .paper_versions import shortlist

        for p in shortlist(graph, target, 80):
            state["leads"].append(
                dict(
                    index=len(state["leads"]),
                    paper=p.model_dump(mode="json"),
                    paths=[{"source": "citation_graph"}],
                )
            )

    def execute(row):
        result = tools.search(
            row["source"],
            row["query"],
            operation=row.get("operation", "search_papers_by_query"),
            author=row.get("author", ""),
        )
        public = result.model_dump(mode="json", exclude={"results"})
        row["observations"].append(public)
        row["ready_at"] = (
            time.time() + (result.retry_after or 10)
            if result.status in TRANSIENT and len(row["observations"]) == 1
            else None
        )
        qualified = 0
        for raw in result.results:
            paper = Paper.model_validate(raw)
            if model.settings.mechanism("entities"):
                from .entities import identify_record

                paper = identify_record(paper)
                raw = paper.model_dump(mode="json")
            if not scholarly.eligible_citing(paper, target, scope):
                continue
            qualified += 1
            lead = next((x for x in state["leads"] if matches(Paper.model_validate(x["paper"]), paper)), None)
            if lead is None:
                lead = {"index": len(state["leads"]), "paper": raw, "paths": []}
                state["leads"].append(lead)
            path = {
                "source": row["source"],
                "query": row["query"],
                "question": row["question"],
                "provenance": public["provenance"],
            }
            if path not in lead["paths"]:
                lead["paths"].append(path)
        store.put(state_key, state)
        store.event(
            "retrieval_query",
            {
                **public,
                "target": target.key,
                "question": row["question"],
                "retry": len(row["observations"]) > 1,
                "qualified": qualified,
            },
        )

    def retry_ready():
        retried = False
        for row in state["queries"]:
            if row["ready_at"] is not None and row["ready_at"] <= time.time() and store_budget():
                if tools.catalog().get(row["source"], {}).get("available"):
                    execute(row)
                    retried = True
        return retried

    def store_budget():
        return scholarly.web.cache_only or scholarly.web.calls < scholarly.web.budget

    retried = retry_ready()
    if retried:
        state["finished"] = False
    for _ in range(8):
        if state["finished"]:
            break
        health = tools.catalog()
        choices = [name for name, value in health.items() if value["available"]]
        observed_authors = [author for paper in graph[:12] for author in paper.authors[:4]]
        observed_authors.extend(
            Author.model_validate(author)
            for lead in state["leads"][:120]
            for author in lead["paper"]["authors"][:5]
        )
        reply = model.ask(
            "retrieval_research",
            {
                "target": target.model_dump(
                    mode="json", include={"title", "abstract", "topic", "work_type", "pdf_links"}
                ),
                "goal": (
                    f"Choose up to {scope.candidates_per_work} distinct citing works from the combined graph and search "
                    "results. Search additional directions if needed. Prefer independent, accessible technical "
                    "adoption, extension, explicit evaluation and implementation reuse over incidental mentions. "
                    "Avoid duplicates, surveys without original work, and self citations when possible. "
                    "Return your best indices in priority order. A preprint counts as the same work."
                    if joint
                    else "Find plausible citing papers and follow their technical and author clues"
                ),
                "graph_candidates": [
                    {
                        "title": p.title,
                        "authors": [a.model_dump(include={"name", "openalex_id"}) for a in p.authors[:4]],
                    }
                    for p in graph[:12]
                ],
                "reverse_author_search": model.settings.mechanism("people"),
                "available_sources": choices,
                "source_health": health,
                "remaining": max(0, 6 - len(state["queries"])),
                "observations": state["queries"][-6:],
                "action_feedback": state.get("last_error", ""),
                "results": [
                    {
                        "index": x["index"],
                        "title": x["paper"]["title"],
                        "abstract": x["paper"]["abstract"][:350],
                        "authors": [
                            {k: a[k] for k in ("name", "openalex_id")} for a in x["paper"]["authors"][:5]
                        ],
                        **(
                            {
                                "full_text_hint": bool(x["paper"]["pdf_links"] or x["paper"]["arxiv_id"]),
                                "year": x["paper"]["year"],
                            }
                            if joint
                            else {}
                        ),
                        "paths": [p["source"] for p in x["paths"]],
                    }
                    for x in state["leads"][:120]
                ],
            },
        )
        if not reply:
            break
        action = reply.get("action")
        if action in {"select", "stop"}:
            indices = reply.get("indices")
            if action == "select" and isinstance(indices, list):
                state["selected"] = list(
                    dict.fromkeys(i for i in indices if type(i) is int and 0 <= i < len(state["leads"]))
                )[: scope.candidates_per_work]
            state["finished"] = True
            state["reason"] = str(reply.get("reason", ""))[:400]
            break
        if action == "wait":
            pending = [r["ready_at"] for r in state["queries"] if r["ready_at"] is not None]
            delay = max(0, min(pending) - time.time()) if pending else None
            if delay is not None and delay <= model.settings.source_wait_seconds and store_budget():
                time.sleep(delay)
                if retry_ready():
                    continue
            break
        q = " ".join(str(reply.get("query", ""))[:240].split())
        source = reply.get("source")
        operation = reply.get("operation", "search_papers_by_query")
        author = (
            str(reply.get("author", ""))[:120].strip() if operation == "search_author_publications" else ""
        )
        valid_operation = operation == "search_papers_by_query" or (
            operation == "search_author_publications"
            and model.settings.mechanism("people")
            and source in ("openalex", "crossref", "dblp")
            and bool(author)
            and any(
                normalized(author.rsplit("/", 1)[-1])
                == normalized(a.openalex_id.rsplit("/", 1)[-1] if source == "openalex" else a.name)
                for a in observed_authors
            )
        )
        if (
            len(state["queries"]) >= 6
            or action != "search"
            or not isinstance(source, str)
            or source not in choices
            or not valid_operation
            or len(q) < 2
            or not store_budget()
            or any(
                r["source"] == source
                and normalized(r["query"]) == normalized(q)
                and normalized(r.get("author", "")) == normalized(author)
                for r in state["queries"]
            )
        ):
            store.event(
                "retrieval_invalid_action",
                {"target": target.key, "action": str(action)[:40], "source": str(source)[:40], "query": q},
            )
            state["last_error"] = "Choose an available source and a new query, or select/stop."
            continue
        row = {
            "source": source,
            "query": q,
            "question": str(reply.get("question", ""))[:350],
            "operation": operation,
            "author": author,
            "observations": [],
            "ready_at": None,
        }
        state["queries"].append(row)
        execute(row)

    for lead in state["leads"]:
        lead["overlaps_graph"] = any(matches(Paper.model_validate(lead["paper"]), p) for p in graph)
    store.put(state_key, state)
    selected = [state["leads"][i] for i in state["selected"]]
    graph_rows = [
        (Paper.model_validate(x["paper"]), x["relations"])
        for x in cohort["pool"]
        if x["relations"] != ["research_search_unverified"]
    ]
    candidates = []
    for lead in selected:
        paper = Paper.model_validate(lead["paper"])
        graph_match = next(((p, paths) for p, paths in graph_rows if matches(p, paper)), None)
        paper, relations = graph_match or (paper, ["research_search_unverified"])
        candidates.append(
            Citation(
                target=target,
                paper=paper,
                relations=relations,
                sample_reason=("图谱自主选择：" if joint and graph_match else "主动检索线索：")
                + state.get("reason", ""),
                author_overlap=author_overlap(target, paper),
            )
        )
    base = cohort.setdefault(
        "citation_graph_candidates",
        [x for x in cohort["sample"] if x["relations"] != ["research_search_unverified"]],
    )
    cohort["active_retrieval_leads"] = state["leads"]
    cohort["research_queries"] = state["queries"]
    cohort["retrieval_finished"] = state["finished"]
    sample = {e.evidence_id: e.model_dump(mode="json") for e in candidates}
    for row in base:
        sample.setdefault(Citation.model_validate(row).evidence_id, row)
    rows = list(sample.values())
    if joint:
        unique = {}
        for row in rows:
            p = Paper.model_validate(row["paper"])
            key = (normalized(p.title), normalized(p.authors[0].name) if p.authors else p.key)
            unique.setdefault(key, row)
        rows = list(unique.values())
    cohort["sample"] = rows if scope.all_candidates else rows[: scope.candidates_per_work]
    return cohort
