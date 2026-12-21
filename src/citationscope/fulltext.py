from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import asdict, dataclass
from threading import Lock
from urllib.parse import urljoin, urlsplit

import pymupdf
from bs4 import BeautifulSoup

from .models import Document, PDFLink, Paper, normalized, same_paper
from .scholarly import Scholarly, arxiv_id, open_alex_paper
from .store import Store

REFERENCE = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?(?:references|bibliography|参考文献)\s*\.?\s*$", re.I)
HEADING = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+|[IVX]+\.\s+)?(?:abstract|introduction|related (?:work|research)|"
    r"background|method(?:ology|s)?|approach|experiments?|experimental (?:settings?|setup|results)|"
    r"evaluation|(?:datasets?|data)(?:\s+.{0,45})?|results?|discussion|conclusions?|limitations|appendix)\.?$",
    re.I,
)
SECTION = re.compile(r"^(?:\d+(?:\.\d+)*\.?|[IVX]+\.|[A-Z]\.)\s+(?:[A-Z]\d+\.\s+)?[A-Z][^.!?]{2,105}$")
APPENDIX = re.compile(r"^(?:appendix\b(?:\s+[A-Z0-9])?(?:\s*[:.]|\s|$)|supplementary material\b)", re.I)
LETTER_SECTION = re.compile(r"^[A-Z](?:\.\d+)*\s+[A-Z][A-Z0-9 &()\-/:]{6,105}$")
PDF_READ_LOCK = Lock()


@dataclass
class Block:
    page: int
    number: int
    section: str
    text: str
    reference: bool
    box: tuple[float, float, float, float]
    column: int = 0


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(?<=[a-z])[\u00ad-][ \t]*\r?\n[ \t]*(?=[a-z])", "", text)
    text = re.sub(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)", "-", text)
    return " ".join(text.replace("\u00ad", "").split())


def page_order(records: list[tuple], width: float) -> list[tuple[tuple, int]]:
    mid = width / 2

    def column(record: tuple) -> int:
        x0, _, x1, _ = record[:4]
        if x1 - x0 < width * 0.20:
            return 0
        if x1 <= mid + width * 0.035:
            return 1
        if x0 >= mid - width * 0.035:
            return 2
        return 0

    tagged = [(record, column(record)) for record in records]
    counts = [sum(side == value for _, side in tagged) for value in (1, 2)]
    if min(counts) < 2:
        return [(record, 0) for record in records]
    # Full-width captions and figures delimit bands. Preserve the reading order
    # within each column rather than alternating rows from opposite columns.
    bands = []
    pending = []
    for record, side in sorted(tagged, key=lambda pair: pair[0][1]):
        full = side == 0 and record[2] - record[0] > width * 0.55
        if full:
            bands.extend(sorted(pending, key=lambda pair: (pair[1], pair[0][1])))
            pending = []
            bands.append((record, side))
        else:
            if side == 0:
                side = 1 if record[0] < mid else 2
            pending.append((record, side))
    bands.extend(sorted(pending, key=lambda pair: (pair[1], pair[0][1])))
    return bands


