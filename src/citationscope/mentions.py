"""Evidence leads and local corrections for the single investigator."""

import re
from .diversity import alias
from .models import Paper
from .pdf_tools import norm


def leads(info, pages, visible):
    target = Paper(title=info["target"], abstract=info.get("contribution", ""))
    ref = info.get("reference") or {}
    terms = {info.get("focus_name", ""), alias(target), target.title.split(":")[0]}
    patterns = [
        r"[\W_]*".join(map(re.escape, re.findall(r"\w+", t)))
        for t in sorted(terms)
        if 3 <= len(norm(t)) <= 100
    ]
    if ref.get("number"):
        patterns.append(re.escape("[" + str(ref["number"]) + "]"))
    if not patterns:
        return []
    pattern = re.compile("|".join(patterns), re.I)
    hits = []
    for page, text in pages.items():
        shown = [norm(x["text"]) for x in visible if str(x["page"]) == page]
        for match in pattern.finditer(text):
            snippet = text[max(0, match.start() - 90) : match.end() + 150]
            if any(norm(snippet) in s for s in shown):
                continue
            hits.append(dict(page=page, snippet=snippet))
            break
        if len(hits) >= 8:
            break
    return hits
