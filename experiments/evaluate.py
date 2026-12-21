import sys, hashlib
from concurrent.futures import ThreadPoolExecutor
from citationscope.models import Paper
from citationscope.citation_graph import digest
from pathlib import Path
from .common import (
    root as out,
    root,
    cfg,
    Pipeline,
    Settings,
    MODEL,
    Scope,
    read,
    save,
    systems,
    pairs,
    fixture,
    pdf_path,
)
from citationscope.intents import RUBRIC


def corpus(arms):
    for a, *row in cases(arms):
        yield (a if a in ("react", "planner") else "98" + a, *row)


from citationscope.pdf_tools import INTENTS, norm
from citationscope.diversity import alias
import re, pymupdf, collections


def cases(arms):
    inputs = fixture()
    for a in arms:
        paths = sorted((root / ("main" if a == "full" else a) / "results").glob("*.json"))
        assert len(paths) == 60, (a, len(paths))
        for p in paths:
            q = read(p)
            i = p.name[0]
            base = root / ("main" if a == "full" else a)
            if a in pairs:
                x = inputs[p.stem]
                t = x["target"]
            elif a in systems[1:]:
                t = q["target"]
                x = q
            else:
                t = read(base / f"graph-{i}.json")["target"]
                x = read(base / f"previews/{i}-{q['cid']}.json")
            doc = x["doc"]
            key = digest([norm(t["title"]), doc["sha256"] if doc else x["paper"]["title"]])[:20]
            yield (
                a,
                p.stem,
                key,
                t,
                x["paper"],
                (pdf_path(doc) if a in pairs else base / "cache" / doc["file"]) if doc else None,
                q,
                doc,
            )


def pages_of(pdf, doc):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == doc["sha256"]
    with pymupdf.open(pdf) as f:
        return {str(i + 1): p.get_text() for i, p in enumerate(f)}


def source(t, pages):
    name = t["authors"][0]["name"].split()[-1]
    terms = [re.escape(name) + r".{0,40}" + str(t["year"])]
    for term in (alias(Paper.model_validate(t)), t["title"].split(":")[0]):
        if term and len(term) > 2:
            terms.append(re.escape(term).replace("-", r"[-\s]?"))
    biblio = []
    for p, v in pages.items():
        for m in re.finditer(r"(?m)^(?:\[(\d+)\]|(\d+)\.)\s+", v):
            block = v[m.start() : m.start() + 500]
            if norm(t["title"])[:40] in norm(re.split(r"\n(?:\[\d+\]|\d+\.)\s+", block)[0]):
                terms.append(r"\[[^\]]{0,25}\b" + (m[1] or m[2]) + r"\b")
                biblio.append([p, block])
    hits = []
    for p, v in pages.items():
        end = 0
        for m in re.finditer("|".join(terms), v, re.I):
            if m.start() < end:
                continue
            end = m.end() + 820
            hits.append([p, v[max(0, m.start() - 550) : end]])
    return dict(
        target=t["title"],
        year=t["year"],
        author=name,
        references=biblio[:2],
        passages=hits[:16] + (hits[-2:] if len(hits) > 18 else hits[16:]),
    )


def valid(e, pages):
    return (
        isinstance(e, dict)
        and len(norm(e.get("quote", ""))) >= 10
        and norm(e["quote"]) in norm(pages.get(str(e.get("page")), ""))
    )


def validate(f, pages):
    return bool(f.get("evidence")) and all(valid(e, pages) for e in f["evidence"])


silver = (
    RUBRIC
    + """
Independently reconstruct the COMPLETE set of distinct citation intents from PDF passages. Include both ordinary and high-value intents, look for author-year and numeric references. Identify actual current work vs reported third-party. No evidence from bibliography alone. Return JSON {findings:[{intent,page,quote}]}. For each supported label supply a short exact continuous original substring (15-180 characters) and physical PDF page. Empty findings if no reliable link."""
)
audit = (
    RUBRIC
    + """
Blind audit. Evaluate each claim using ONLY its own quotes. Never infer from another claim. Require target link by name or corresponding reference. Return JSON {rows:{id:[entailment,attribution,intent_ok,high]}} using integer 0/1 for every supplied id. entailment: all stated content supported by quote, independent of label. attribution: actor, object, beneficiary assigned correctly. intent_ok: label matches the supported action per rubric, including ordinary background and comparison. high: explicit specific target praise, actual method adoption or concrete inheritance and modification only. For a correct background example return [1,1,1,0]."""
)


