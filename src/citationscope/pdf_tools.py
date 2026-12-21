"""One investigator. A complete first report, followed only by evidence deltas."""

import re
import unicodedata

INTENTS = "adoption extension resource protocol comparison praise limitation background".split()


def norm(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", str(s)).lower())


def bind(f, pages, visible):
    if not isinstance(f, dict) or f.get("intent") not in INTENTS or not f.get("statement"):
        return "missing intent or statement"
    evidence = f.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        return "missing evidence"
    for e in evidence:
        if not isinstance(e, dict):
            return "invalid evidence"
        p = str(e.get("page"))
        q = norm(e.get("quote", ""))
        if len(q) < 10 or q not in norm(pages.get(p, "")):
            return "page quote mismatch"
        if not any(str(v["page"]) == p and q in norm(v["text"]) for v in visible):
            return "quote outside read material"
    return ""


def read_more(action, pages):
    cmd, _, arg = action.partition(" ")
    if cmd == "page" and arg in pages:
        return [dict(page=arg, text=pages[arg][:15000])]
    if cmd == "search" and len(norm(arg)) >= 3:
        hits = []
        for p, t in pages.items():
            for m in re.finditer(re.escape(arg.strip(" \"'")), t, re.I):
                hits.append(dict(page=p, text=t[max(0, m.start() - 700) : m.end() + 900]))
                if len(hits) >= 10:
                    return hits
        return hits
    return []
