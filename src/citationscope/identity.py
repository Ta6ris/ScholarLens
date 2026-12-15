from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .models import Author, Citation, Decision, Evidence, Identity, Status, normalized
from .research_profiles import person_key
from .scholarly import OA, S2, Scholarly, affiliations_match, person_matches

FELLOWS = "https://www.aclweb.org/portal/acl-fellows"


def institutions(record: dict) -> list[str]:
    candidates = record.get("last_known_institutions") or []
    if not candidates:
        candidates = [row.get("institution") or {} for row in (record.get("affiliations") or [])[-4:]]
    return list(dict.fromkeys(row["display_name"] for row in candidates if row.get("display_name")))


def overlapping(first: list[str], second: list[str]) -> bool:
    return any(affiliations_match(left, right) for left in first for right in second)


class Identities:
    def __init__(self, scholarly: Scholarly, followups: int):
        self.scholarly, self.remaining = scholarly, followups
        self.store = scholarly.web.store
        self.directory: dict[str, dict] = {}
        self.fellows: dict[str, list[str]] | None = None
        self.fellows_source: dict = {}

    def load_graph_profiles(self, evidence: Evidence | Citation) -> None:
        authors = evidence.citing.authors if isinstance(evidence, Evidence) else evidence.paper.authors
        self.load_authors(authors)

    def load_authors(self, authors):
        identifiers = sorted({
            author.openalex_id.rsplit("/", 1)[-1] for author in authors
            if author.openalex_id and author.openalex_id.rsplit("/", 1)[-1] not in self.directory
        })
        if not identifiers:
            return
        for start in range(0, len(identifiers), 40):
            batch = identifiers[start:start + 40]
            for identifier in batch:
                self.directory[identifier] = self.store.get(f"identity_graph:{identifier}") or {}
            missing = [identifier for identifier in batch if not self.directory[identifier]]
            if not missing:
                continue
            reply = self.scholarly.oa("/authors", filter="openalex:" + "|".join(missing), per_page=len(missing))
            for result in (reply or {}).get("results") or []:
                identifier = (result.get("id") or "").rsplit("/", 1)[-1]
                if identifier in missing:
                    self.directory[identifier] = result
                    self.store.put(f"identity_graph:{identifier}", result)

    def official_roles(self, author: Author, affiliations: list[str]) -> tuple[list[str], list[str], bool]:
        if self.fellows is None:
            self.fellows = {}
            reply = self.scholarly.web.get(FELLOWS, "ACL 官方 Fellow 名录")
            if reply:
                self.fellows_source = {"source": reply.url, "snapshot": reply.file,
                                       "retrieved_at": self.scholarly.web.last_fetched_at}
                soup = BeautifulSoup(reply.data, "html.parser")
                for row in soup.select("main li, article li, .field-items li, table tr, .field-items p"):
                    text = " ".join(row.stripped_strings)
                    if 4 <= len(text) <= 800:
                        for person in row.find_all(["a", "strong", "b"]):
                            name = normalized(person.get_text(" ", strip=True))
                            if 2 <= len(name.split()) <= 5:
                                self.fellows.setdefault(name, []).append(text)
        candidates = self.fellows.get(normalized(author.name), [])
        if not candidates:
            return [], [], False
        if self.fellow_claim(author, affiliations):
            return ["ACL Fellow"], [FELLOWS], False
        return [], [FELLOWS], True

    def fellow_claim(self, author: Author, affiliations: list[str]) -> dict | None:
        for entry in (self.fellows or {}).get(normalized(author.name), []):
            if re.search(r"\bfellows?\b", entry, re.I) and any(
                len(normalized(aff).split()) >= 2 and f" {normalized(aff)} " in f" {normalized(entry)} "
                for aff in affiliations
            ):
                date = re.search(r"\b(?:19|20)\d{2}\b", entry)
                return {**self.fellows_source, "title": "ACL Fellow", "raw": entry,
                        "year": date[0] if date else "", "time_basis": "名录年份或采集时间"}
        return None

    def verify(self, evidence: Evidence) -> list[Identity]:
        self.load_graph_profiles(evidence)
        output = []
        for position, author in enumerate(evidence.citing.authors, 1):
            affiliations, roles, sources = [], [], []
            identifier = author.openalex_id.rsplit("/", 1)[-1]
            record = self.directory.get(identifier) or {}
            orcid = author.orcid or record.get("orcid") or ""
            if record and person_matches(record.get("display_name", ""), author.name):
                affiliations = institutions(record)
                sources.append(OA + "/authors/" + identifier)
            initial = bool(affiliations)
            if not initial or (author.affiliations and not overlapping(author.affiliations, affiliations)):
                affiliations, roles, extra, orcid = self.lookup(author, orcid, affiliations, evidence.evidence_id)
                sources.extend(extra)
            acl_roles, acl_sources, needs_role_review = (self.official_roles(author, author.affiliations + affiliations)
                                                         if affiliations else ([], [], False))
            roles.extend(acl_roles)
            sources.extend(acl_sources)
            if affiliations or roles:
                status = Status.NEEDS_REVIEW if needs_role_review and not roles else Status.VERIFIED
                reason = "按论文关联的标识符或姓名与署名机构交叉核验公开身份。"
                if needs_role_review and not roles:
                    reason += "ACL 名录有同名线索，缺少足够的任职交叉证据。"
                elif not roles:
                    reason += "暂无已核验的公开头衔。"
            else:
                status = Status.NEEDS_REVIEW
                reason = "只有论文署名，独立公开来源未提供足够的消歧或机构信息。"
            output.append(Identity(
                evidence_id=evidence.evidence_id, author=author.name, publication_affiliations=author.affiliations,
                independent_affiliations=affiliations, public_roles=list(dict.fromkeys(roles)),
                sources=list(dict.fromkeys(sources)), status=status, reason=reason,
                person_id=person_key(author), author_position=position,
                identifiers={key: getattr(author, key) for key in ("openalex_id", "orcid", "semantic_id") if getattr(author, key)},
            ))
        return output

    def lookup(self, author: Author, orcid: str, affiliations: list[str], evidence_id: str):
        if self.remaining <= 0:
            return affiliations, [], [], orcid
        self.remaining -= 1
        before = len(affiliations)
        used = []
        roles = []
        sources = []
        if not orcid and not author.openalex_id and author.affiliations:
            used.append("OpenAlex 同名作者搜索")
            matches = self.scholarly.oa("/authors", search=author.name, per_page=8)
            confirmed = [record for record in (matches or {}).get("results") or []
                         if person_matches(record.get("display_name", ""), author.name)
                         and overlapping(author.affiliations, institutions(record))]
            if len(confirmed) == 1:
                affiliations = institutions(confirmed[0])
                orcid = confirmed[0].get("orcid") or ""
                sources.append(confirmed[0]["id"])
        if orcid and re.fullmatch(r"(?:https://orcid\.org/)?\d{4}-\d{4}-\d{4}-[\dX]{4}", orcid):
            used.append("ORCID 公开任职")
            endpoint = "https://pub.orcid.org/v3.0/" + orcid.rsplit("/", 1)[-1] + "/employments"
            reply = self.scholarly.web.json(endpoint, "ORCID", headers={"Accept": "application/json"})
            for group in (reply or {}).get("affiliation-group") or []:
                for entry in group.get("summaries") or []:
                    entry = entry.get("employment-summary") or {}
                    institution = (entry.get("organization") or {}).get("name")
                    if institution:
                        affiliations = list(dict.fromkeys(affiliations + [institution]))
                        if entry.get("role-title") and not entry.get("end-date"):
                            roles.append(f"{entry['role-title']}（{institution}，ORCID 公开任职）")
                        sources.append(endpoint)
        elif author.semantic_id:
            used.append("Semantic Scholar 作者档案")
            reply = self.scholarly.s2(f"/author/{author.semantic_id}", fields="name,affiliations,url")
            if reply and person_matches(reply.get("name", ""), author.name) and reply.get("affiliations"):
                affiliations = list(dict.fromkeys(affiliations + reply["affiliations"]))
                sources.append(reply.get("url") or f"{S2}/author/{author.semantic_id}")
        if used:
            self.store.decision(Decision(
                trigger="author_identity_uncertain", observation=f"{author.name} 的发表机构与独立档案存在缺口。",
                action="按标识符查询档案，或以发表机构交叉过滤同名作者", tool="、".join(used),
                result=f"公开机构条目 {before} → {len(affiliations)}，公开任职 {len(roles)} 条。",
                decision="记录独立身份依据。" if sources else "保留人工身份复核。",
                evidence_ids=[evidence_id],
            ))
        else:
            self.remaining += 1
        return affiliations, roles, sources, orcid