def pdf_blocks(data: bytes, *, order="columns") -> tuple[list[Block], int]:
    blocks = []
    raw = []
    section, reference = "章节未辨识", False
    with PDF_READ_LOCK, pymupdf.open(stream=data, filetype="pdf") as document:
        if document.is_encrypted:
            return [], 0
        pages = len(document)
        for page in document:
            records = [record for record in page.get_text("blocks") if record[6] == 0]
            ordered = (
                page_order(records, page.rect.width)
                if order == "columns"
                else [(record, 0) for record in sorted(records, key=lambda item: (item[1], item[0]))]
            )
            for record, column in ordered:
                lines = [line.strip() for line in record[4].strip().splitlines() if line.strip()]
                if not lines or len(lines) == 1 and lines[0].isdigit():
                    continue
                if len(lines) == 2 and re.fullmatch(r"(?:\d+(?:\.\d+)*\.?|[A-Z](?:\.\d+)*)", lines[0]):
                    lines = [" ".join(lines)]
                raw.append((page.number + 1, tuple(record[:4]), column, lines))

    for index, (page, box, column, lines) in enumerate(raw):
        current = []
        for number, value in enumerate(lines):
            is_reference = bool(REFERENCE.fullmatch(value))
            if is_reference:
                following = lines[number + 1 :] + [
                    line for *_, row in raw[index + 1 : index + 8] for line in row
                ]
                # A contents entry can be exactly "References" with a separate page number.
                # An actual bibliography starts with reference-like text nearby.
                probe = []
                for candidate in following[:14]:
                    if (
                        REFERENCE.fullmatch(candidate)
                        or HEADING.fullmatch(candidate)
                        or SECTION.fullmatch(candidate)
                        or LETTER_SECTION.fullmatch(candidate)
                    ):
                        break
                    probe.append(candidate)
                is_reference = bool(
                    re.search(
                        r"\[\d{1,4}\]\s+[A-Z]|(?:19|20)\d{2}[a-z]?\s*[.,)]|10\.\d{4,9}/", " ".join(probe)
                    )
                )
                if not is_reference:
                    continue
            appendix = bool(
                len(value.split()) <= 14 and (APPENDIX.match(value) or LETTER_SECTION.fullmatch(value))
            )
            heading = bool(HEADING.fullmatch(value) or SECTION.fullmatch(value))
            if heading and len(lines) > 1 and not re.match(r"^(?:[IVX]+\.|\d+(?:\.\d+)*\.? )", value):
                heading = False
            if is_reference or appendix or (heading and not reference):
                if current:
                    blocks.append(
                        Block(page, len(blocks), section, "\n".join(current), reference, box, column)
                    )
                    current = []
                section, reference = value, is_reference
            else:
                current.append(value)
        if current:
            blocks.append(Block(page, len(blocks), section, "\n".join(current), reference, box, column))
    return blocks, pages


def title_in(text: str, title: str) -> bool:
    body = normalized(clean(text))
    term = normalized(title)
    if term and f" {term} " in f" {body} ":
        return True
    # A line-break hyphen can disappear from a compound title in extracted text.
    if term and "-" in title:
        compact = normalized(re.sub(r"(?<=\w)[-–](?=\w)", "", title))
        return f" {compact} " in f" {body} "
    return False


def matches_version(blocks: list[Block], paper: Paper) -> bool:
    first = [block for block in blocks if block.page == 1][:16]
    text = "\n".join(block.text for block in first)
    if title_in(text, paper.title):
        return True
    if paper.doi and paper.doi in text.lower():
        return True
    # Some publisher versions insert a line, split ligatures or have a subtitle change.
    target = normalized(paper.title).split()
    if len(target) < 6 or not paper.authors:
        return False
    body = normalized(clean(text))
    surname = normalized(paper.authors[0].name).split()[-1]
    match = title_in(body, " ".join(target[:5])) and title_in(body, surname)
    return match and len(set(target) & set(body.split())) / len(set(target)) >= 0.85


def known_links(paper: Paper) -> list[PDFLink]:
    result = list(paper.pdf_links)
    if paper.arxiv_id:
        result.insert(0, PDFLink(url=f"https://arxiv.org/pdf/{paper.arxiv_id}", source="arXiv"))
    if paper.doi.startswith("10.18653/v1/"):
        identifier = paper.doi.split("/")[-1]
        if re.search(r"[a-z]", identifier) and re.fullmatch(r"[a-z0-9.-]+", identifier):
            if re.match(r"^[a-z]\d{2}-", identifier):
                identifier = identifier[0].upper() + identifier[1:]
            result.append(PDFLink(url=f"https://aclanthology.org/{identifier}.pdf", source="ACL Anthology"))
    if re.fullmatch(r"10\.21437/[a-z]+\.(?:19|20)\d{2}-\d+", paper.doi):
        archive = paper.doi.split("/")[-1].replace(".", "_", 1)
        result.append(
            PDFLink(url=f"https://www.isca-archive.org/{archive.split('-')[0]}/", source="ISCA Archive")
        )
    for url in paper.landing:
        identifier = arxiv_id(url)
        if identifier:
            result.append(PDFLink(url=f"https://arxiv.org/pdf/{identifier}", source="arXiv"))
        parsed = urlsplit(url)
        if parsed.hostname == "aclanthology.org" and parsed.path.strip("/"):
            result.append(PDFLink(url=url.rstrip("/").removesuffix(".pdf") + ".pdf", source="ACL Anthology"))
        if parsed.hostname in {"openreview.net", "www.openreview.net"} and parsed.path == "/forum":
            result.append(PDFLink(url=url.replace("/forum?", "/pdf?"), source="OpenReview"))
    return list({link.url: link for link in reversed(result)}.values())[::-1]


