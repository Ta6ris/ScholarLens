"""Reproducible alternative bibliography tools. Never infer a match from an alias alone."""
import re
from dataclasses import replace
from .locator import entries, match_entry, locate_detail, Location, target_surname, DOI
from .fulltext import clean
from .models import normalized


def candidates(blocks, target, tool):
    refs = entries(blocks)
    if tool == "reparse":
        # Reconstruct split entries across column breaks even if no heading was detected.
        refs = []
        title = normalized(target.title)
        for i, b in enumerate(blocks):
            for n in range(1, min(4, len(blocks)-i)+1):
                group = blocks[i:i+n]
                text = clean("\n".join(x.text for x in group))
                if len(text) > 1600 or title not in normalized(text):
                    continue
                if not target.year or not re.search(r"\b(?:%s)[a-z]?\b" % "|".join(
                        str(target.year+d) for d in (-1,0,1)), text, re.I):
                    continue
                rebuilt = entries([replace(b, reference=True, text=text)])
                if any(x.author == target_surname(target) and normalized(target.title) in normalized(x.text)
                       for x in rebuilt):
                    refs.extend(rebuilt)
                    break
    found = []
    for entry in refs:
        ref, _ = match_entry([entry], target, False)
        if ref and ref.method != "exact_title" and ref not in found:
            found.append(ref)
    return found


def recover(blocks, target, tool):
    found = candidates(blocks, target, tool)
    if not found:
        return Location([], None, "no_supported_binding")
    if len(found) > 1:
        def signature(ref):
            authors = re.split(r"\b(?:19|20)\d{2}[a-z]?\b", ref.text, maxsplit=1)[0]
            return normalized(authors), ref.year_key[:4], ref.number
        identifiers = {m.rstrip(".,;)").lower() for r in found for m in DOI.findall(r.text)}
        if (len({signature(r) for r in found}) != 1 or len(identifiers)>1
                or any(normalized(target.title) not in normalized(r.text) for r in found)):
            return Location([], None, "conflicting_records")
    # Keep a single reproducible reference, prefer the one with most bound passages.
    blocks = [replace(b, reference=False, section="Appendix: "+b.text.splitlines()[0])
              if b.reference and re.match(r"^(?:Experiment(?:al)? Details|Implementation Details|Evaluation Setup)\.?\s", b.text, re.I)
              else b for b in blocks]
    options = [locate_detail(blocks, target, expanded=True, relaxed=True,
               binding=r.model_copy(update={"method":tool + ":" + r.method})) for r in found]
    return max(options, key=lambda x:len(x.excerpts))

