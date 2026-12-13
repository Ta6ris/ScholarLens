from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from urllib.parse import urljoin, urlsplit

import pymupdf
from bs4 import BeautifulSoup

from .models import Document, Excerpt, PDFLink, Paper, normalized, same_paper
from .scholarly import Scholarly, arxiv_id, open_alex_paper

REFERENCE = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?(?:references|bibliography|参考文献)\s*\.?\s*$", re.I)
HEADING = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+|[IVX]+\.\s+)?(?:abstract|introduction|related (?:work|research)|"
    r"background|method(?:ology|s)?|approach|experiments?|experimental (?:settings?|setup|results)|"
    r"evaluation|(?:datasets?|data)(?:\s+.{0,45})?|results?|discussion|conclusions?|limitations|appendix)\.?$",
    re.I,
)
NUM_ENTRY = re.compile(r"(?m)^\s*(?:\[\s*(\d{1,4})\s*\]|(\d{1,4})\.\s+)(?=\s*\S)")
NUM_CITATION = re.compile(r"\[\s*\d{1,4}(?:\s*[-–—,;]\s*\d{1,4})*\s*\]")
SENTENCE_END = re.compile(r"(?<!\bet al\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<=[.!?])\s+(?=[A-Z“\[(])")
TABLE = re.compile(r"^(?:Table|Tab\.)\s+\d+[a-z]?\s*[:.]", re.I)


@dataclass
class Block:
    page: int
    number: int
    section: str
    text: str
    reference: bool
    box: tuple[float, float, float, float]


def clean(text: str) -> str:
    text = re.sub(r"(?<=\w)[\u00ad-][ \t]*\r?\n[ \t]*(?=[a-z])", "", text)
    return " ".join(text.replace("\u00ad", "").split())


def pdf_blocks(data: bytes) -> tuple[list[Block], int]:
    blocks = []
    section, reference = "章节未辨识", False
    with pymupdf.open(stream=data, filetype="pdf") as document:
        if document.is_encrypted:
            return [], 0
        pages = len(document)
        for page in document:
            for record in page.get_text("blocks"):
                if record[6] != 0:
                    continue
                # Intra-column ordering comes from the document content stream.
                lines = record[4].strip().splitlines()
                if (not reference and len(lines) == 2 and re.fullmatch(r"\d+(?:\.\d+)*\.?", lines[0].strip())
                        and re.fullmatch(r"[A-Z][^.!?]{2,105}", lines[1].strip())):
                    section = clean(" ".join(lines))
                    continue
                current = []
                for line in lines:
                    value = line.strip()
                    is_section = bool(HEADING.fullmatch(value) or re.match(r"^\d+(?:\.\d+)+\s+[A-Z].{2,65}$", value))
                    if is_section and reference and not value.lower().startswith("appendix"):
                        is_section = False
                    if REFERENCE.fullmatch(value) or is_section:
                        if current:
                            blocks.append(Block(page.number + 1, len(blocks), section, "\n".join(current),
                                                reference, tuple(record[:4])))
                            current = []
                        section, reference = value, bool(REFERENCE.fullmatch(value))
                    elif value:
                        current.append(line)
                if current:
                    blocks.append(Block(page.number + 1, len(blocks), section, "\n".join(current),
                                        reference, tuple(record[:4])))
    return blocks, pages


def title_in(text: str, title: str) -> bool:
    body = normalized(clean(text))
    term = normalized(title)
    return bool(term and f" {term} " in f" {body} ")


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
    return match and len(set(target) & set(body.split())) / len(set(target)) >= .85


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
        result.append(PDFLink(url=f"https://www.isca-archive.org/{archive.split('-')[0]}/", source="ISCA Archive"))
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


def try_links(paper: Paper, links, scholarly: Scholarly, tried: dict[str, str]) -> tuple[Document | None, list[Block]]:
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
        text = {"sha256": reply.sha256, "pages": pages, "blocks": [asdict(block) for block in blocks]}
        scholarly.web.store.put(f"document_text:{reply.sha256}", text)
        return Document(source=link.source, url=reply.url, sha256=reply.sha256, file=reply.file), blocks
    return None, []


def references(blocks: list[Block], target: Paper) -> tuple[set[int], bool, set[str]]:
    bibliography = "\n".join(block.text for block in blocks if block.reference)
    if not bibliography:
        return set(), False, set()

    def exact(text: str) -> bool:
        flat = clean(text).lower()
        return bool(
            title_in(text, target.title) or (target.doi and target.doi in flat)
            or (target.arxiv_id and re.search(rf"(?<![\d.]){re.escape(target.arxiv_id)}(?:v\d+)?(?!\d)", flat))
        )

    entries = list(NUM_ENTRY.finditer(bibliography))
    numbers = set()
    for index, marker in enumerate(entries):
        end = entries[index + 1].start() if index + 1 < len(entries) else len(bibliography)
        text = bibliography[marker.end():end]
        if exact(text):
            numbers.add(int(marker[1] or marker[2]))
    found = bool(numbers or exact(bibliography))
    if not target.authors or not target.year:
        return numbers, found, set()
    surname = normalized(target.authors[0].name).split()[-1]
    # Derive name-year keys, including letter suffixes, from the exact bibliography
    # entry. The published year can belong to a different work of the same surname.
    lines = bibliography.splitlines()
    name_token = r"[A-ZÀ-Þ][\wÀ-ž’'-]*\.?"
    header = re.compile(rf"^\s*(?:\[\d+\]\s*)?({name_token}(?:\s+{name_token}){{1,4}})(?=,|\.\s|\s+and\s)")
    headers = [(index, match[1].strip("."))
               for index, line in enumerate(lines) if (match := header.match(line))]
    matches: dict[str, list[bool]] = {}
    for position, (index, first) in enumerate(headers):
        if normalized(first).split()[-1] != surname:
            continue
        stop = headers[position + 1][0] if position + 1 < len(headers) else len(lines)
        nearby = "\n".join(lines[index:min(stop, index + 12)])
        dated = re.search(r"(?<![\d.])((?:19|20)\d{2}[a-z]?)\s*[.,)]", nearby)
        if dated:
            matches.setdefault(dated[1], []).append(exact(nearby))
    years = {year for year, result in matches.items() if result == [True]}
    return numbers, found, years


