"""Choose a work before consulting the frozen V8.9 citation inventory."""
import argparse
from pathlib import Path

from citationscope.discovery import representative_shortlist
from citationscope.llm import Model
from citationscope.models import Paper, Scope, Settings, normalized
from citationscope.store import Store
from citationscope.v8 import read, save, configure
from prepare_v87 import prepare

TOPICS = {
    "对话系统": ("dialogue", "dialog", "conversational agents", "conversational agent", "spoken language understanding"),
    "语音合成": ("speech synthesis", "text to speech", "tts", "voice cloning"),
    "多模态交互": ("gui", "multimodal agents", "multimodal agent", "multimodal interaction", "multi modal interaction",
                 "visual dialogue", "mobile agent", "vision language agent"),
}


def rank(records, scope, focus, model=None):
    query = normalized(focus).replace("代表作", "").strip()
    terms = next((v for k, v in TOPICS.items() if query == k or query in v), (query,))
    works = [(Paper.model_validate(x["paper"]), x["attribution"]) for x in records]
    rows = representative_shortlist([(p, a) for p, a in works if p.year and scope.from_year <= p.year <= scope.to_year], scope)
    for r in rows:
        p = r["paper"]
        def matches(text):
            return any(" " + term + " " in " " + normalized(text) + " " for term in terms)
        r["match"] = ("general" if not query else "title" if matches(p["title"]) else
                      "abstract" if matches(p["abstract"]) else "none")
        # Reward sustained impact for established work within a research area.
        r["longevity"] = .10 if query and r["mature"] and any(r["recent_complete_years"]) else 0
        r["priority"] = r["score"] + r["longevity"]
    def order(r):
        return ({"title": 2, "general": 2, "abstract": 1, "none": 0}[r["match"]], r["priority"], r["key"])
    rows.sort(key=order, reverse=True)
    if not rows or rows[0]["match"] == "none":
        raise ValueError("No matching work in the supplied publication snapshot")
    pool = [r for r in rows if r["match"] == rows[0]["match"]][:25]
    if model:
        reply = model.ask("focused_selection", dict(count=1, focus=focus, candidates=[
            dict(key=r["key"], title=r["paper"]["title"], year=r["paper"]["year"],
                 citations=r["paper"]["cited_by_count"], priority_score=r["priority"],
                 abstract=r["contribution_input"][:600]) for r in pool]))
        choices = reply.get("selected") if isinstance(reply, dict) else None
        if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict):
            item = choices[0]
            for r in pool:
                if item.get("key") == r["key"] and isinstance(item.get("reason"), str) and item["reason"].strip():
                    r["model_reason"] = item["reason"]
                    r["priority"] += .05
        rows.sort(key=order, reverse=True)
    return rows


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
