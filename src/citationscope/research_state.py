"""Relation-local research state and reproducible document observations."""
from collections import Counter
from dataclasses import dataclass, field
import hashlib
import json
import re

from .fulltext import clean
from .locator import entries
from .models import normalized

READ_TOOLS = {"search_document", "read_page", "read_section", "read_table", "read_context"}


def fingerprint(tool, argument, version="", subject="", question=""):
    value = normalized(argument)
    if tool == "read_page" and value.isdecimal():
        value = str(int(value))
    if tool in {"search_document", "read_section"}:
        value = " ".join(sorted(set(value.split())))
    return (tool, value, version, subject, normalized(question))


def fragment_id(digest, locator, text):
    return "S-" + hashlib.sha256(json.dumps([digest, locator, text]).encode()).hexdigest()[:20]


@dataclass
class ResearchState:
    subject: str
    history: list[dict] = field(default_factory=list)
    attempts: set[tuple] = field(default_factory=set)
    claims: dict[str, dict] = field(default_factory=dict)
    questions: dict[str, str] = field(default_factory=dict)
    hypotheses: list[str] = field(default_factory=list)
    feedback: list = field(default_factory=list)
    observed: set[str] = field(default_factory=set)
    last_progress: int = 0
    stalled: int = 0
    review_returns: int = 0
    review_return_step: int = 0
    completed_review: bool = False
    contradictions: list[str] = field(default_factory=list)

    def observe(self, item, progress=False):
        item["progress"] = "NEW_EVIDENCE" if progress else "NO_PROGRESS"
        self.history.append(item)
        if progress:
            self.last_progress, self.stalled = len(self.history), 0
        else:
            self.stalled += 1


class DocumentIndex:
    def __init__(self, document, blocks, location):
        self.digest = document.sha256 if document else ""
        self.fragments = {}
        self.bound = {s.span_id: s for s in location.excerpts}
        self.sections = list(dict.fromkeys(b.section for b in blocks if b.section and not b.reference))
        self.pages = sorted({b.page for b in blocks if not b.reference})
        self.paragraphs = []
        for b in blocks:
            if b.reference:
                continue
            text = clean(b.text)
            if not text:
                continue
            # Retain the block and offset for every returned sentence/chunk.
            offset = 0
            for part in re.split(r"(?<=[.!?。])\s+(?=[A-Z\d])", text):
                for start in range(0, len(part), 650):
                    snippet = part[start:start + 650]
                    key = fragment_id(self.digest, (b.number, offset + start), snippet)
                    self.fragments[key] = dict(evidence_id=key, document_id=self.digest, page=b.page,
                                               section=b.section, paragraph_id=b.number,
                                               offset=offset + start, text=snippet, anchor="", source_hash=self.digest)
                    self.paragraphs.append(key)
                offset += len(part) + 1
        for s in self.bound.values():
            self.fragments[s.span_id] = dict(evidence_id=s.span_id, document_id=self.digest, page=s.page,
                section=s.section, text=s.quote, anchor=s.anchor, paragraph_id=s.block, source_hash=self.digest,
                grouped=s.marker_grouped, location=s.location, end_page=s.end_page)
        self.diagnostics = dict(references=len(entries(blocks)), pages=len(self.pages),
                                body_fragments=len(self.paragraphs), bound=len(self.bound),
                                table_spans=sum(s.location == "table" for s in self.bound.values()),
                                flags=[flag for flag, relevant in {
                                    "bibliography_unresolved": bool(blocks and not location.reference),
                                    "empty or scanned": not self.paragraphs,
                                    "possible_encoding_damage": any(b.text.count("\ufffd") > 3 for b in blocks),
                                    "no_bound_passage": not location.excerpts,
                                }.items() if relevant])

    def read(self, action, arg, observed):
        key = normalized(arg)
        if not key:
            return []
        context = self.bound.get(arg) if action == "read_context" else None
        rows = []
        for ident in self.paragraphs:
            row = self.fragments[ident]
            if (action == "read_page" and key.isdecimal() and row["page"] == int(key)
                    or action == "read_section" and key in normalized(row["section"])
                    or action == "search_document" and all(word in normalized(row["text"]).split() for word in key.split())
                    or context and row["page"] in {context.page, context.end_page}
                    and abs(row["paragraph_id"] - context.block) <= 2):
                rows.append(row)
        if action == "read_context" and context and len(context.context) > len(context.quote):
            # Locator context can span multiple blocks. Anchor the window to the bound span.
            key = fragment_id(self.digest, arg, context.context)
            row = {**self.fragments[arg], "evidence_id": key, "text": context.context, "context_of": arg}
            self.fragments[key] = row
            rows.insert(0, row)
        if action == "read_table":
            rows = [self.fragments[s.span_id] for s in self.bound.values()
                    if s.location == "table" and (arg == s.span_id or key == str(s.page))]
        return sorted(rows, key=lambda row: row["evidence_id"] in observed)[:7]

    def context(self, state, tools, goal, target, citing, remaining, problem):
        # Preserve method/experiment and discussion coverage even with long bibliographies.
        groups = Counter()
        anchors = []
        for row in self.fragments.values():
            if row["evidence_id"] in self.bound and groups[row["section"]] < 4:
                anchors.append({**row, "text": row["text"][:1100]})
                groups[row["section"]] += 1
        terms = set(normalized(" ".join([target, *state.questions, *state.hypotheses])).split())
        memory = sorted((self.fragments[k] for k in state.observed if k in self.fragments and k not in self.bound),
                        key=lambda row: (-len(terms.intersection(normalized(row["text"]).split())), row["evidence_id"]))[:6]
        return dict(goal=goal, target=target, citing=citing, remaining=remaining, problem=problem,
                    sections=self.sections[:40], pages=self.pages, available_tools=tools, diagnostics=self.diagnostics,
                    evidence=anchors[:24], relevant_memory=memory, questions=state.questions,
                    hypotheses=state.hypotheses, contradictions=state.contradictions[-8:],
                    verified_claims=[{k: c.get(k) for k in ("claim_id", "kind", "role", "supporting_evidence_ids")}
                                     for c in state.claims.values()],
                    recent_observations=[{**obs, "hits": [{**row, "text": row["text"][:1000]}
                        for row in obs.get("hits", [])[:4] if row["evidence_id"] not in {x["evidence_id"] for x in memory}]}
                        for obs in state.history[-3:]], feedback=state.feedback[-8:],
                    progress={"status": "STALLED" if state.stalled >= 2 else "ACTIVE",
                              "last_new_evidence_step": state.last_progress,
                              "attempted_paths": [list(x[:2]) for x in sorted(state.attempts)][-20:]})
