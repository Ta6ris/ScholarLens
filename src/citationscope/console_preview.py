"""Render a single local PDF page with highlights bound to extracted words."""

from base64 import b64encode
from difflib import SequenceMatcher
from threading import Lock
from unicodedata import normalize

import pymupdf

# MuPDF operations must not overlap between console requests.
_render = Lock()


def compact(text):
    return "".join(c for c in normalize("NFKC", text).casefold() if c.isalnum())


def render(path, number, quote):
    with _render, pymupdf.open(path) as doc:
        if not 1 <= number <= len(doc):
            raise IndexError(number)
        return render_page(doc, number, compact(quote))


def render_page(doc, number, target, allow_next=True):
    page = doc[number - 1]
    words = page.get_text("words")
    chars, indices = [], []
    for i, word in enumerate(words):
        token = compact(word[4])
        chars.append(token)
        indices.extend([i] * len(token))
    text = "".join(chars)
    start = text.find(target)
    length = len(target)
    exact = start >= 0 and length > 0
    continuation = None
    if not exact:
        match = SequenceMatcher(None, text, target, autojunk=False).find_longest_match()
        start, length = match.a, match.size
        if (
            allow_next
            and match.b == 0
            and length >= 15
            and len(target) - length >= 10
            and len(text) - start - length < 20
            and number < len(doc)
        ):
            candidate = render_page(doc, number + 1, target[length:], False)
            if candidate["match"] == "exact":
                continuation = candidate
        if not continuation and length < max(20, min(65, len(target) * 0.45)):
            length = 0
    lines = {}
    for i in sorted(set(indices[start : start + length])):
        word = words[i]
        key = word[5:7]
        rect = pymupdf.Rect(word[:4])
        lines[key] = lines[key] | rect if key in lines else rect
    for rect in lines.values():
        page.draw_rect(rect, color=None, fill=(1, 0.78, 0.04), fill_opacity=0.43)
    first = next(iter(lines.values()), page.rect)
    y = (first * page.rotation_matrix).y0 / page.rect.height if lines else 0
    scale = min(1550 / page.rect.width, 2500 / page.rect.height)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
    return dict(
        continuation=continuation,
        image=b64encode(pix.tobytes("jpeg", jpg_quality=88)).decode(),
        y=y,
        match="exact" if exact or continuation else "partial" if lines else "none",
        pages=len(doc),
    )
