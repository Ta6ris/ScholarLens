from __future__ import annotations

import hashlib
import json
import re
from collections import Counter

from bs4 import BeautifulSoup

from .fulltext import matches_version, pdf_blocks
from .models import Citation, Decision, Status, normalized
from .store import timestamp


def person_key(author) -> str:
    identifier = author.orcid or author.openalex_id or author.semantic_id
    seed = identifier or f"{normalized(author.name)}:{','.join(sorted(author.affiliations))}"
    return "P-" + hashlib.sha256(seed.encode()).hexdigest()[:12]


def text_with(soup: BeautifulSoup, token: str) -> str:
    token = normalized(token)
    chunks = [
        str(part).strip()
        for part in soup.find_all(string=True)
        if part.parent.name not in {"script", "style", "noscript"} and str(part).strip()
    ]
    for index, chunk in enumerate(chunks):
        if token in normalized(chunk) and len(chunk) < 1400:
            excerpt = " ".join(chunks[max(0, index - 1) : index + 3])
            match = re.search(re.escape(chunk), excerpt)
            return excerpt[max(0, match.start() - 120) : match.end() + 220][:900]
    text = " ".join(chunks)
    phrase = re.search(r"\b" + r"\W+".join(map(re.escape, token.split())) + r"\b", text, re.I)
    if phrase:
        return text[max(0, phrase.start() - 120) : phrase.end() + 220]
    return ""


