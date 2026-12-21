from .models import Paper, normalized
from .discovery import representative_shortlist

TOPICS = {
    "对话系统": (
        "dialogue",
        "dialog",
        "conversational agents",
        "conversational agent",
        "spoken language understanding",
    ),
    "语音合成": ("speech synthesis", "text to speech", "tts", "voice cloning"),
    "多模态交互": (
        "gui",
        "multimodal agents",
        "multimodal agent",
        "multimodal interaction",
        "multi modal interaction",
        "visual dialogue",
        "mobile agent",
        "vision language agent",
    ),
}


def rank(records, scope, focus, model=None):
    query = normalized(focus).replace("代表作", "").strip()
    terms = next((v for k, v in TOPICS.items() if query == k or query in v), (query,))
    works = [(Paper.model_validate(x["paper"]), x["attribution"]) for x in records]
    rows = representative_shortlist(
        [(p, a) for p, a in works if p.year and scope.from_year <= p.year <= scope.to_year], scope
    )
    for r in rows:
        p = r["paper"]

        def matches(text):
            return any(" " + term + " " in " " + normalized(text) + " " for term in terms)

        r["match"] = (
            "general"
            if not query
            else "title"
            if matches(p["title"])
            else "abstract"
            if matches(p["abstract"])
            else "none"
        )
        # Reward sustained impact for established work within a research area.
        r["longevity"] = 0.10 if query and r["mature"] and any(r["recent_complete_years"]) else 0
        r["priority"] = r["score"] + r["longevity"]

    def order(r):
        return ({"title": 2, "general": 2, "abstract": 1, "none": 0}[r["match"]], r["priority"], r["key"])

    rows.sort(key=order, reverse=True)
    if not rows or rows[0]["match"] == "none":
        raise ValueError("No matching work in the supplied publication snapshot")
    pool = [r for r in rows if r["match"] == rows[0]["match"]][:25]
    if model:
        reply = model.ask(
            "focused_selection",
            dict(
                count=1,
                focus=focus,
                candidates=[
                    dict(
                        key=r["key"],
                        title=r["paper"]["title"],
                        year=r["paper"]["year"],
                        citations=r["paper"]["cited_by_count"],
                        priority_score=r["priority"],
                        abstract=r["contribution_input"][:600],
                    )
                    for r in pool
                ],
            ),
        )
        choices = reply.get("selected") if isinstance(reply, dict) else None
        if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict):
            item = choices[0]
            for r in pool:
                if (
                    item.get("key") == r["key"]
                    and isinstance(item.get("reason"), str)
                    and item["reason"].strip()
                ):
                    r["model_reason"] = item["reason"]
                    r["priority"] += 0.05
        rows.sort(key=order, reverse=True)
    return rows
