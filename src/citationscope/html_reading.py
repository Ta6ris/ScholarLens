"""Read article HTML as document discovery context with its own provenance."""
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .fulltext import clean, title_in

OPEN_ARTICLE_HOSTS = {"aclanthology.org", "arxiv.org", "europepmc.org", "pmc.ncbi.nlm.nih.gov", "openreview.net"}


def public_article_urls(paper):
    urls = [link for link in paper.landing if urlsplit(link).scheme == "https"
            and urlsplit(link).netloc in OPEN_ARTICLE_HOSTS]
    if paper.arxiv_id and paper.arxiv_id.replace(".", "").replace("-", "").isalnum():
        urls.append(f"https://arxiv.org/html/{paper.arxiv_id}")
    return list(dict.fromkeys(urls))[:4]


def read_article(web, paper, url):
    if url not in public_article_urls(paper):
        return {"status": "INVALID_INPUT"}
    result = web.get(url, "开放学术 HTML", redirects=False)
    if not result:
        from .source_health import error_status
        return {"status": error_status(web.last_error), "error": web.last_error}
    soup = BeautifulSoup(result.data, "html.parser")
    meta = soup.find("meta", attrs={"name": "citation_title"})
    heading = meta.get("content", "") if meta else soup.title.get_text(" ", strip=True) if soup.title else ""
    if not title_in(heading, paper.title):
        return {"status": "PARSE_ERROR", "error": "HTML work identity mismatch"}
    article = soup.find("article") or soup.find("main")
    provenance = {"url": result.url, "sha256": result.sha256, "snapshot": result.file, "fetched_at": web.last_fetched_at}
    if not article:
        return {"status": "PARTIAL", "provenance": provenance, "headings": [], "paragraphs": [],
                "limitation": "Only matching landing page metadata was obtained"}
    for node in article(["script", "style", "aside", "nav"]):
        node.decompose()
    headings = [clean(node.get_text(" ", strip=True)) for node in article.select("h1,h2,h3,h4")][:35]
    paragraphs = [clean(node.get_text(" ", strip=True))[:500] for node in article.find_all("p") if len(node.text) > 70][:8]
    return {"status": "SUCCESS" if paragraphs else "PARTIAL", "provenance": provenance, "headings": headings,
            "paragraphs": paragraphs, "limitation": "HTML locators are separate from PDF evidence IDs"}