def prepare(t, pages):
    d = source(t, pages)
    # Search all pages independently of any investigator's predictions.
    name = t["authors"][0]["name"].split()[-1]
    pat = re.escape(name) + r".{0,60}(?:" + str(t["year"]) + "|" + str(t["year"] - 1) + ")"
    cues = [pat] + [
        re.escape(s).replace("-", r"[-\s]*")
        for s in [alias(Paper.model_validate(t)), t["title"].split(":")[0]]
        if s and len(s) > 2
    ]
    windows = []
    for p, v in pages.items():
        for match in re.finditer("|".join(cues), v, re.I | re.S):
            windows.append((p, max(0, match.start() - 680), match.end() + 950))
    for p, v in d.pop("passages"):
        start = pages[p].find(v)
        if start >= 0:
            windows.append((p, start, start + len(v)))
    merged = []
    for p, i, j in sorted(windows, key=lambda a: (int(a[0]), a[1])):
        if merged and merged[-1][0] == p and merged[-1][2] >= i:
            merged[-1][2] = max(merged[-1][2], j)
        else:
            merged.append([p, i, j])
    d["passages"] = [[p, pages[p][i:j]] for p, i, j in merged]
    return d


def evaluate(new):
    groups = collections.defaultdict(list)
    for row in corpus(new):
        if row[-1]:
            groups[row[2]].append(row)
    print(len(groups), "unique PDFs by target", flush=True)
    folder = out / "assessment"
    lock = folder / "protocol.json"
    protocol = dict(
        silver=silver,
        audit=audit,
        model=MODEL,
        source=digest(Path(__file__).read_text(encoding="utf-8-sig").split("def evaluate")[0]),
    )
    if lock.exists():
        if read(lock) != protocol:
            raise ValueError("Evaluation protocol changed")
    else:
        save(lock, protocol)
    g = Pipeline(
        folder,
        Scope.model_validate(dict(cfg, llm_budget=4500)),
        Settings(harness_version="V9.8", openai_model=MODEL),
    )
    g.settings = g.settings.model_copy(update=dict(openai_requests_per_minute=96))

    def one(k):
        a, n, _, t, p, pdf, q, doc = groups[k][0]
        labels = folder / "silver" / (k + ".json")
        path = folder / "votes" / (k + ".json")
        items = {digest(f)[:16]: f for row in groups[k] for f in row[6]["facts"]}
        votes = read(path) if path.exists() else {}
        if labels.exists() and items.keys() <= votes.keys():
            return
        pages = pages_of(pdf, doc)
        d = prepare(t, pages)
        d["citing"] = p["title"]
        with g.session() as rt:

            def ask(prompt, data):
                response = rt.model.ask("blind98", data, experiment_prompt=prompt)
                if response is None:
                    raise RuntimeError("model paused " + k)
                return response

            if not labels.exists():
                chunks = [[]]
                for pg, v in d["passages"]:
                    for pos in range(0, len(v), 28000):
                        if sum(len(z[1]) for z in chunks[-1]) + len(v[pos : pos + 29000]) > 38000:
                            chunks.append([])
                        chunks[-1].append([pg, v[pos : pos + 29000]])
                findings = []
                for chunk in chunks:
                    if chunk:
                        findings.extend(ask(silver, dict(d, passages=chunk))["findings"])
                good = [f for f in findings if valid(f, pages) and f.get("intent") in INTENTS]
                save(
                    labels,
                    dict(
                        raw=findings, valid=good, labels=sorted({f["intent"] for f in good}), source=digest(d)
                    ),
                )
            for attempt in range(3):
                keys = sorted(items.keys() - votes.keys())
                for j in range(0, len(keys), 10):
                    batch = {key: items[key] for key in keys[j : j + 10]}
                    data = {h: d[h] for h in ("target", "year", "author", "references", "citing")}
                    ans = ask(audit, dict(data, claims=batch, attempt=attempt))
                    for key, v in ans.get("rows", {}).items():
                        if (
                            key in batch
                            and isinstance(v, list)
                            and len(v) == 4
                            and all(b in (0, 1) for b in v)
                        ):
                            votes[key] = v
                    import time

                    for delay in range(6):
                        try:
                            save(path, votes)
                            break
                        except PermissionError:
                            if delay == 5:
                                raise
                            time.sleep(0.15 * (delay + 1))
            if not items.keys() <= votes.keys():
                raise RuntimeError(k)
            if not path.exists():
                save(path, votes)

    with ThreadPoolExecutor(14) as pool:
        list(pool.map(one, sorted(groups)))


if __name__ == "__main__":
    import sys
    from .metrics import report

    groups = {"main": ["full"], "systems": systems, "paired": pairs, "all": systems + pairs}
    name = sys.argv[1] if len(sys.argv) > 1 else "all"
    evaluate(groups[name])
    report(groups[name], name)
