"""Single-reader improvements for version 8.3."""

import re
from bs4 import BeautifulSoup
from .citation_graph import normalized


def ellis_claim(html, name):
    soup = BeautifulSoup(html, "html.parser")
    desc = soup.select_one('meta[name="description"]')
    if not desc:
        return
    raw = desc.get("content", "").strip()
    m = re.fullmatch(r"(.+?), Fellow at (.+?)\.?", raw)
    if not m or normalized(m[1]) != normalized(name):
        return
    if f"{m[1]} Fellow {m[2]}" not in " ".join(soup.get_text(" ", strip=True).split()):
        return
    return dict(
        name=m[1],
        affiliation=m[2],
        title="ELLIS Fellow",
        year="",
        raw=raw,
        time_basis="current directory only",
    )
