"""Choose a work before consulting the frozen V8.9 citation inventory."""
import argparse
from pathlib import Path

from citationscope.discovery import representative_shortlist
from citationscope.llm import Model
from citationscope.models import Paper, Scope, Settings, normalized
from citationscope.store import Store
from citationscope.v8 import read, save, configure
from prepare_v87 import prepare

from citationscope.focused89 import TOPICS, rank

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--focus", default="代表作")
    parser.add_argument("--source", type=Path, default=Path("configs/kaiyu-publications"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    c = read(Path("configs/v89.json"))
    profile = read(args.source / "scholar.json")
    if profile["scholar"] != c["scholar"]["name"] or c["scholar"]["affiliation"] not in profile["institution"]:
        raise ValueError("scholar mismatch")
    scope = Scope(scholar=profile["scholar"], institution=profile["institution"], homepage=profile["url"],
                  from_year=c["years"][0], to_year=c["years"][1])
    records = read(args.source / "representative_ranking.json")
    root = args.out
    root.mkdir(parents=True, exist_ok=False)
    model = None if args.offline else Model(Settings(openai_model=c["model"]), Store(root, "choose"), 1)
    rows = rank(records, scope, args.focus, model)
    winner = rows[0]["paper"]
    mode = "model+rules" if any("model_reason" in r for r in rows) else "rules"
    save(root / "ranking.json", dict(focus=args.focus, source=str(args.source), mode=mode, rows=rows))
    print(mode, winner["title"], flush=True)
    inventory = read(Path(c["frozen"]) / "selection.json")["works"]
    target = next((w for w in inventory if winner["doi"] and w["doi"] == winner["doi"]), None)
    if not target:
        raise SystemExit("Ranking saved. No frozen citation snapshot for " + winner["title"])
    c["inputs"] = {target["key"]: c["frozen"]}
    save(root / "config.json", c)
    prepare(root / "config.json", root / "read")
    configure(root / "read", c)


if __name__ == "__main__":
    main()
