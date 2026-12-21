from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .fulltext import Block, clean, title_in
from .models import Excerpt, Paper, ReferenceMatch, canonical_doi, normalized

NUMBERED = re.compile(r"^\s*(?:\[\s*(\d{1,4})\s*\]|(\d{1,3})\.\s+)(?=\s*[A-ZÀ-Þ])")
NAME = r"[A-ZÀ-Þ][\wÀ-ž’'-]*\.?"
AUTHORS = re.compile(
    rf"^(?:(?P<inverted>{NAME}),\s+(?:[A-Z]\.(?:\s*|$)){{1,4}}|"
    rf"(?P<direct>{NAME}(?:\s+{NAME}){{1,4}}?)(?=,|\s+and\s|\.\s+[A-Z\d]))"
)
DATE = re.compile(r"(?<![\d./])((?:19|20)\d{2}[a-z]?)(?!\.\d)(?=[.\s,;)\]]|$)", re.I)
DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:a-z0-9]+", re.I)
NUMERIC = re.compile(r"\[\s*\d{1,4}(?:\s*[-–—,;]\s*\d{1,4})*\s*\]")
AUTHOR_YEAR = re.compile(
    rf"\b{NAME}(?:\s+et\s+al\.?|\s+(?:and|&)\s+{NAME})?\s*(?:\(\s*|,\s+)(?:19|20)\d{{2}}[a-z]?\b"
)
SENTENCES = re.compile(r"(?<!\bet al\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<=[.!?])\s+(?=[A-Z“\[(])")
CAPTION = re.compile(r"^(?:Table|Tab\.)\s*([IVX]+|\d+[a-z]?)\s*(?:[:.]|$|\s)", re.I)
METRICS = re.compile(r"\b\d+(?:\.\d+|%)\s*(?:\([\d.]+\)\s*)?(?:[|–-]\s*)?\d+(?:\.\d+|%)")


@dataclass
class Entry:
    number: int | None
    author: str
    year: str
    text: str
    page: int


@dataclass
class Location:
    excerpts: list[Excerpt]
    reference: ReferenceMatch | None
    reason: str


def author_key(line: str) -> str:
    match = AUTHORS.match(line)
    if not match:
        return ""
    return normalized(match["inverted"] or match["direct"]).split()[-1]


def entries(blocks: list[Block]) -> list[Entry]:
    lines = [
        (line, block.page, n == 0)
        for block in blocks
        if block.reference
        for n, line in enumerate(block.text.splitlines())
    ]
    if not lines:
        return []
    declared = [int(match[1] or match[2]) for line, _, _ in lines if (match := NUMBERED.match(line))]
    numbered = (
        len(set(declared)) >= 3 or 1 in declared or any(re.match(r"^\[\d+\]", line) for line, _, _ in lines)
    )
    result = []
    current: list[str] = []
    page, number, author = lines[0][1], None, ""

    def finish() -> None:
        if not current:
            return
        text = clean("\n".join(current))
        if not text:
            return
        # The first bibliographic year is usually the author–year key. A year
        # following a volume or journal title is still useful for numeric styles.
        date = DATE.search(text)
        result.append(Entry(number, author, date[1].lower() if date else "", text, page))

    for index, (line, line_page, block_start) in enumerate(lines):
        marker = NUMBERED.match(line) if numbered else None
        first = line[marker.end() :].lstrip() if marker else line
        key = author_key(first)
        if not numbered and not key and block_start:
            following = lines[index + 1][0] if index + 1 < len(lines) else ""
            if re.fullmatch(rf"{NAME}(?:\s+{NAME}){{1,3}}", line) and following:
                key = author_key(f"{line} {following}")
        # Continuation lines with another coauthor can look like a first
        # author. Author-year references start at block boundaries, or follow
        # a finished entry within a block.
        previous = clean("\n".join(current))
        completed_entry = bool(DATE.search(previous)) and bool(
            current and current[-1].rstrip().endswith((".", ")", "–"))
        )
        if marker or (not numbered and key and (not current or completed_entry)):
            finish()
            current, page = [], line_page
            number = int(marker[1] or marker[2]) if marker else None
            author = key
        current.append(first)
    finish()
    return result


