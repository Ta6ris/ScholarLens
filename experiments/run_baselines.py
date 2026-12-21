import sys
from concurrent.futures import ThreadPoolExecutor
from citationscope.models import Paper
from .common import cfg, System, goal, save, read
from citationscope.fulltext import try_links, known_links, fallback_links
from citationscope.pdf_tools import read_more, bind
from citationscope.models import normalized
import pymupdf


def generic(a):
    g = System(a)
    g.select()
    plan = (
        read(g.root / "plan.json")
        if a == "planner"
        else ("Use ReAct, observe then act." if a == "react" else "Choose your own investigation strategy.")
    )

    def choose(pair):
        i, rep = pair
        t = Paper.model_validate(rep["paper"])
        path = g.root / f"choices-{i}.json"
        if path.exists():
            return read(path)
        with g.session() as rt:
            works = rt.s.oa_pages(
                "cites:" + t.openalex_id.split("/")[-1], maximum=200, sort="cited_by_count:desc"
            )
            if len(works) < 20:
                works += rt.s.oa_pages(
                    "cites:" + t.openalex_id.split("/")[-1], maximum=200, sort="publication_date:desc"
                )
        pool = {normalized(p.title): p for p in works if p.year and t.year <= p.year <= cfg["to_year"]}
        candidates = list(pool.values())
        print(a, i, len(candidates), flush=True)
        cards = {
            str(j): [
                p.title,
                p.year,
                p.cited_by_count,
                [u.name for u in p.authors][:10],
                bool(p.pdf_links or p.arxiv_id),
                p.abstract[:270],
            ]
            for j, p in enumerate(candidates)
        }
        picks = []
        for j in range(7):
            data = dict(
                plan=plan,
                target=t.title,
                records={k: v for k, v in cards.items() if k not in picks},
                count=20 - len(picks),
            )
            data["stage"] = (
                "You already selected this target by the scholar. Records are OTHER authors citing it from OpenAlex. Shortlist candidates only, not claims. PDF verification follows separately. Return count IDs."
            )
            if a == "direct":
                data["scope"] = g.scope.model_dump(mode="json")
            if j >= 5:
                data["target_metadata"] = rep
                data["instruction"] = (
                    "Only rank provisional PDF download IDs. No claims or identity checks in this step. The target itself is never a candidate."
                )
            q = g.once(
                f"rank-{i}-{j}",
                goal
                + " Choose count distinct IDs for this publication. Records include title/year/citations/authors/PDF lead/abstract. JSON {ids:[],reason}.",
                data,
            )
            for x in q["ids"]:
                if str(x) in cards and str(x) not in picks and len(picks) < 20:
                    picks.append(str(x))
            if len(picks) == 20:
                break
        if len(picks) < 20 and len(candidates) < 20:
            with g.session() as rt:
                records = rt.s.oa("/works", search=t.title, per_page=10) or {}
                options = [(x["id"], x["display_name"], x.get("doi")) for x in records.get("results", [])]
                q = g.once(
                    f"expand-{i}",
                    goal
                    + " Choose additional OpenAlex IDs of the SAME target version family for citation search. JSON {ids:[]}.",
                    dict(target=rep, options=options),
                )
                for key, title, _ in options:
                    if key in q["ids"] and key != t.openalex_id:
                        for p in rt.s.oa_pages(
                            "cites:" + key.split("/")[-1], maximum=200, sort="cited_by_count:desc"
                        ):
                            if (
                                p.year
                                and t.year <= p.year <= cfg["to_year"]
                                and normalized(p.title) not in pool
                            ):
                                pool[normalized(p.title)] = p
                                candidates.append(p)
            if len(candidates) <= 20:
                picks = list(map(str, range(len(candidates))))
            else:
                for attempt in range(2):
                    remain = {str(j): p.title for j, p in enumerate(candidates) if str(j) not in picks}
                    q = g.once(
                        f"fill-{i}-{attempt}",
                        goal
                        + " Fill count open citation slots for PDF inspection only. Include weak background if needed. JSON {ids:[]}.",
                        dict(target=t.title, records=remain, count=20 - len(picks)),
                    )
                    for j in q["ids"]:
                        if str(j) in remain and str(j) not in picks and len(picks) < 20:
                            picks.append(str(j))
                    if len(picks) == 20:
                        break
        if len(picks) < 20 and len(candidates) >= 20:
            raise ValueError("incomplete ranking")
        selected = [
            dict(target=rep["paper"], paper=candidates[int(k)].model_dump(mode="json"), name=f"{i}-{n:02}")
            for n, k in enumerate(picks, 1)
        ]
        for n in range(len(selected) + 1, 21):
            selected.append(
                dict(target=rep["paper"], paper={"title": "unfilled"}, name=f"{i}-{n:02}", empty=True)
            )
        save(path, selected)
        return selected

    with ThreadPoolExecutor(3) as ex:
        jobs = sum(ex.map(choose, enumerate(g.select(), 1)), [])

    def one(job):
        name = job["name"]
        path = g.root / "results" / (name + ".json")
        if path.exists():
            return
        if job.get("empty"):
            save(path, dict(job, facts=[], trace=[], doc=None, status="no_record"))
            return
        p = Paper.model_validate(job["paper"])
        result = dict(job, facts=[], trace=[], doc=None)
        with g.session() as rt:
            tried = {}
            doc, _ = try_links(p, known_links(p), rt.s, tried)
            if not doc:
                doc, _ = try_links(p, fallback_links(p, rt.s), rt.s, tried)
            if not doc:
                save(path, dict(result, tried=tried, status="no_pdf"))
                return
            result["doc"] = doc.model_dump(mode="json")
            with pymupdf.open(g.root / "cache" / doc.file) as pdf:
                pages = {str(i + 1): x.get_text() for i, x in enumerate(pdf)}
            visible = [dict(page="1", text=pages["1"][:3500])]
            prompt = (
                goal
                + """ Investigate this relation. Choose tools JSON {next:"search",query:actual short literal from target or bibliography} for PDF search, {next:"page",query:page number}, or {next:"author",query:author name} for OpenAlex. You can search surname, acronym, or reference number separately. When ready or remaining=1 return JSON {next:"finish",identity, facts:[{intent,statement,evidence:[{page,quote}]}]}. Give all atomic claims with exact continuous quotes including target link and attribution. Intent adoption (method), extension (inherited plus changed), resource (weights, data or code), protocol, comparison, praise (explicit specific benefit), limitation, background. No speculative or third party credit."""
            )
            for turn in range(8):
                data = dict(
                    plan=plan,
                    target=job["target"]["title"],
                    abstract=job["target"]["abstract"][:1200],
                    authors=[z["name"] for z in job["target"]["authors"]],
                    citing=p.title,
                    page_count=len(pages),
                    visible=visible,
                    history=result["trace"],
                    remaining=8 - turn,
                )
                if a == "direct":
                    data["scope"] = g.scope.model_dump(mode="json")
                q = g.ask("generic", prompt, data)
                save(g.root / "turns" / name / f"{turn}.json", q)
                cmd = str(q.get("next", "finish"))
                term = str(q.get("query", ""))
                step = dict(action=cmd, query=term)
                result["trace"].append(step)
                if cmd == "finish" or turn == 7:
                    result["identity"] = q.get("identity")
                    result["raw"] = q.get("facts") or []
                    result["facts"] = [f for f in result["raw"] if not bind(f, pages, visible)]
                    break
                if cmd == "author":
                    response = rt.s.oa("/authors", search=term, per_page=3) or {}
                    step["result"] = [
                        [x["display_name"], x.get("summary_stats"), x.get("last_known_institutions")]
                        for x in response.get("results", [])
                    ]
                else:
                    hits = read_more((cmd + " " + term).strip(), pages)
                    for h in hits:
                        if h not in visible:
                            visible.append(h)
                    step["hits"] = len(hits)
            save(path, result)

    with ThreadPoolExecutor(10) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(generic, sys.argv[1:] or ["direct", "react", "planner"]))
