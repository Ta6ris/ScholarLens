"""Comparable candidate ratings. No selected IDs or investigator facts as input."""

from .intents import RUBRIC

PROMPT = (
    RUBRIC
    + """
Screen each card independently, never score relative to its neighbors. Look at strongest attributable evidence including indirect pronouns. Return JSON {rows:{id:[technical,appraisal,evidence,reason]}} for every ID. Integers only for scores.
technical 0 background, 1 baseline/setting, 2 resource use, 3 explicit incorporation, 4 specific inherited change. appraisal 0 none, 1 unclear or shared, 2 named strength, 3 explicit concrete value with reason. evidence 0 speculation, 1 title or abstract only, 2 clear action in body, 3 linked details. Do not infer use from a list. Reason under 16 words. No quotas."""
)


def value(card, rating):
    tech, praise, quality, _ = rating
    distinction = max(
        ({"verified": 3, "institution": 1}.get(z["match"], 0) for z in card.get("distinctions", [])),
        default=0,
    )
    return (
        4 * max(tech, 1.25 * praise)
        + min(tech, praise)
        + quality
        + (distinction if tech >= 2 or praise >= 2 else 0)
    )


def select(payload, model):
    ratings = {}
    cards = payload["cards"]
    for i in range(0, len(cards), 8):
        batch = cards[i : i + 8]
        for attempt in range(6):
            remaining = {c["id"]: c for c in batch if c["id"] not in ratings}
            if not remaining:
                break
            data = dict(payload, cards=list(remaining.values()), count=len(remaining), attempt=attempt)
            instruction = (
                PROMPT
                if attempt < 3
                else PROMPT.replace(
                    "{rows:{id:[technical,appraisal,evidence,reason]}}",
                    '{"rows":{"C12":[3,0,2,"short reason"]}}',
                )
                + " Use the actual IDs. Exactly three integer ratings then one string. Third field is a numeric evidence QUALITY score 0 to 3, NEVER quote text."
            )
            reply = model.ask("rate98", data, experiment_prompt=instruction)
            if reply is None:
                raise RuntimeError("rating paused")
            for key, v in reply.get("rows", {}).items():
                if (
                    key in remaining
                    and isinstance(v, list)
                    and len(v) == 4
                    and all(type(x) == int and 0 <= x <= b for x, b in zip(v, [4, 3, 3]))
                    and isinstance(v[3], str)
                ):
                    ratings[key] = v
        if any(c["id"] not in ratings for c in batch):
            raise ValueError("incomplete ratings")
    scores = {c["id"]: value(c, ratings[c["id"]]) for c in cards}
    ids = sorted(scores, key=lambda k: (-scores[k], k))[: payload["count"]]
    return dict(ids=ids, reasons=[ratings[k][3] for k in ids], ratings=ratings, scores=scores)
