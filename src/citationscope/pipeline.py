"""Live research pipeline. No imports from benchmark runners or archived inputs."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace
from .models import Settings, Paper, Document, normalized
from .store import Store
from .http import Web
from .llm import Model
from .run_budget import RunBudget
from .scholarly import Scholarly
from .discovery import select_representatives
from . import pilot, inquiry, candidate_pool, distinctions, candidate_cards, reference_binding
from .citation_graph import save, read, digest

MODEL = "deepseek-v4.1-flash-1017"


def resolve_titles(titles, rows):
    keys = {}
    for title in titles:
        hits = [
            row
            for row in rows
            if normalized(title)
            in (normalized(row["paper"]["title"]), normalized(row["paper"]["title"].split(":")[0]))
        ]
        if not hits and len(normalized(title)) >= 5:
            hits = [
                row
                for row in rows
                if any(
                    "we " + verb + " " + normalized(title) + " "
                    in " " + normalized(row["paper"]["abstract"]) + " "
                    for verb in ("release", "introduce", "propose", "present")
                )
            ]
        if len(hits) != 1 or hits[0]["key"] in keys:
            raise ValueError(f"Missing or ambiguous publication: {title}")
        keys[hits[0]["key"]] = "用户指定调查范围 · " + title
    return keys


class Pipeline:
    def __init__(self, root, scope, settings=None):
        self.root = root
        self.scope = scope
        if scope.candidates_per_work > 84 or not scope.pilot_works:
            raise ValueError("Live research requires pilots and at most 84 investigations per target")
        self.settings = settings or Settings(harness_version="V9.8", openai_model=MODEL)
        self.settings = self.settings.model_copy(
            update=dict(citation_graph_limit=200, model_timeout=300, openai_requests_per_minute=36)
        )
        if not self.settings.llm_enabled or scope.research_sources:
            raise ValueError("Live research requires a model and no prior evidence")
        spec = dict(
            scope=scope.model_dump(mode="json"),
            model=self.settings.openai_model,
            version=self.settings.harness_version[1:],
            screen=84,
            graph=200,
            limit=8,
        )
        if not scope.directions:
            spec["scope"].pop("directions", None)
        if not scope.representative_titles:
            spec["scope"].pop("representative_titles", None)
        path = root / "scope.json"
        if path.exists() and read(path) != spec:
            raise ValueError("Scope changed. Use a new run ID.")
        if not path.exists():
            save(path, spec)
        self.http = RunBudget(scope.http_budget)
        self.llm = RunBudget(scope.llm_budget)
        with self.session() as rt:
            self.llm.calls = len(rt.store.events("llm"))
            self.http.calls = sum("attempt" in e for e in rt.store.events("http"))

    @contextmanager
    def session(self):
        store = Store(self.root / "cache", "live")
        web = Web(store, self.scope.http_budget, shared=self.http)
        model = Model(self.settings, store, self.scope.llm_budget, shared=self.llm)
        # Managed requests are cached by digest. Raise on account pause rather than falling back.
        model.resume_index = {}
        try:
            yield SimpleNamespace(store=store, web=web, model=model, s=Scholarly(web, self.settings))
        finally:
            web.client.close()
            store.close()

    def probe(self, row):
        with self.session() as rt:
            pilot.trial([row], self.scope, rt.s, rt.model, prepare_only=True)
            print("pilot", row["paper"]["title"][:65], self.llm.calls, flush=True)

    def select(self):
        path = self.root / "representatives.json"
        if path.exists():
            return read(path)
        scope = self.scope
        with self.session() as rt:
            s = rt.s
            profile, home = s.homepage(scope)
            aid, comparisons = s.resolve_scholar(scope, home)
            if not aid and comparisons and home:
                aid = inquiry.resolve(rt.model, s, scope, home, comparisons)
            save(
                self.root / "scholar.json",
                dict(profile=profile, author=aid, comparison=comparisons, home=len(home)),
            )
            print("scholar", aid, len(home), flush=True)
            works = s.target_works(scope, home, aid)
            print("publications", len(works), flush=True)
            if scope.directions:
                from .directions import rank

                if scope.representative_titles or len(scope.directions) != scope.representatives:
                    raise ValueError("Supply one direction per work without title overrides")
                records = [dict(paper=p.model_dump(mode="json"), attribution=a) for p, a in works]
                save(self.root / "publications.json", records)
                reps = []
                for i, focus in enumerate(scope.directions, 1):
                    rows = rank(records, scope, focus, rt.model)
                    if rt.model.blocked:
                        raise RuntimeError("selection paused")
                    save(self.root / f"focus-{i}.json", dict(focus=focus, rows=rows))
                    reps.append(dict(paper=rows[0]["paper"], reason=focus))
                if len({Paper.model_validate(z["paper"]).key for z in reps}) != len(reps):
                    raise ValueError("Overlapping direction winners")
                save(path, reps)
                print("selected", [x["paper"]["title"] for x in reps], flush=True)
                return reps
            if scope.representative_titles:
                from .discovery import representative_shortlist

                candidates = representative_shortlist(works, scope)
                save(self.root / "publications.json", candidates)
                keys = resolve_titles(scope.representative_titles, candidates)
                if len(keys) != scope.representatives:
                    raise ValueError("incomplete constrained portfolio")
                scope = scope.model_copy(update=dict(representative_overrides=keys))
                self.scope = scope

            def prepare(rows):
                with ThreadPoolExecutor(6) as pool:
                    list(pool.map(self.probe, rows))

            s.prepare_trials = prepare
            selected, ranking = select_representatives(works, scope, rt.model, s)
            save(self.root / "representative_ranking.json", ranking)
            if len(selected) != scope.representatives or rt.model.blocked:
                raise RuntimeError("incomplete selection")
            reps = [x.model_dump(mode="json") for x in selected]
            if scope.representative_titles:
                by_key = {Paper.model_validate(r["paper"]).key: r for r in reps}
                reps = [by_key[k] for k in keys]
            save(path, reps)
            print("selected", [x["paper"]["title"] for x in reps], flush=True)
            return reps

    def graph(self, item):
        from . import citation_graph, paper_versions, diversity

        i, rep = item
        path = self.root / f"graph-{i}.json"
        if path.exists():
            return read(path)
        t = Paper.model_validate(rep["paper"])
        with self.session() as rt:
            rt.sch = rt.s
            versions = [t] + paper_versions.versions(rt.s, t, rt.store)
            cohort = rt.store.get("candidate:" + t.key)
            if cohort:
                pairs = [(Paper.model_validate(r["paper"]), r["relations"]) for r in cohort["pool"]]
                counts = cohort["source_counts"]
            else:
                pairs, counts = rt.s.citations(t, self.scope)
            start = min(p.published or str(p.year or t.year) + "-01-01" for p in versions)
            d = dict(
                target=rep["paper"],
                versions=[p.model_dump(mode="json") for p in versions],
                start=start,
                pool=[],
                notes=[dict(initial=counts)],
                raw=[],
            )
            for paper, links in pairs[:60]:
                citation_graph.ingest(t, versions, [paper], d["pool"], " | ".join(links), 60, start, d["raw"])
            diversity.diversify(rt, d)
            candidate_pool.expand(rt, str(i), snapshot=d)
            d["pool"] = [
                x for x in d["pool"] if self.scope.from_year <= x["paper"]["year"] <= self.scope.to_year
            ]
            save(path, d)
            print("graph", i, len(d["pool"]), flush=True)
            return d

    def directory(self, graphs):
        import xml.etree.ElementTree as ET

        path = self.root / "directory.json"
        if path.exists():
            return read(path)
        db = {}
        with self.session() as rt:
            for soc, url in [("ACL", candidate_pool.ACL), ("ISCA", candidate_pool.ISCA)]:
                page = rt.web.get(url, soc)
                if page:
                    for name, year, aff, raw in candidate_pool.directory(page.data, soc):
                        db.setdefault(normalized(name), []).append(
                            dict(
                                name=name,
                                year=year,
                                affiliation=aff,
                                title=soc + " Fellow",
                                source=page.url,
                                snapshot=page.file,
                                raw=raw,
                            )
                        )
            site = rt.web.get("https://ellis.eu/sitemap.xml", "ELLIS", validate=ET.fromstring)
            urls = {e.text for e in ET.fromstring(site.data).iterfind(".//{*}loc")} if site else set()
            names = {a["name"] for d in graphs for row in d["pool"] for a in row["paper"]["authors"]}

            def person(name):
                url = "https://ellis.eu/person/" + normalized(name).replace(" ", "-")
                if url in urls:
                    with self.session() as worker:
                        page = worker.web.get(url, "ELLIS")
                    q = distinctions.ellis_claim(page.data, name) if page and page.url == url else None
                    if q:
                        return dict(q, source=url, snapshot=page.file)

            with ThreadPoolExecutor(4) as pool:
                for claim in pool.map(person, sorted(names)):
                    if claim:
                        db.setdefault(normalized(claim["name"]), []).append(claim)
        db.pop(normalized(self.scope.scholar), None)
        save(path, db)
        print("directory", len(db), flush=True)
        return db

    def preview(self, job):
        from . import citation_graph, diversity, preview
        from .fulltext import known_links, try_links, fallback_links

        i, d, x, db = job
        path = self.root / "previews" / f"{i}-{x['id']}.json"
        if path.exists():
            return read(path)
        with self.session() as rt:
            edge = citation_graph.edge_for(d, x)
            p = edge.paper
            tried = {}
            doc, blocks = try_links(p, known_links(p), rt.s, tried)
            if not doc:
                doc, blocks = try_links(p, fallback_links(p, rt.s), rt.s, tried)
            x.update(spans=[], doc=doc.model_dump(mode="json") if doc else None, tried=tried, people=[])
            if doc:
                blocks = reference_binding.appendix(blocks)
                loc, refs = reference_binding.resolve(blocks, edge.target)
                loc = diversity.rebound(rt.store, blocks, edge.target, loc)
                x.update(
                    reference=loc.reference.model_dump(mode="json") if loc.reference else None,
                    reason=loc.reason,
                    anchors=[dict(page=q.page, text=q.quote) for q in loc.excerpts],
                )
                if loc.reference and loc.excerpts:
                    preview.preview(x, loc, blocks, doc.sha256)
                    from .identity_verification import roster_people

                    x["people"] = roster_people(rt, edge, doc, db)
                    x["card"] = candidate_cards.card(
                        rt, d, x, db, scholar=self.scope.scholar, people=x["people"]
                    )
            save(path, x)
            return x

    def screen(self):
        with ThreadPoolExecutor(12) as pool:
            graphs = list(pool.map(self.graph, enumerate(self.select(), 1)))
            db = self.directory(graphs)
            jobs = []
            for i, d in enumerate(graphs, 1):
                rows = candidate_pool.shortlist(
                    d,
                    dict(screen=84, years=[self.scope.from_year, self.scope.to_year]),
                    db,
                    scholar=self.scope.scholar,
                )
                jobs.extend((i, d, x, db) for x in rows)
            for n, x in enumerate(pool.map(self.preview, jobs), 1):
                if n % 10 == 0:
                    print("screened", n, len(jobs), flush=True)

    def rank(self, i):
        import random

        path = self.root / f"rank-{i}.json"
        if path.exists():
            return read(path)
        d = read(self.root / f"graph-{i}.json")
        rows = [read(p) for p in sorted((self.root / "previews").glob(f"{i}-*.json"))]
        if len(rows) != min(84, len(d["pool"])):
            raise RuntimeError(f"incomplete preview {i}")
        cards = [x["card"] for x in rows if x.get("card")]
        n = self.scope.candidates_per_work
        if len(cards) < n:
            # Keep missing evidence explicit. Never pad with unconfirmed search leads.
            cards.extend(
                dict(
                    id=x["id"],
                    title=x["paper"]["title"],
                    abstract=x["paper"]["abstract"][:420],
                    passages=[],
                    anchors=0,
                    distinctions=[],
                    gap=x.get("reason", "no PDF"),
                )
                for x in rows
                if not x.get("card") and any(not s.endswith("lead") for s in x["sources"])
            )
        ids = {x["id"] for x in cards}
        if len(ids) < n:
            raise RuntimeError(f"insufficient relations {i}: {len(ids)}")
        random.Random(self.scope.seed).shuffle(cards)
        payload = dict(target=d["target"]["title"], abstract=d["target"]["abstract"], count=n, cards=cards)
        save(self.root / f"cards-{i}.json", payload)
        with self.session() as rt:
            from .ranking import select

            result = select(payload, rt.model)
            save(path, result)
            return result

    def nominate(self, i):
        path = getattr(self, "arm_root", self.root) / f"leads-{i}.json"
        if path.exists():
            return read(path)
        db = read(self.root / "directory.json")
        authors = {}
        for cid in self.rank(i)["ids"]:
            for a in self.row(i, cid)["paper"]["authors"]:
                name = a["name"]
                if normalized(name) != normalized(self.scope.scholar):
                    authors[name] = dict(
                        orgs=a["affiliations"], roster=[h["title"] for h in db.get(normalized(name), [])]
                    )
        with self.session() as rt:
            if len(authors) > 64:
                chunks = [
                    rt.model.ask("identity_search", dict(authors=dict(list(authors.items())[j : j + 64])))
                    for j in range(0, len(authors), 64)
                ]
                result = (
                    dict(actions=[a for chunk in chunks for a in chunk["actions"]])
                    if all(chunk and isinstance(chunk.get("actions"), list) for chunk in chunks)
                    else None
                )
            else:
                result = rt.model.ask("identity_search", dict(authors=authors))
            if not result or not isinstance(result.get("actions"), list):
                if rt.model.blocked:
                    raise RuntimeError("identity planning failed")
                save(self.root / f"identity_gap-{i}.json", dict(status="nomination unavailable; roster only"))
                result = dict(actions=[])
            actions = [
                a
                for a in result["actions"]
                if isinstance(a, dict)
                and a.get("author") in authors
                and a.get("tool") in {"search_author_profile", "lookup_distinction"}
            ][:15]
            save(path, actions)
            return actions

    def row(self, i, cid):
        return read(self.root / "previews" / f"{i}-{cid}.json")

    def order(self):
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(self.nominate, range(1, self.scope.representatives + 1)))

    def investigate(self, job, *, destination=None, reader=None):
        import pymupdf
        from . import citation_graph, live_identity, entities
        from .high_value import linked_profiles

        i, n, cid = job
        name = f"{i}-{n:02}"
        destination = destination or self.root
        path = destination / "results" / (name + ".json")
        x = self.row(i, cid)
        if path.exists():
            if read(path)["preview"] != digest(x):
                raise ValueError("changed preview")
            return
        d = read(self.root / f"graph-{i}.json")
        edge = citation_graph.edge_for(d, x)
        record = dict(
            name=name,
            cid=cid,
            target=edge.target.title,
            citing=edge.paper.title,
            preview=digest(x),
            facts=[],
            trace=[],
            credentials=[],
        )
        if not x["doc"]:
            save(path, dict(record, status="unavailable"))
            return
        doc = Document.model_validate(x["doc"])
        pdf = self.root / "cache" / doc.file
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != doc.sha256:
            raise ValueError("changed PDF")
        with pymupdf.open(pdf) as f:
            pages = {str(k + 1): p.get_text() for k, p in enumerate(f)}
        people = {q["author_position"]: q for q in x["people"]}
        db = read(self.root / "directory.json")
        actions = {normalized(q["author"]): q for q in self.nominate(i)}
        with self.session() as rt:
            audit = destination / "identities" / (name + ".json")
            if not audit.exists():
                checks = []
                for pos, a in enumerate(edge.paper.authors, 1):
                    key = normalized(a.name)
                    if key == normalized(self.scope.scholar) or (key not in db and key not in actions):
                        continue
                    found, check = live_identity.lookup(rt, edge, doc, pages["1"], pos, db, actions.get(key))
                    for q in found:
                        if pos not in people:
                            people[pos] = linked_profiles(dict(people=[q]))[0]
                        elif q["distinctions"][0]["title"] not in {
                            r["title"] for r in people[pos]["distinctions"]
                        }:
                            people[pos]["distinctions"].extend(q["distinctions"])
                    check["verified"] = pos in people
                    checks.append(check)
                save(audit, dict(pdf=doc.sha256, checks=checks, people=list(people.values())))
            identity = read(audit)
            if identity["pdf"] != doc.sha256:
                raise ValueError("changed identity material")
            record["credentials"] = identity["people"]
            scholar = self.scope.model_dump(mode="json")
            scholar.update(
                openalex_id=read(self.root / "scholar.json")["author"], configured_orcid=self.scope.orcid
            )
            record["independence"] = entities.independence(edge, scholar, pages["1"])
            anchors = x.get("anchors", [])[:15]
            seen = list(dict.fromkeys(str(q["page"]) for q in anchors))
            initial = [dict(page=k, text=pages[k][:8000]) for k in (seen or ["1"])[:3] if k in pages]
            initial.extend(
                q
                for q in anchors
                if not any(str(q["page"]) == str(m["page"]) and q["text"] in m["text"] for m in initial)
            )
            info = dict(
                target=edge.target.title,
                citing=edge.paper.title,
                reference=x.get("reference"),
                contribution=edge.target.abstract[:1400],
                anchors=anchors,
                initial=initial,
                page_count=len(pages),
                authors=[a.name for a in edge.paper.authors],
                target_authors=[a.name for a in edge.target.authors],
                credentials=record["credentials"],
                independence=record["independence"],
            )
            if self.scope.representative_titles:
                info["focus_name"] = self.scope.representative_titles[i - 1]

            def invoke(turn, prompt, data):
                response = rt.model.ask("reader98", data, experiment_prompt=prompt)
                if response is None:
                    raise RuntimeError(f"paused {name} turn {turn + 1}")
                save(
                    destination / "turns" / name / f"{turn}.json",
                    dict(input_hash=digest(data), response=response),
                )
                return response

            if reader:
                result = reader(info, pages, rt.model, destination / name)
            else:
                from .investigator import run

                result = run(info, pages, invoke)

            save(path, dict(record, **result, status="investigated"))
            print(name, len(result["facts"]), len(result["trace"]), len(record["credentials"]), flush=True)

    def investigate_all(self):
        jobs = [
            (i, n, cid)
            for i in range(1, self.scope.representatives + 1)
            for n, cid in enumerate(self.rank(i)["ids"], 1)
        ]
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(self.investigate, jobs))

    def audit(self):
        from .verification import evaluate

        evaluate(self)

    def run(self, phase="run"):
        from .export import report

        if phase in ("run", "discover") and not all(
            (self.root / f"leads-{i}.json").exists() for i in range(1, self.scope.representatives + 1)
        ):
            self.select()
            self.screen()
            self.order()
        if phase != "discover":
            self.investigate_all()
            self.audit()
            return report(self.root)
