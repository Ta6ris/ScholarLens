"""Single reader with optional structured memory, feedback and adaptive reads."""

from .pdf_tools import norm
from difflib import SequenceMatcher


def duplicate(q, old):
    if q["intent"] != old["intent"]:
        return False

    def tokens(x):
        return set(str(x).lower().split())

    a, b = tokens(q["statement"]), tokens(old["statement"])
    if len(a & b) / max(1, len(a | b)) >= 0.8:
        return True
    if norm(q.get("object", "")) != norm(old.get("object", "")):
        return False
    return SequenceMatcher(None, norm(q["statement"]), norm(old["statement"])).ratio() > 0.85