def target_surname(target: Paper) -> str:
    return (
        normalized(target.authors[0].name).split()[-1]
        if target.authors and normalized(target.authors[0].name)
        else ""
    )


def match_entry(bibliography: list[Entry], target: Paper, relaxed: bool) -> tuple[ReferenceMatch | None, str]:
    matches = []
    title = normalized(target.title)
    surname = target_surname(target)
    for entry in bibliography:
        dois = {canonical_doi(match[0].rstrip(".,;)")) for match in DOI.finditer(entry.text)}
        arxiv = bool(
            target.arxiv_id
            and re.search(
                rf"(?:arxiv[\s:/]+|abs/){re.escape(target.arxiv_id)}(?:v\d+)?(?![\d.](?=\d)|\d)",
                entry.text,
                re.I,
            )
        )
        exact = title_in(entry.text, target.title)
        same_author = bool(surname and entry.author == surname)
        date_close = bool(target.year and entry.year and abs(int(entry.year[:4]) - target.year) <= 1)
        if target.doi and target.doi in dois:
            score, method = 5, "doi"
        elif arxiv:
            score, method = 4, "arxiv_id"
        elif exact and (same_author or not surname or not entry.author):
            if target.doi and dois and not target.doi.startswith("10.48550/"):
                continue
            score, method = 3, "title_author" if same_author else "exact_title"
        elif relaxed and same_author and date_close:
            actual = normalized(entry.text)
            if len(title.split()) < 5 or not (
                title_in(actual, " ".join(title.split()[:5])) and title_overlap(title, actual) >= 0.72
            ):
                continue
            if target.doi and dois:
                continue
            score, method = 2, "short_title_author_year"
        else:
            continue
        matches.append((score, method, entry))
    if not matches:
        return None, "reference_not_found"
    matches.sort(key=lambda item: item[0], reverse=True)
    score, method, entry = matches[0]
    if len(matches) > 1 and matches[1][0] == score:
        return None, "reference_ambiguous"
    key = entry.author or surname
    year = entry.year
    if year and any(
        other is not entry and other.author == key and other.year == year for other in bibliography
    ):
        year = ""
    digest = hashlib.sha256(f"{entry.page}:{entry.number}:{entry.text}".encode()).hexdigest()[:12]
    return ReferenceMatch(
        reference_id=f"R-{digest}",
        method=method,
        text=entry.text,
        page=entry.page,
        number=entry.number,
        author_key=key,
        year_key=year,
    ), ""


def title_overlap(title: str, entry: str) -> float:
    title_tokens, entry_tokens = title.split(), entry.split()
    matches = SequenceMatcher(None, title_tokens, entry_tokens, autojunk=False).get_matching_blocks()
    return sum(match.size for match in matches) / len(title_tokens)


def model_alias(target: Paper) -> str:
    prefix = target.title.split(":", 1)[0].split()
    if (
        ":" in target.title
        and len(prefix) == 1
        and re.fullmatch(r"[A-Z][a-z]{2,}[A-Z][a-z]+[A-Za-z0-9]*", prefix[0])
    ):
        return prefix[0]
    for token in prefix[:5]:
        if re.fullmatch(
            r"(?:[A-Z]{2,}[a-z]{2,}[A-Za-z0-9]*|[A-Z][a-z]{2,}[A-Z]{2,}[A-Za-z0-9]*|[A-Z][A-Za-z0-9]+-[A-Z][A-Za-z0-9]+)",
            token,
        ):
            return token
    return ""


def number_in(marker: str, target: int) -> bool:
    for group in re.split("[,;]", marker[1:-1]):
        numbers = [int(value) for value in re.findall(r"\d+", group)]
        if numbers[0] <= target <= numbers[-1]:
            return True
    return False


def numeric_setting(text: str, marker: str) -> bool:
    # Time ranges and architecture vectors are not bibliography indices.
    numbers = re.findall(r"\d+", marker)
    return bool(
        NUMERIC.fullmatch(marker)
        and (
            (len(numbers) >= 3 and len(set(numbers)) < len(numbers))
            or re.search(
                re.escape(marker) + r"\s*(?:min(?:utes?)?|seconds?|ms|hours?|Hz|kHz|layers?|°C)\b", text, re.I
            )
        )
    )


