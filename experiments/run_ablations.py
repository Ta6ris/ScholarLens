import hashlib
from concurrent.futures import ThreadPoolExecutor
from citationscope.citation_graph import digest
from .common import System, save, read, root, fixture, pdf_path, Path
import pymupdf
from citationscope.investigator import run


def execute(a, replay=False):
    inputs = fixture()
    for entry in inputs.values():
        doc = entry["doc"]
        pdf = pdf_path(doc)
        if not pdf.is_file() or hashlib.sha256(pdf.read_bytes()).hexdigest() != doc["sha256"]:
            raise ValueError(f"Missing or changed PDF: {pdf}. Run python -m experiments.fetch_pdfs")
    g = System(a) if not replay else None
    folder = root / a

    def reader(info, pages, model, location):
        def call(i, prompt, data):
            if a == "memory":
                assert not {"history", "accepted", "rejected"} & data.keys()
                assert not i or "partially_read" not in data
                assert not data.get("repair") or set(data["repair"]) == {"errors"}
            if replay:
                record = read(folder / "turns" / location.name / f"{i}.json")
                assert record["hash"] == digest(data), (location.name, i)
                return record["response"]
            reply = model.ask("reader98", data, experiment_prompt=prompt)
            if reply is None:
                raise RuntimeError("model paused")
            save(folder / "turns" / location.name / f"{i}.json", dict(response=reply, hash=digest(data)))
            return reply

        return run(info, pages, call, a)

    def one(p):
        path = folder / "results" / p.name
        if path.exists() and not replay:
            return
        i = int(p.name[0])
        x = inputs[p.stem]
        t = x["target"]
        pdf = pdf_path(x["doc"])
        assert hashlib.sha256(pdf.read_bytes()).hexdigest() == x["doc"]["sha256"]
        with pymupdf.open(pdf) as doc:
            pages = {str(j + 1): page.get_text() for j, page in enumerate(doc)}
        info = dict(
            target=t["title"],
            citing=x["paper"]["title"],
            reference=x["reference"],
            contribution=t["abstract"][:1400],
            anchors=x["anchors"][:15],
            page_count=len(pages),
            authors=[b["name"] for b in x["paper"]["authors"]],
            target_authors=[b["name"] for b in t["authors"]],
            credentials=x["credentials"],
            independence=x["independence"],
            focus_name=x["focus"],
        )
        if replay:
            assert path.exists(), path
            ref = read(root / "paired/results" / p.name)
            recorded = read(path)
            assert recorded["initial_hash"] == digest(info) == ref["initial_hash"]
            if a != "observation":
                assert recorded["trace"][0]["visible"] == ref["trace"][0]["visible"]
            q = reader(info, pages, None, p)
            assert q["trace"] == recorded["trace"] and q["facts"] == recorded["facts"]
            return
        with g.session() as rt:
            q = reader(info, pages, rt.model, p)
        assert q["trace"]
        save(
            path,
            dict(name=p.stem, cid=x["cid"], credentials=info["credentials"], initial_hash=digest(info), **q),
        )

    with ThreadPoolExecutor(10) as ex:
        list(ex.map(one, [Path(k + ".json") for k in sorted(inputs)]))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "arms", nargs="+", choices=["paired", "observation", "planning", "grounding", "memory"]
    )
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    for a in args.arms:
        execute(a, args.replay)