class ResearchProfiles:
    def __init__(self, scholarly, source=None):
        self.web = scholarly.web
        self.store = self.web.store
        self.source = source

    def fetch(self, url: str):
        if not url.startswith("https://"):
            return None
        return self.web.get(url, "公开学术身份")

    def scan(self, edges: list[Citation], identity, hints: dict, model=None) -> dict:
        from .identity import institutions, overlapping

        saved = self.store.get("research_profiles")
        managed = bool(model)
        if saved is not None and (
            not managed or set(saved["priorities"]) == {edge.evidence_id for edge in edges}
        ):
            return saved
        people, teams, priorities = [], [], {}
        if not self.source:
            identity.load_authors([author for edge in edges for author in edge.paper.authors])
        for hint in hints.get("people", []):
            urls = hint.get("sources") or []
            matching = [
                (edge, position, author)
                for edge in edges
                for position, author in enumerate(edge.paper.authors, 1)
                if normalized(author.name) in {normalized(name) for name in hint["names"]}
            ]
            if not matching:
                continue
            claims = []
            for url in urls:
                reply = self.fetch(url)
                if not reply:
                    continue
                soup = BeautifulSoup(reply.data, "html.parser")
                if not any(text_with(soup, name) for name in hint["names"]):
                    continue
                content = soup.select_one("main, [role=main], article") or soup
                for title in hint["distinctions"]:
                    quote = text_with(content, title)
                    if not quote and title == "MacArthur Fellows" and "/fellows/class-of-" in reply.url:
                        quote = text_with(content, hint["names"][-1])
                    if quote:
                        year = re.search(
                            r"\b(?:19|20)\d{2}\b", reply.url if title == "MacArthur Fellows" else quote
                        )
                        claims.append(
                            {
                                "title": title,
                                "source": reply.url,
                                "raw": quote,
                                "year": year.group() if year else "",
                                "retrieved_at": self.web.last_fetched_at or timestamp(),
                                "snapshot": reply.file,
                                "time_basis": "网页分类年份"
                                if title == "MacArthur Fellows"
                                else "来源文字中的年份或来源未明示",
                            }
                        )
            for edge, position, author in matching:
                graph = identity.directory.get(author.openalex_id.rsplit("/", 1)[-1], {})
                if not graph and self.source and author.openalex_id:
                    graph = self.source.get(f"identity_graph:{author.openalex_id.rsplit('/', 1)[-1]}") or {}
                from .scholarly import person_matches

                if graph and not person_matches(graph.get("display_name", ""), author.name):
                    graph = {}
                affiliations = list(dict.fromkeys(author.affiliations + institutions(graph)))
                affiliation_match = overlapping(affiliations, hint.get("affiliations", []))
                status = (
                    Status.VERIFIED
                    if affiliation_match
                    and claims
                    and (author.openalex_id or author.orcid or author.semantic_id)
                    else Status.NEEDS_REVIEW
                )
                # A second same-name index identity needs independent corroboration.
                competing = {row.openalex_id for _, _, row in matching if row.openalex_id}
                expected = hint.get("openalex_id")
                conflict = (
                    author.orcid
                    and graph.get("orcid")
                    and author.orcid.rstrip("/").split("/")[-1] != graph["orcid"].rstrip("/").split("/")[-1]
                )
                if (
                    conflict
                    or (expected and author.openalex_id != expected)
                    or (not expected and len(competing) > 1)
                ):
                    status = Status.NEEDS_REVIEW
                entry = {
                    "person_id": person_key(author),
                    "name": author.name,
                    "identifiers": {
                        key: getattr(author, key)
                        for key in ("orcid", "openalex_id", "semantic_id")
                        if getattr(author, key)
                    },
                    "affiliations": affiliations,
                    "distinctions": claims,
                    "status": status,
                    "evidence_id": edge.evidence_id,
                    "citing_paper": edge.paper.title,
                    "author_position": position,
                    "attempted_sources": urls,
                }
                people.append(entry)
                self.store.decision(
                    Decision(
                        trigger="distinction_candidate",
                        observation=f"候选论文署名出现 {author.name}。",
                        action="读取公开身份来源并核对署名标识和机构",
                        tool="机构或奖项官方网站、学术索引",
                        result=f"找到 {len(claims)} 条来源片段，机构匹配为 {affiliation_match}，同名索引标识数 {len(competing)}。",
                        decision="提高候选优先级" if status == Status.VERIFIED else "保留未核验线索",
                        evidence_ids=[edge.evidence_id],
                    )
                )
        for hint in hints.get("teams", []):
            matching = [edge for edge in edges if edge.paper.arxiv_id in hint.get("arxiv_ids", [])]
            if not matching:
                continue
            response = self.fetch(hint["url"])
            if not response:
                continue
            soup = BeautifulSoup(response.data, "html.parser")
            text = " ".join(soup.stripped_strings)
            for edge in matching:
                paper_id = edge.paper.arxiv_id
                embedded = soup.find("a", href=re.compile(re.escape(paper_id)))
                quote = text_with(soup, hint["project"])
                if not quote:
                    continue
                publication_snapshot = ""
                basis = "官方团队项目页明确链接对应论文标识"
                if not embedded and paper_id not in text:
                    filename = hint.get("official_pdf", "").rsplit("/", 1)[-1]
                    linked = filename and soup.find("a", href=re.compile(r"/" + re.escape(filename) + r"$"))
                    if not linked:
                        continue
                    report = self.web.get(hint["official_pdf"], "团队官方技术报告", pdf=True)
                    if not report:
                        continue
                    try:
                        blocks, _ = pdf_blocks(report.data)
                    except (RuntimeError, ValueError):
                        continue
                    if not matches_version(blocks, edge.paper):
                        continue
                    publication_snapshot = report.file
                    basis = "官方团队项目页发布的技术报告与引用论文题名或标识匹配"
                teams.append(
                    {
                        "team_id": hint["key"],
                        "name": hint["name"],
                        "institution": hint["institution"],
                        "research": hint["research"],
                        "outputs": [edge.paper.title],
                        "identifiers": {"arxiv_id": paper_id},
                        "publication_year": edge.paper.year,
                        "time_basis": "对应论文发表年份及项目页采集时间",
                        "source": response.url,
                        "raw": quote,
                        "snapshot": response.file,
                        "publication_snapshot": publication_snapshot,
                        "retrieved_at": self.web.last_fetched_at or timestamp(),
                        "status": Status.VERIFIED,
                        "evidence_id": edge.evidence_id,
                        "citing_paper": edge.paper.title,
                        "basis": basis,
                    }
                )
                self.store.decision(
                    Decision(
                        trigger="team_publication_match",
                        observation=basis + "。",
                        action="保存组织、研究方向和成果链接",
                        tool="团队官方项目页",
                        result=hint["name"],
                        decision="将团队关联纳入候选优先级",
                        evidence_ids=[edge.evidence_id],
                    )
                )
        # Discover supported public affiliations beyond curated hint matches.
        # OpenAlex records only establish identity and affiliations here; they
        # never infer an honor or a formal team membership.
        authors = {}
        for edge in edges:
            for position, author in enumerate(edge.paper.authors, 1):
                key = person_key(author)
                record = authors.setdefault(
                    key,
                    {
                        "person_id": key,
                        "name": author.name,
                        "identifiers": {
                            name: getattr(author, name)
                            for name in ("openalex_id", "orcid", "semantic_id")
                            if getattr(author, name)
                        },
                        "affiliations": [],
                        "public_profiles": [],
                        "papers": [],
                    },
                )
                identifier = author.openalex_id.rsplit("/", 1)[-1]
                graph = (
                    identity.directory.get(identifier)
                    or (self.source.get(f"identity_graph:{identifier}") if self.source and identifier else {})
                    or {}
                )
                record["affiliations"] = list(
                    dict.fromkeys(record["affiliations"] + author.affiliations + institutions(graph))
                )
                record["papers"].append(
                    {"evidence_id": edge.evidence_id, "author_position": position, "title": edge.paper.title}
                )
                for url in (
                    author.openalex_id,
                    author.orcid,
                    f"https://www.semanticscholar.org/author/{author.semantic_id}"
                    if author.semantic_id
                    else "",
                ):
                    if url and url not in record["public_profiles"]:
                        record["public_profiles"].append(url)
        from .inquiry import enabled, people_leads

        leads = {}
        if enabled(model) and (not managed or identity.remaining > 0):
            for record in authors.values():
                graph = (
                    identity.directory.get(record["identifiers"].get("openalex_id", "").rsplit("/", 1)[-1])
                    or {}
                )
                from .scholarly import person_matches

                if graph.get("orcid") and person_matches(graph.get("display_name", ""), record["name"]):
                    record["identifiers"].setdefault("orcid", graph["orcid"])
            leads = people_leads(model, authors, identity.remaining)
            self.store.put("author_inquiries", leads)
        by_name = {}
        for record in authors.values():
            if record["identifiers"]:
                by_name.setdefault(normalized(record["name"]), set()).add(record["person_id"])
        existing = {(row["person_id"], row["evidence_id"]) for row in people}
        for edge in edges:
            for position, author in enumerate(edge.paper.authors, 1):
                key = person_key(author)
                record = authors[key]
                if not record["identifiers"] or (key, edge.evidence_id) in existing:
                    continue
                if key in leads:
                    self.store.event(
                        "identity_inquiry",
                        dict(
                            person_id=key,
                            evidence_id=edge.evidence_id,
                            question=str(leads[key].get("question", ""))[:300],
                            tool=leads[key]["tool"],
                        ),
                    )
                _, sources, needs_review = identity.official_roles(author, record["affiliations"])
                if not sources:
                    continue
                claim = identity.fellow_claim(author, record["affiliations"])
                verified = bool(claim and not needs_review and len(by_name[normalized(author.name)]) == 1)
                people.append(
                    {
                        **record,
                        "distinctions": [claim] if claim else [],
                        "status": Status.VERIFIED if verified else Status.NEEDS_REVIEW,
                        "evidence_id": edge.evidence_id,
                        "citing_paper": edge.paper.title,
                        "author_position": position,
                        "attempted_sources": sources,
                    }
                )
                self.store.decision(
                    Decision(
                        trigger="official_roster_candidate",
                        observation=f"署名 {author.name} 命中 ACL Fellow 名录。",
                        action="核对稳定标识、同名索引候选和机构",
                        tool="ACL 官方名录与 OpenAlex",
                        result="公开机构、署名和名录匹配。" if verified else "仍需独立消歧。",
                        decision="提高候选优先级" if verified else "排入身份复核",
                        evidence_ids=[edge.evidence_id],
                    )
                )
        named = {row["person_id"] for row in people}
        occurrences = Counter(row["person_id"] for row in authors.values() for _ in row["papers"])
        candidates = sorted(
            (
                row
                for row in authors.values()
                if row["person_id"] not in named
                and occurrences[row["person_id"]] >= 2
                and row["identifiers"].get("orcid")
            ),
            key=lambda row: (-occurrences[row["person_id"]], row["person_id"]),
        )
        if leads:
            proposed = [
                authors[k]
                for k, request in leads.items()
                if request["tool"] == "orcid" and authors[k]["identifiers"].get("orcid") and k not in named
            ]
            candidates = proposed + [r for r in candidates if r not in proposed][:3]
        for record in candidates[: min(len(leads) + 3, identity.remaining)]:
            identifier = record["identifiers"]["orcid"].rsplit("/", 1)[-1]
            if not re.fullmatch(r"\d{4}-\d{4}-\d{4}-[\dX]{4}", identifier):
                continue
            identity.remaining -= 1
            url = f"https://pub.orcid.org/v3.0/{identifier}/distinctions"
            response = self.web.get(url, "ORCID 荣誉线索", headers={"Accept": "application/json"})
            evidence_ids = [paper["evidence_id"] for paper in record["papers"]]
            claims = []
            if response:
                try:
                    raw = json.loads(response.data)
                except ValueError:
                    raw = {}
                for group in raw.get("affiliation-group", []):
                    for summary in group.get("summaries", []):
                        entry = summary.get("distinction-summary") or {}
                        title = entry.get("role-title") or ""
                        if re.search(r"fellow|acad[eé]m|award|prize|院士", title, re.I):
                            claims.append(
                                {
                                    "title": title,
                                    "source": url,
                                    "raw": title,
                                    "year": ((entry.get("start-date") or {}).get("year") or {}).get(
                                        "value", ""
                                    ),
                                    "retrieved_at": self.web.last_fetched_at or timestamp(),
                                    "snapshot": response.file,
                                }
                            )
            if claims:
                for paper in record["papers"]:
                    people.append(
                        {
                            **record,
                            "distinctions": claims,
                            "status": Status.NEEDS_REVIEW,
                            "evidence_id": paper["evidence_id"],
                            "citing_paper": paper["title"],
                            "author_position": paper["author_position"],
                            "attempted_sources": [url],
                        }
                    )
            self.store.decision(
                Decision(
                    trigger="recurring_author_profile",
                    observation=f"{record['name']} 在候选中重复署名并具有 ORCID。",
                    action="查找公开荣誉项目",
                    tool="ORCID",
                    result=f"得到 {len(claims)} 条自报荣誉线索。",
                    decision="保留第三方核验任务" if claims else "保留原候选优先级",
                    evidence_ids=evidence_ids,
                )
            )
        if model and model.settings.mechanism("people"):
            from .person_research import investigate

            people.extend(investigate(identity.scholarly, model, authors, leads, by_name, identity.remaining))
        for edge in edges:
            persons = sorted(
                {
                    row["person_id"]
                    for row in people
                    if row["evidence_id"] == edge.evidence_id and row["status"] == Status.VERIFIED
                }
            )
            groups = sorted({row["team_id"] for row in teams if row["evidence_id"] == edge.evidence_id})
            priorities[edge.evidence_id] = {"verified_people": persons, "verified_teams": groups}
        for team in teams:
            related_ids = {row["evidence_id"] for row in teams if row["team_id"] == team["team_id"]}
            team["recurring_coauthors"] = [
                {"person_id": key, "name": row["name"]}
                for key, row in authors.items()
                if row["identifiers"]
                and len({paper["evidence_id"] for paper in row["papers"]} & related_ids) >= 2
            ]
        result = {
            "people": people,
            "teams": teams,
            "priorities": priorities,
            "authors": list(authors.values()),
            "scope": {
                "relations": len(edges),
                "curated_public_sources": sum(len(x["sources"]) for x in hints.get("people", [])),
                "team_sources": len(hints.get("teams", [])),
            },
        }
        if not managed or not model.blocked:
            self.store.put("research_profiles", result)
        return result