def isca_link(paper: Paper, scholarly: Scholarly) -> PDFLink | None:
    if not re.fullmatch(r"10\.21437/[a-z]+\.(?:19|20)\d{2}-\d+", paper.doi):
        return None
    landing = next((url for url in paper.landing if "isca-archive.org" in url), "")
    if not landing:
        response = scholarly.web.get(f"https://doi.org/{paper.doi}", "ISCA DOI 公开入口")
        landing = response.url if response else ""
    if urlsplit(landing).hostname not in {"isca-archive.org", "www.isca-archive.org"}:
        return None
    if landing.endswith(".html"):
        return PDFLink(url=landing.removesuffix(".html") + ".pdf", source="ISCA Archive")
    return None


def fallback_links(paper: Paper, scholarly: Scholarly):
    isca = isca_link(paper, scholarly)
    if isca:
        yield isca
    yield from scholarly.unpaywall(paper.doi)
    result = scholarly.oa("/works", search=paper.title, per_page=4)
    for item in (result or {}).get("results") or []:
        candidate = open_alex_paper(item)
        if same_paper(paper, candidate):
            yield from known_links(candidate)
    for candidate in scholarly.arxiv_search(paper.title):
        if same_paper(paper, candidate):
            yield from candidate.pdf_links
    # For a landing page already indexed as OA, honor explicit PDF metadata.
    open_hosts = {"aclanthology.org", "openreview.net", "www.isca-archive.org", "isca-archive.org"}
    for url in [link for link in paper.landing if urlsplit(link).hostname in open_hosts][:2]:
        response = scholarly.web.get(url, "公开文献落地页")
        if response:
            soup = BeautifulSoup(response.data, "html.parser")
            pdf = soup.find("meta", attrs={"name": "citation_pdf_url"})
            if pdf and pdf.get("content"):
                yield PDFLink(url=urljoin(response.url, pdf["content"]), source="开放平台 PDF 元数据")


def try_links(
    paper: Paper, links, scholarly: Scholarly, tried: dict[str, str]
) -> tuple[Document | None, list[Block]]:
    for link in links:
        if link.url in tried or (link.source == "ISCA Archive" and link.url.endswith("/")):
            continue
        if len(tried) >= 8:
            break
        reply = scholarly.web.get(link.url, link.source, pdf=True)
        if not reply:
            tried[link.url] = scholarly.web.last_error
            continue
        try:
            blocks, pages = pdf_blocks(reply.data)
        except (RuntimeError, ValueError):
            tried[link.url] = "pdf_parse_error"
            continue
        if not blocks or not matches_version(blocks, paper):
            tried[link.url] = "empty_or_version_mismatch"
            continue
        tried[link.url] = "matched_pdf"
        save_blocks(scholarly.web.store, reply.sha256, blocks, pages)
        return Document(source=link.source, url=reply.url, sha256=reply.sha256, file=reply.file), blocks
    return None, []


def save_blocks(store: Store, digest: str, blocks: list[Block], pages: int) -> None:
    store.put(
        f"document_text_v3:{digest}",
        {"sha256": digest, "pages": pages, "blocks": [asdict(block) for block in blocks]},
    )


def read_document(document: Document, paper: Paper, store: Store, *, order="columns") -> list[Block]:
    path = store.directory / document.file
    if not path.is_file():
        return []
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != document.sha256:
        return []
    saved = store.get(f"document_text_v3:{document.sha256}") if order == "columns" else None
    try:
        if saved:
            blocks = [Block(**record) for record in saved["blocks"]]
        else:
            blocks, pages = pdf_blocks(data, order=order)
            if order == "columns":
                save_blocks(store, document.sha256, blocks, pages)
    except (RuntimeError, ValueError):
        return []
    return blocks if matches_version(blocks, paper) else []