def named_usage(text: str, target: Paper) -> str:
    """Isolate a direct named action when a separate dataset citation follows."""
    alias = model_alias(target)
    if not alias:
        return ""
    # Another object can carry its own citation in a separate predicate.
    action = re.match(
        rf"^(?:We|Our (?:model|system)) (?:employ|use|utilize|adopt|leverage|extend|build on)s? "
        rf"{re.escape(alias)}\s*(?:\[\d+\]|\([^();]{{1,60}}(?:19|20)\d{{2}}[a-z]?\))"
        rf"(?: to [^()[\];]{{3,120}}?)?(?=,? (?:and|while) (?:we )?(?:evaluat|test|train|use|compare))",
        text,
    )
    if action and not grouped(action[0]):
        return action[0]
    direct = re.match(
        rf"^We (?:employ|use|utilize|adopt|leverage) {re.escape(alias)} "
        rf"\([^();]{{1,60}}(?:19|20)\d{{2}}[a-z]?\) to [^()[\];]{{8,160}}?"
        rf"(?= \([A-Z][^()]*?(?:19|20)\d{{2}}[a-z]?\))",
        text,
    )
    return direct[0] if direct and not grouped(direct[0]) else ""


def markers(text: str, reference: ReferenceMatch, target: Paper, *, relaxed: bool) -> list[str]:
    found = [
        match[0]
        for match in NUMERIC.finditer(text)
        if reference.number is not None
        and number_in(match[0], reference.number)
        and not numeric_setting(text, match[0])
    ]
    if reference.author_key and reference.year_key:
        pattern = (
            rf"\b{re.escape(reference.author_key)}(?:\s+et\s+al\.?|\s+(?:and|&)\s+{NAME})?"
            rf"(?:\s*,\s*|\s*\(\s*|\s+){reference.year_key}\b\)?"
        )
        found.extend(match[0] for match in re.finditer(pattern, text, re.I))
    identifiers = [target.doi, target.arxiv_id]
    for identifier in filter(None, identifiers):
        found.extend(
            match[0] for match in re.finditer(rf"(?<![\w.]){re.escape(identifier)}(?!\w)", text, re.I)
        )
    alias = model_alias(target)
    if not found and relaxed and alias:
        found.extend(match[0] for match in re.finditer(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", text))
    return list(dict.fromkeys(found))


def grouped(text: str) -> bool:
    numbers = list(NUMERIC.finditer(text))
    return (
        len(numbers) > 1
        or bool(numbers and AUTHOR_YEAR.search(text))
        or any(re.search(r"[,;–—-]", match[0]) for match in numbers)
        or len(re.findall(r"\b(?:19|20)\d{2}[a-z]?\b", text)) > 1
    )


def independent_clauses(sentence: str) -> list[str]:
    boundaries = [0]
    for separator in re.finditer(r";\s+|,\s+(?:and|while|whereas)\s+", sentence, re.I):
        prefix = sentence[: separator.start()]
        if prefix.count("(") == prefix.count(")") and prefix.count("[") == prefix.count("]"):
            boundaries.extend((separator.start(), separator.end()))
    boundaries.append(len(sentence))
    return [sentence[start:end].strip() for start, end in zip(boundaries[::2], boundaries[1::2])]


def table_caption(blocks: list[Block], index: int) -> str:
    block = blocks[index]
    options = []
    for relative, other in enumerate(blocks[max(0, index - 14) : index + 7]):
        if other is block or other.page != block.page or other.reference:
            continue
        if other.column and block.column and other.column != block.column:
            continue
        text = clean(other.text)
        if CAPTION.match(text) and len(text) <= 280:
            y_distance = min(abs(block.box[1] - other.box[3]), abs(block.box[3] - other.box[1]))
            if y_distance <= 220:
                options.append((y_distance, relative, text))
    return min(options)[2] if options else ""


def locate_detail(
    blocks: list[Block], target: Paper, *, expanded=False, relaxed=False, binding=None
) -> Location:
    reference, reason = (binding, "") if binding else match_entry(entries(blocks), target, relaxed)
    if not reference:
        return Location([], None, reason)
    output: list[Excerpt] = []
    seen = set()

    def add(
        quote: str, paragraph: str, anchors: list[str], source: list[Block], location: str, caption: str = ""
    ) -> None:
        block = source[0]
        key = (block.page, location, quote)
        if key in seen:
            return
        seen.add(key)
        excerpt_id = hashlib.sha256(f"{block.page}:{block.number}:{location}:{quote}".encode()).hexdigest()[
            :12
        ]
        comparison = bool(
            caption and METRICS.search(quote) and not re.search(r"overview|list of|taxonomy", caption, re.I)
        )
        output.append(
            Excerpt(
                quote=quote,
                context=paragraph,
                page=block.page,
                end_page=source[-1].page,
                section=block.section,
                anchor="; ".join(anchors),
                span_id=f"S-{excerpt_id}",
                block=block.number,
                blocks=[part.number for part in source],
                table_comparison=comparison,
                location=location,
                marker_grouped=grouped(quote),
                reference_id=reference.reference_id,
                table_caption=caption,
                probe_source="reference_linked_name"
                if anchors == [model_alias(target)]
                else "citation_marker",
            )
        )

    for index, block in enumerate(blocks):
        if block.reference:
            continue
        text = clean(block.text)
        lines = block.text.splitlines()
        numeric_lines = [line for line in lines if METRICS.search(line)]
        caption = table_caption(blocks, index) if numeric_lines or len(lines) >= 4 else ""
        table_rows = bool(
            caption
            and (
                len(numeric_lines) >= 2
                or len(numeric_lines) == 1
                and text.count("|") >= 4
                and len(text.split()) < 45
            )
        )
        if table_rows:
            for line_index, line in enumerate(lines):
                row = clean(line)
                # A PDF can merge multiple cells into one text line. Keep only
                # the target row when an inline separator gives a clear boundary.
                if "; " in row and "|" in row:
                    row = next(
                        (
                            part
                            for part in row.split("; ")
                            if METRICS.search(part) and markers(part, reference, target, relaxed=True)
                        ),
                        row,
                    )
                anchors = markers(row, reference, target, relaxed=True)
                if not anchors:
                    continue
                if (
                    not METRICS.search(row)
                    and line_index + 1 < len(lines)
                    and re.match(r"^\s*[\d.–-]", lines[line_index + 1])
                ):
                    row = clean(f"{line} {lines[line_index + 1]}")
                if METRICS.search(row):
                    add(row, f"{caption}\n{row}", anchors, [block], "table", caption)
            continue
        if (
            caption
            and len(lines) >= 4
            and sum(
                bool(markers(line, reference, target, relaxed=False)) or bool(NUMERIC.search(line))
                for line in lines
            )
            >= 3
        ):
            # Literature inventory without performance measurements.
            for line in lines:
                row = clean(line)
                anchors = markers(row, reference, target, relaxed=False)
                if anchors and len(row) <= 300:
                    add(row, f"{caption}\n{row}", anchors, [block], "table", caption)
            continue
        if CAPTION.match(text) or (len(text) < 30 and not re.search(r"[\[.(]", text)):
            continue
        source = [block]
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        if (
            following
            and following.section == block.section
            and not following.reference
            and following.page <= block.page + 1
            and not re.search(r"[.!?]$|\)$", text)
            and re.match(r"^(?:[a-z]|\[\d)", following.text)
            and len(text) > 45
        ):
            # Column/page continuation is allowed only when the first block
            # has no terminal punctuation and the next starts mid-sentence.
            source.append(following)
        paragraph = clean("\n".join(item.text for item in source))
        sentences = SENTENCES.split(paragraph)
        for n, sentence in enumerate(sentences):
            anchors = markers(sentence, reference, target, relaxed=relaxed)
            if not anchors:
                continue
            if len(source) > 1 and sentence in clean(following.text):
                continue
            supporting = [block] if sentence in text else source
            context = paragraph if expanded else " ".join(sentences[max(0, n - 1) : n + 2])
            if len(sentence) <= 1800:
                add(sentence, context[:6000], anchors, supporting, "body")
            if expanded and grouped(sentence):
                for clause in [*independent_clauses(sentence), named_usage(sentence, target)]:
                    direct = markers(clause, reference, target, relaxed=False)
                    if direct and len(clause) <= 300 and not grouped(clause):
                        add(clause, context[:6000], direct, supporting, "body")
    return Location(output, reference, "" if output else "anchor_not_found")
