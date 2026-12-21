import re
from .pdf_tools import norm, INTENTS
from .mentions import leads
from .bibliography import bibliography


def index_pages(pages):
    out = {}
    for p, text in pages.items():
        start = 0
        n = 0
        for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\[])|\n\s*\n|\Z", text):
            if m.end() - start < 120 and m.end() < len(text):
                continue
            block = text[start : m.end()].strip()
            start = m.end()
            while block:
                cut = block.rfind(" ", 300, 650) if len(block) > 650 else len(block)
                if cut < 0:
                    cut = 650
                n += 1
                out[f"P{p}S{n}"] = dict(page=str(p), quote=block[:cut].strip())
                block = block[cut:].strip()
    return out


def material(info, pages):
    spans = index_pages(pages)
    keys = list(spans)
    shown = set()

    def locate(p, text):
        p = str(p)
        target = norm(text)
        local = [k for k in keys if spans[k]["page"] == p]
        book = "".join(norm(spans[k]["quote"]) for k in local)
        pos = book.find(target)
        if pos < 0 or not target:
            return []
        selected = []
        offset = 0
        for k in local:
            end = offset + len(norm(spans[k]["quote"]))
            if end > pos and offset < pos + len(target):
                selected.append(k)
            offset = end
        return selected

    for x in info["anchors"]:
        group = locate(x["page"], x["text"])
        if group:
            shown.update(group)
        else:
            shown.update([k for k in keys if spans[k]["page"] == str(x["page"])][:3])
    hints = []
    for h in leads(info, pages, []):
        if bibliography(dict(page=h["page"], text=h["snippet"]), info.get("reference") or {}):
            continue
        found = locate(h["page"], h["snippet"])
        if any(k not in shown for k in found):
            hints.append(dict(page=h["page"], cue=h["snippet"][60:138]))
    if not shown:
        shown.update(keys[:3])
    return spans, shown, hints


def resolve(f, visible):
    if not isinstance(f, dict) or f.get("intent") not in INTENTS or not str(f.get("statement") or "").strip():
        return None, "supply intent and statement"
    ids = f.get("ids")
    if not isinstance(ids, list) or not ids or any(not isinstance(k, str) or k not in visible for k in ids):
        return None, "cite exact visible IDs only"
    return dict(
        intent=f["intent"], statement=f["statement"], evidence=[visible[k] for k in dict.fromkeys(ids)]
    ), None
