"""Post-run scoring. Independent blind rubric, no access to the live decisions during inference."""

from concurrent.futures import ThreadPoolExecutor
from .citation_graph import read, save, digest
from .pdf_tools import norm
import pymupdf, hashlib


def evaluate(pipeline):
    root = pipeline.root
    targets = read(root / "representatives.json")
    paths = sorted(root.glob("results/*.json"))
    if len(paths) != len(targets) * pipeline.scope.candidates_per_work:
        raise RuntimeError("incomplete investigation")

    def score(path):
        out = root / "votes" / path.name
        q = read(path)
        if out.exists():
            if read(out)["hash"] != digest(q):
                raise ValueError("changed prediction")
            return
        i = int(path.stem.split("-")[0])
        t = targets[i - 1]["paper"]
        x = pipeline.row(i, q["cid"])
        if digest(x) != q["preview"]:
            raise ValueError("preview mismatch")
        items = {digest(f)[:12]: f for f in q["facts"]}
        if items:
            pdf = root / "cache" / x["doc"]["file"]
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != x["doc"]["sha256"]:
                raise ValueError("PDF mismatch")
            with pymupdf.open(pdf) as doc:
                for f in items.values():
                    for e in f["evidence"]:
                        if norm(e["quote"]) not in norm(doc[int(e["page"]) - 1].get_text()):
                            raise ValueError(path)
        votes = {}
        with pipeline.session() as rt:
            for _ in range(3):
                pending = {k: items[k] for k in sorted(items) if k not in votes}
                if not pending:
                    break
                # Keep reader-only self-classification fields out of the blind rubric.
                pending = {
                    key: {k: v for k, v in f.items() if k not in {"role", "use"}}
                    for key, f in pending.items()
                }
                answer = rt.model.ask(
                    "claim_audit",
                    dict(
                        target=t["title"],
                        year=t["year"],
                        author=t["authors"][0]["name"].split()[-1],
                        citing=q["citing"],
                        candidates=pending,
                    ),
                )
                for key, row in (answer or {}).get("rows", {}).items():
                    if (
                        key in pending
                        and isinstance(row, list)
                        and len(row) == 4
                        and all(v in (0, 1) for v in row)
                    ):
                        votes[key] = row
        if items.keys() != votes.keys():
            raise RuntimeError(path)
        save(out, dict(hash=digest(q), votes=votes))

    with ThreadPoolExecutor(10) as pool:
        list(pool.map(score, paths))
