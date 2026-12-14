from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .fulltext import fallback_links, known_links, try_links
from .models import Representative, normalized
from .store import timestamp


def enrich_contributions(scholarly, representatives: list[Representative]) -> None:
    store = scholarly.web.store
    if store.get("contribution_sources") is not None or not representatives:
        return
    details = {}
    for item in representatives:
        paper = item.paper
        quote = paper.abstract
        source = (paper.openalex_id or next(iter(paper.sources), "")) if quote else ""
        basis = "学术索引归档摘要"
        # Prefer canonical landing pages when a trusted abstract isn't archived.
        if not quote:
            candidates = [f"https://arxiv.org/abs/{paper.arxiv_id}"] if paper.arxiv_id else []
            if paper.doi.startswith("10.18653/v1/"):
                candidates.insert(0, f"https://aclanthology.org/{paper.doi.split('/')[-1]}/")
            candidates.extend(url for url in paper.landing if "repository.cam.ac.uk/" in url or "hal.science/" in url)
            if paper.doi:
                candidates.append(f"https://doi.org/{paper.doi}")
            for url in candidates:
                reply = scholarly.web.get(url, "代表作摘要")
                if not reply:
                    continue
                soup = BeautifulSoup(reply.data, "html.parser")
                parsed_title = soup.find("meta", attrs={"name": "citation_title"})
                page_title = parsed_title.get("content", "") if parsed_title else soup.title.get_text(" ", strip=True) if soup.title else ""
                exact_title = normalized(paper.title) in normalized(page_title)
                if not exact_title and not (paper.arxiv_id and reply.url.rstrip("/").endswith("/" + paper.arxiv_id)):
                    continue
                node = soup.select_one("blockquote.abstract, #abstract, section.abstract, .abstract, [class*=abstract]")
                abstract = soup.find("meta", attrs={"name": re.compile(r"citation_abstract|dc.description", re.I)})
                description = soup.find("meta", attrs={"name": "description"})
                meta = abstract or description
                quote = node.get_text(" ", strip=True) if node else meta.get("content", "") if meta else ""
                if len(quote) >= 100:
                    source, basis = reply.url, "出版方或预印本摘要"
                    break
                quote = ""
        if not quote:
            tried = {}
            document, blocks = try_links(paper, known_links(paper), scholarly, tried)
            if not document and not scholarly.web.cache_only:
                document, blocks = try_links(paper, fallback_links(paper, scholarly), scholarly, tried)
            if document:
                from .fulltext import clean
                quote = " ".join(clean(block.text) for block in blocks
                                 if block.page <= 5 and re.search(r"\babstract\b", block.section, re.I))
                if not quote:
                    paragraphs = [clean(block.text) for block in blocks if block.page <= 5]
                    for index, paragraph in enumerate(paragraphs):
                        if re.match(r"^abstract(?:\s|:|$)", paragraph, re.I):
                            quote = paragraph if len(paragraph) > 100 else next(iter(paragraphs[index + 1:index + 2]), "")
                            break
                source, basis = document.url, "可回查 PDF 摘要部分"
        quote = re.sub(r"^\s*abstract\s*[:.,]?\s*", "", quote, flags=re.I).strip()
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", quote)
        informative = [row for row in sentences if re.search(
            r"\b(?:we (?:propose|introduce|present|develop\w*|report)|here(?:in)?[, ]|this (?:paper|work)|our (?:method|model|approach))\b", row, re.I)]
        if informative:
            first = sentences.index(informative[0])
            selected = sentences[first:first + 2]
        else:
            selected = sentences[:2]
        summary = " ".join(selected)[:1200]
        item.contribution, item.contribution_source = summary, source if summary else ""
        details[paper.key] = {"summary": summary, "source": item.contribution_source, "basis": basis if summary else "",
                              "retrieved_at": paper.metrics_retrieved_at or timestamp(),
                              "abstract_excerpt": quote[:2200]}
    store.put("representatives", [item.model_dump(mode="json") for item in representatives])
    store.put("contribution_sources", details)