def expands_number(anchor: str, numbers: set[int]) -> bool:
    for part in re.split("[,;]", anchor[1:-1]):
        edges = [int(value) for value in re.findall(r"\d+", part)]
        if len(edges) == 1 and edges[0] in numbers:
            return True
        if len(edges) == 2 and any(edges[0] <= number <= edges[1] for number in numbers):
            return True
    return False


def locate(blocks: list[Block], target: Paper, *, expanded=False) -> tuple[list[Excerpt], bool]:
    numbers, has_reference, years = references(blocks, target)
    output = []
    author_year = None
    if has_reference and years and target.authors:
        surname = normalized(target.authors[0].name).split()[-1]
        alternatives = "|".join(re.escape(year) for year in sorted(years, reverse=True))
        author_year = re.compile(
            rf"\b{re.escape(surname)}(?:\s+et\s+al\.?|\s+(?:and|&)\s+[\wÀ-ž'-]+)?"
            rf"(?:\s*,\s*|\s*\(\s*|\s+)(?:{alternatives})\b\)?", re.I,
        )

    def markers_for(text: str) -> list[str]:
        markers = [match[0] for match in NUM_CITATION.finditer(text) if expands_number(match[0], numbers)]
        if not markers and author_year:
            markers = [match[0] for match in author_year.finditer(text)]
        if not markers and has_reference and title_in(text, target.title):
            markers = ["目标论文标题"]
        return markers

    for index, block in enumerate(blocks):
        if block.reference:
            continue
        text = clean(block.text)
        captions = [clean(item.text) for item in blocks[max(0, index - 10):index]
                    if item.page == block.page and TABLE.match(clean(item.text))]
        if captions and text.count("|") >= 4:
            rows = [clean(line) for line in block.text.splitlines()]
            for number, row in enumerate(rows):
                anchors = markers_for(row)
                if not anchors:
                    continue
                if "|" not in row and number + 1 < len(rows) and re.match(r"^[\d.-]+\s*\|", rows[number + 1]):
                    row += " " + rows[number + 1]
                if not re.search(r"\d(?:\.\d+)?\s*\|\s*\d", row) or len(row) > 300:
                    continue
                span = hashlib.sha256(f"{block.page}:{block.number}:table:{row}".encode()).hexdigest()[:12]
                output.append(Excerpt(quote=row, context=captions[-1] + "\n" + text[:1350], anchor="; ".join(anchors),
                                      page=block.page, section=captions[-1][:150], span_id=f"S-{span}",
                                      block=block.number, table_comparison=True))
            if any(span.block == block.number and span.table_comparison for span in output):
                continue
        sentences = SENTENCE_END.split(text)
        for sentence_index, sentence in enumerate(sentences):
            markers = markers_for(sentence)
            if not markers:
                continue
            if expanded and sentence_index + 1 < len(sentences):
                following = sentences[sentence_index + 1]
                if (len(sentence) + len(following) < 298
                        and re.match(r"(?:In (?:our|these) experiments,?\s+)?(?:We|we)\s+", following)
                        and re.search(r"\b(?:this|that|the same)\s+(?:dataset|corpus|method|approach|model)\b", following, re.I)):
                    position = text.find(sentence)
                    if position >= 0:
                        sentence = text[position:position + len(sentence) + 1 + len(following)]
            if len(sentence) > 900:
                location = text.find(markers[0])
                if location >= 0:
                    sentence = text[max(0, location - 390):location + 410]
            if expanded:
                neighbors = [item for item in blocks[max(0, index - 1):index + 2]
                             if not item.reference and item.page == block.page and item.section == block.section]
                context = clean("\n".join(item.text for item in neighbors))
                position = context.find(sentence)
                context = context[max(0, position - 650):max(0, position) + len(sentence) + 650]
            else:
                position = text.find(sentence)
                context = text[max(0, position - 220):max(0, position) + len(sentence) + 220]
            span = hashlib.sha256(f"{block.page}:{block.number}:{sentence_index}:{sentence}".encode()).hexdigest()[:12]
            output.append(Excerpt(quote=sentence, context=context, anchor="; ".join(markers),
                                  page=block.page, section=block.section, span_id=f"S-{span}", block=block.number))
    return output[:24], has_reference
