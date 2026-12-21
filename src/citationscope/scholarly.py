from __future__ import annotations

import re
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from .http import Download, Web
from .models import (
    Author,
    Paper,
    PDFLink,
    Scope,
    Settings,
    canonical_doi,
    merge_papers,
    normalized,
    same_paper,
)

OA = "https://api.openalex.org"
S2 = "https://api.semanticscholar.org/graph/v1"
CR = "https://api.crossref.org/works"
OC = "https://api.opencitations.net/index/v2/citations"
S2_FIELDS = (
    "title,year,publicationDate,externalIds,authors,authors.affiliations,"
    "openAccessPdf,citationCount,url,venue"
)
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
ARXIV = re.compile(r"arxiv\.org/(?:abs|pdf)/([^?#]+)", re.I)


def arxiv_id(url: str) -> str:
    match = ARXIV.search(url)
    return re.sub(r"(?:v\d+)?(?:\.pdf)?$", "", match[1]) if match else ""


def first_public_year(paper: Paper) -> int:
    dates = [paper.year] if paper.year else []
    match = re.search(r"(?:^|/)(\d{2})(?:0[1-9]|1[0-2])(?:\.|(?=\d{3}$))", paper.arxiv_id)
    if match:
        year = int(match[1])
        dates.append((1900 if year >= 91 else 2000) + year)
    return min(dates, default=0)


def open_alex_paper(item: dict) -> Paper:
    index = item.get("abstract_inverted_index") or {}
    abstract = " ".join(
        word
        for _, word in sorted((position, word) for word, positions in index.items() for position in positions)
    )
    locations = [location for location in item.get("locations") or [] if location]
    authors = []
    for entry in item.get("authorships") or []:
        author = entry.get("author") or {}
        if not author.get("display_name"):
            continue
        authors.append(
            Author(
                name=author["display_name"],
                openalex_id=author.get("id") or "",
                orcid=author.get("orcid") or "",
                affiliations=[
                    institution["display_name"]
                    for institution in entry.get("institutions", [])
                    if institution.get("display_name")
                ],
            )
        )
    primary = (item.get("primary_location") or {}).get("source") or {}
    landing = [loc["landing_page_url"] for loc in locations if loc.get("landing_page_url")]
    return Paper(
        title=item.get("display_name") or item.get("title") or "",
        year=item.get("publication_year"),
        published=item.get("publication_date") or "",
        doi=canonical_doi(item.get("doi")),
        openalex_id=item.get("id") or "",
        authors=authors,
        arxiv_id=next((found for url in landing if (found := arxiv_id(url))), ""),
        cited_by_count=item.get("cited_by_count"),
        count_source="OpenAlex",
        venue=primary.get("display_name") or "",
        citation_history={
            row["year"]: row["cited_by_count"]
            for row in item.get("counts_by_year") or []
            if isinstance(row.get("year"), int) and isinstance(row.get("cited_by_count"), int)
        },
        citation_percentile=(item.get("citation_normalized_percentile") or {}).get("value"),
        fwci=item.get("fwci"),
        work_type=item.get("type") or "",
        abstract=abstract,
        topic=(item.get("primary_topic") or {}).get("display_name") or "",
        landing=landing[:12],
        sources=[item["id"]] if item.get("id") else [],
        pdf_links=[
            PDFLink(url=loc["pdf_url"], source="OpenAlex OA")
            for loc in locations
            if loc.get("is_oa") and loc.get("pdf_url")
        ],
    )


def semantic_paper(item: dict) -> Paper:
    external = item.get("externalIds") or {}
    pdf = item.get("openAccessPdf") or {}
    authors = [
        Author(name=a["name"], semantic_id=a.get("authorId") or "", affiliations=a.get("affiliations") or [])
        for a in item.get("authors") or []
        if a.get("name")
    ]
    url = item.get("url") or ""
    return Paper(
        title=item.get("title") or "",
        year=item.get("year"),
        published=item.get("publicationDate") or "",
        doi=canonical_doi(external.get("DOI")),
        arxiv_id=external.get("ArXiv") or "",
        semantic_id=item.get("paperId") or "",
        cited_by_count=item.get("citationCount"),
        count_source="Semantic Scholar",
        authors=authors,
        venue=item.get("venue") or "",
        landing=[url] if url else [],
        sources=[url] if url else [],
        pdf_links=[PDFLink(url=pdf["url"], source="Semantic Scholar OA")]
        if pdf.get("url") and pdf.get("status") != "CLOSED"
        else [],
    )


def crossref_paper(item: dict) -> Paper:
    parts = ((item.get("published") or item.get("issued") or {}).get("date-parts") or [[]])[0]
    author_rows = (
        (a, " ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name"))
        for a in item.get("author") or []
    )
    authors = [
        Author(
            name=name,
            orcid=a.get("ORCID") or "",
            affiliations=[aff["name"] for aff in a.get("affiliation") or [] if aff.get("name")],
        )
        for a, name in author_rows
        if name
    ]
    doi = canonical_doi(item.get("DOI"))
    url = item.get("URL") or ""
    return Paper(
        title=(item.get("title") or [""])[0],
        year=parts[0] if parts else None,
        published=f"{parts[0]:04}-{parts[1]:02}-{parts[2]:02}" if len(parts) == 3 else "",
        doi=doi,
        arxiv_id=doi.removeprefix("10.48550/arxiv.") if doi.startswith("10.48550/arxiv.") else "",
        cited_by_count=item.get("is-referenced-by-count"),
        count_source="Crossref",
        authors=authors,
        venue=(item.get("container-title") or [""])[0],
        landing=[url] if url else [],
        sources=[f"{CR}/{doi}"] if doi else [],
    )


def parse_homepage(data: bytes, url: str) -> tuple[dict, list[Paper]]:
    soup = BeautifulSoup(data, "html.parser")
    profile = {"url": url, "heading": "", "biography": "", "research_interests": [], "links": {}}
    heading = soup.find("h1")
    if heading:
        profile["heading"] = heading.get_text(" ", strip=True)
        bio = heading.find_parent(["td", "header", "section"])
        if bio:
            profile["biography"] = bio.get_text(" ", strip=True)[:2200]
    papers = []
    in_publications = False
    topic = ""
    for node in soup.find_all(["h2", "h3", "h4", "li"]):
        value = node.get_text(" ", strip=True)
        if node.name in {"h2", "h3"}:
            in_publications = bool(re.search(r"publications|论文", value, re.I))
            if in_publications:
                profile["links"].update(
                    {
                        link.get_text(" ", strip=True): urljoin(url, link["href"])
                        for link in node.find_all("a", href=True)
                        if link.get_text(strip=True)
                    }
                )
        elif node.name == "h4":
            topic = value
        elif re.search(r"research interests|研究方向", topic, re.I):
            profile["research_interests"].append(value)
        elif in_publications:
            title = node.find(["b", "strong"])
            if not title or len(title.get_text(strip=True).split()) < 3:
                continue
            title_text = title.get_text(" ", strip=True)
            years = YEAR.findall(value.replace(title_text, "", 1))
            links = [urljoin(url, a["href"]) for a in node.find_all("a", href=True)]
            doi = next((canonical_doi(link) for link in links if "doi.org/" in link), "")
            preprint = next((found for link in links if (found := arxiv_id(link))), "")
            names = []
            for br in node.find_all("br")[:2]:
                if br is node.find("br"):
                    continue
                author_text = []
                for sibling in br.previous_siblings:
                    if getattr(sibling, "name", None) == "br":
                        break
                    author_text.append(
                        sibling.get_text(" ", strip=True) if getattr(sibling, "name", None) else str(sibling)
                    )
                names = [
                    part.strip()
                    for part in re.split(r",|\band\b", " ".join(reversed(author_text)))
                    if len(part.split()) in {2, 3, 4}
                ]
            papers.append(
                Paper(
                    title=title_text,
                    year=int(years[-1]) if years else None,
                    doi=doi,
                    arxiv_id=preprint,
                    authors=[Author(name=name) for name in names],
                    landing=links,
                    topic=topic,
                    sources=[url],
                    pdf_links=[
                        PDFLink(url=link, source="学者主页公开版本")
                        for link in links
                        if link.lower().endswith(".pdf")
                    ],
                )
            )
    return profile, papers


def person_matches(name: str, query: str) -> bool:
    parts, expected = normalized(name).split(), normalized(query).split()
    return bool(expected and (parts == expected or parts == expected[::-1]))


def affiliations_match(left: str, right: str) -> bool:
    first, second = normalized(left), normalized(right)
    return bool(first and second and (first in second or second in first))


class Scholarly:
    def __init__(self, web: Web, settings: Settings) -> None:
        self.web, self.settings = web, settings

    def oa(self, path: str, **params):
        key = self.settings.openalex_api_key
        if key and key.get_secret_value():
            params["api_key"] = key.get_secret_value()
        return self.web.json(OA + path, "OpenAlex", params=params)

    def s2(self, path: str, **params):
        key = self.settings.semantic_scholar_api_key
        headers = {"x-api-key": key.get_secret_value()} if key and key.get_secret_value() else {}
        return self.web.json(S2 + path, "Semantic Scholar", params=params, headers=headers)

    def cr(self, doi: str = "", **params):
        if self.settings.scholarly_email:
            params["mailto"] = self.settings.scholarly_email
        reply = self.web.json(CR + ("/" + quote(doi, safe="/") if doi else ""), "Crossref", params=params)
        return (reply or {}).get("message") or {}

    def homepage(self, scope: Scope) -> tuple[dict, list[Paper]]:
        primary = str(scope.homepage) if scope.homepage else ""
        if not primary:
            return {"url": "", "homepage_available": False, "research_interests": []}, []
        urls = [primary]
        for url in urls:
            response = self.web.get(url, "学者主页")
            if response:
                profile, papers = parse_homepage(response.data, response.url)
                profile["snapshot"] = response.file
                profile["homepage_available"] = True
                return profile, papers
        return {"url": primary, "homepage_available": False, "research_interests": []}, []

    def resolve_scholar(self, scope: Scope, home_papers: list[Paper]) -> tuple[str, list[dict]]:
        result = self.oa("/authors", search=scope.scholar, per_page=25)
        matches = []
        for record in (result or {}).get("results") or []:
            if not any(
                person_matches(name, scope.scholar)
                for name in [
                    record.get("display_name") or "",
                    *(record.get("display_name_alternatives") or []),
                ]
            ):
                continue
            institutions = [row.get("institution", {}) for row in record.get("affiliations") or []]
            institutions += record.get("last_known_institutions") or []
            affiliation = any(
                affiliations_match(i.get("display_name", ""), scope.institution) for i in institutions
            )
            orcid = bool(scope.orcid and (record.get("orcid") or "").endswith(scope.orcid.rsplit("/", 1)[-1]))
            if not (affiliation or orcid) or not record.get("id"):
                continue
            sample = self.oa(
                "/works",
                filter=f"author.id:{record['id'].rsplit('/', 1)[-1]}",
                sort="cited_by_count:desc",
                per_page=40,
            )
            anchored = [
                home.title
                for home in home_papers
                if any(same_paper(home, open_alex_paper(work)) for work in (sample or {}).get("results", []))
            ]
            # Recent homepage selections may not be among most cited works.
            if not anchored and home_papers and not orcid:
                sample = self.oa(
                    "/works",
                    filter=f"author.id:{record['id'].rsplit('/', 1)[-1]}",
                    sort="publication_date:desc",
                    per_page=50,
                )
                anchored = [
                    home.title
                    for home in home_papers
                    if any(
                        same_paper(home, open_alex_paper(work)) for work in (sample or {}).get("results", [])
                    )
                ]
            matches.append(
                {
                    "id": record["id"],
                    "name": record.get("display_name"),
                    "orcid_match": orcid,
                    "institution_match": affiliation,
                    "homepage_title_matches": anchored,
                }
            )
        matches.sort(
            key=lambda match: (match["orcid_match"], len(match["homepage_title_matches"])), reverse=True
        )
        confirmed = [match for match in matches if match["orcid_match"] or match["homepage_title_matches"]]
        if len(confirmed) > 1 and not confirmed[0]["orcid_match"]:
            if len(confirmed[0]["homepage_title_matches"]) <= len(confirmed[1]["homepage_title_matches"]):
                return "", matches
        return (confirmed[0]["id"] if confirmed else ""), matches

    def oa_pages(self, filter_value: str, *, maximum: int, sort: str) -> list[Paper]:
        collection, page = [], 1
        while len(collection) < maximum:
            pagination = {"page": page} if maximum > 50 else {"cursor": "*"}
            result = self.oa(
                "/works", filter=filter_value, sort=sort, **pagination, per_page=min(maximum, 50)
            )
            if not result or not result.get("results"):
                break
            collection.extend(
                open_alex_paper(work).model_copy(update={"metrics_retrieved_at": self.web.last_fetched_at})
                for work in result["results"]
            )
            if len(result["results"]) < min(maximum, 50):
                break
            page += 1
        return [paper for paper in collection[:maximum] if paper.title]

    def target_works(
        self, scope: Scope, home_papers: list[Paper], identifier: str
    ) -> list[tuple[Paper, str]]:
        results: list[tuple[Paper, str]] = []
        if identifier:
            filter_value = (
                f"author.id:{identifier.rsplit('/', 1)[-1]},"
                f"from_publication_date:{scope.from_year}-01-01,to_publication_date:{scope.to_year}-12-31"
            )
            for paper in self.oa_pages(filter_value, maximum=scope.metadata_pool, sort="cited_by_count:desc"):
                if any(
                    author.openalex_id == identifier and person_matches(author.name, scope.scholar)
                    for author in paper.authors
                ):
                    results.append(
                        (paper, f"OpenAlex 作者 ID {identifier} 已与机构及主页论文或用户 ORCID 交叉核验。")
                    )
        # Preserve manually curated homepage works even if the author graph is unavailable.
        for paper in home_papers[: scope.metadata_pool]:
            already = next((entry for entry, _ in results if same_paper(entry, paper)), None)
            if already:
                idx = next(index for index, (entry, _) in enumerate(results) if entry is already)
                results[idx] = (merge_papers(paper, already), results[idx][1] + " 同时收录于学者主页。")
                continue
            if not paper.doi:
                records = self.cr(**{"query.title": paper.title, "rows": 4})
                candidates = [crossref_paper(item) for item in records.get("items") or []]
            else:
                record = self.cr(paper.doi)
                candidates = [crossref_paper(record)] if record else []
            match = next(
                (
                    item
                    for item in candidates
                    if same_paper(item, paper)
                    and any(person_matches(author.name, scope.scholar) for author in item.authors)
                ),
                None,
            )
            if match:
                match.metrics_retrieved_at = self.web.last_fetched_at
                results.append(
                    (merge_papers(match, paper), "主页列出该作，Crossref 的标题、年份及作者名单交叉确认。")
                )
            elif any(person_matches(author.name, scope.scholar) for author in paper.authors):
                results.append((paper, "学者主页条目列出目标学者，外部 DOI 元数据未匹配。"))
        return [
            (paper, reason)
            for paper, reason in results
            if paper.year and scope.from_year <= paper.year <= scope.to_year
        ]

    def eligible_citing(self, paper: Paper, target: Paper, scope: Scope) -> bool:
        if not paper.title or not paper.year or self.matches_work(paper, target):
            return False
        # A verified preprint can precede its formal publication by a year.
        if not max(scope.from_year, first_public_year(target)) <= paper.year <= scope.to_year:
            return False
        return not (
            paper.published
            and target.published
            and paper.published < target.published
            and not paper.arxiv_id
            and not target.arxiv_id
        )

    def citations(self, target: Paper, scope: Scope) -> tuple[list[tuple[Paper, list[str]]], dict]:
        cap = scope.candidates_per_work
        found: list[tuple[Paper, list[str]]] = []
        source_counts: dict[str, int] = {}

        def append(paper: Paper, link: str) -> None:
            if not self.eligible_citing(paper, target, scope):
                return
            if self.settings.mechanism("entities"):
                from .entities import identify_record

                paper = identify_record(paper)
            for index, (seen, relations) in enumerate(found):
                if self.matches_work(seen, paper):
                    found[index] = (merge_papers(seen, paper), list(dict.fromkeys(relations + [link])))
                    return
            found.append((paper, [link]))

        wide = True
        depth = self.settings.citation_graph_limit if wide else cap + 4
        identifier = target.openalex_id
        self.citation_gap = ""
        if not identifier and target.doi:
            item = self.oa(f"/works/https://doi.org/{quote(target.doi, safe='/')}")
            self.citation_gap = self.web.last_error
            if item and same_paper(open_alex_paper(item), target):
                identifier = item.get("id") or ""
        if identifier:
            work_id = identifier.rsplit("/", 1)[-1]
            rows = self.oa_pages(
                f"cites:{work_id},from_publication_date:{max(scope.from_year, first_public_year(target))}-01-01,"
                f"to_publication_date:{scope.to_year}-12-31",
                maximum=depth,
                sort="cited_by_count:desc",
            )
            self.citation_gap = self.web.last_error
            source_counts["OpenAlex"] = len(rows)
            for paper in rows:
                if paper.openalex_id:
                    append(paper, f"{OA}/works?filter=cites:{work_id} · {paper.openalex_id}")
            if self.settings.mechanism("retrieval") and len(found) < cap:
                before = len(found)
                for paper, source in self.cached_citation_pages(work_id):
                    append(paper, source)
                    if len(found) >= cap + 4:
                        break
                if len(found) > before:
                    source_counts["OpenAlex cached metadata supplement"] = len(found) - before
        if wide:
            from .paper_versions import versions

            for alt in versions(self, target, self.web.store):
                if not alt.openalex_id or alt.openalex_id == identifier:
                    continue
                wid = alt.openalex_id.rsplit("/", 1)[-1]
                rows = self.oa_pages(
                    f"cites:{wid},from_publication_date:{first_public_year(alt)}-01-01,"
                    f"to_publication_date:{scope.to_year}-12-31",
                    maximum=depth,
                    sort="cited_by_count:desc",
                )
                source_counts["OpenAlex preprint"] = len(rows)
                for p in rows:
                    append(p, f"{OA}/works?filter=cites:{wid} · {p.openalex_id}")
        s2_id = target.semantic_id or (
            f"DOI:{target.doi}" if target.doi else f"ARXIV:{target.arxiv_id}" if target.arxiv_id else ""
        )
        if s2_id:
            path = f"/paper/{quote(s2_id, safe=':')}/citations"
            offset = 0
            imported = 0
            while offset < cap + 4:
                rows = self.s2(path, fields=S2_FIELDS, limit=min(cap + 4 - offset, 12), offset=offset)
                if not rows or not rows.get("data"):
                    break
                for item in rows["data"]:
                    if item.get("citingPaper"):
                        paper = semantic_paper(item["citingPaper"])
                        append(paper, f"{S2}{path} · {paper.semantic_id}")
                        imported += 1
                next_offset = rows.get("next")
                if not isinstance(next_offset, int) or next_offset <= offset:
                    break
                offset = next_offset
            source_counts["Semantic Scholar"] = imported
        if target.doi and len(found) < cap:
            oc_url = f"{OC}/doi:{quote(target.doi, safe='/')}"
            rows = self.web.json(oc_url, "OpenCitations")
            source_counts["OpenCitations"] = len(rows) if isinstance(rows, list) else 0
            if isinstance(rows, list):
                doi_from_edge = re.compile(r"\bdoi:(10\.\S+)", re.I)
                seen_dois = {paper.doi for paper, _ in found}
                # Archive the complete edge response. Only resolve a bounded subset of citing DOIs.
                ranked = sorted(
                    rows,
                    key=lambda row: (
                        row.get("journal_sc") == "yes",
                        row.get("author_sc") == "yes",
                        not bool(re.search(r"doi:10\.(?:18653|48550|21437)", row.get("citing") or "", re.I)),
                        row.get("creation") or "",
                        row.get("oci") or "",
                    ),
                )
                attempts = 0
                for row in ranked:
                    match = doi_from_edge.search(row.get("citing") or "")
                    if not match:
                        continue
                    doi = canonical_doi(match[1])
                    if doi in seen_dois:
                        continue
                    seen_dois.add(doi)
                    paper = self.lookup_doi(doi)
                    attempts += 1
                    if paper:
                        append(paper, f"{oc_url} · OCI {row.get('oci', '')}")
                    if len(found) >= cap + 3 or attempts >= cap + 8:
                        break
        if wide and len(found) > depth:
            from .paper_versions import shortlist

            chosen = {p.key for p in shortlist([p for p, _ in found], target, depth)}
            found = [(p, links) for p, links in found if p.key in chosen][:depth]
        return found, source_counts

    def cached_citation_pages(self, work_id, *, with_metadata=False):
        """Reuse original cite-filter responses whose query parameters differ from this run."""
        import hashlib
        import json
        from urllib.parse import parse_qs, urlsplit

        if not re.fullmatch(r"W\d+", work_id):
            return
        store = self.web.store
        prefix = f"{OA}/works?filter=cites"
        cached = list(
            store.db.execute(
                """SELECT final_url, body, fetched_at FROM cache
            WHERE final_url LIKE ? OR final_url LIKE ? ORDER BY fetched_at DESC""",
                (f"{prefix}%3A{work_id}%2C%", f"{prefix}:{work_id},%"),
            )
        )
        for url, body, fetched in cached:
            value = parse_qs(urlsplit(url).query).get("filter", [""])[0]
            if value.split(",")[0] != f"cites:{work_id}":
                continue
            path = (store.directory / body).resolve()
            if not path.is_relative_to(store.directory.resolve()) or not path.is_file():
                continue
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != path.name:
                continue
            try:
                payload = json.loads(content)
            except ValueError:
                continue
            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                continue
            store.event(
                "citation_graph_snapshot",
                {"work_id": work_id, "url": url, "sha256": path.name, "file": body, "fetched_at": fetched},
            )
            for raw in payload["results"]:
                if not isinstance(raw, dict) or not raw.get("id"):
                    continue
                paper = open_alex_paper(raw).model_copy(update={"metrics_retrieved_at": fetched})
                relation = f"{url} · {paper.openalex_id}"
                if with_metadata:
                    yield paper, relation, raw, (Download(content, url, body, path.name), fetched)
                else:
                    yield paper, relation

    def matches_work(self, first: Paper, second: Paper) -> bool:
        if self.settings.mechanism("entities"):
            from .entities import work_binding

            if work_binding(first, second):
                return True
            # Keep title-only matches separate until document or identifier evidence exists.
            return first == second
        return same_paper(first, second)

    def lookup_doi(self, doi: str) -> Paper | None:
        item = self.cr(doi)
        if item.get("title"):
            return crossref_paper(item)
        item = self.oa(f"/works/https://doi.org/{quote(doi, safe='/')}")
        if item and item.get("title"):
            return open_alex_paper(item)
        if doi.startswith("10.48550/arxiv."):
            identifier = doi.removeprefix("10.48550/arxiv.")
            matches = self.arxiv_search("", identifier=identifier)
            return matches[0] if matches else None
        return None

    def arxiv_search(self, title: str, identifier: str = "") -> list[Paper]:
        params = (
            {"id_list": identifier}
            if identifier
            else {
                "search_query": 'ti:"' + title.replace('"', "")[:230] + '"',
                "max_results": 4,
            }
        )
        result = self.web.get("https://export.arxiv.org/api/query", "arXiv", params=params)
        if not result:
            return []
        import xml.etree.ElementTree as ET

        try:
            root = ET.fromstring(result.data)
        except ET.ParseError:
            return []
        ns = {"a": "http://www.w3.org/2005/Atom"}
        papers = []
        for item in root.findall("a:entry", ns):
            url = item.findtext("a:id", "", ns)
            found = arxiv_id(url)
            value = " ".join(item.findtext("a:title", "", ns).split())
            date = item.findtext("a:published", "", ns)[:10]
            if found and value and date[:4].isdigit():
                papers.append(
                    Paper(
                        title=value,
                        arxiv_id=found,
                        year=int(date[:4]),
                        published=date,
                        landing=[url],
                        authors=[
                            Author(name=author.text)
                            for author in item.findall("a:author/a:name", ns)
                            if author.text
                        ],
                        sources=[url],
                        pdf_links=[PDFLink(url=f"https://arxiv.org/pdf/{found}", source="arXiv")],
                    )
                )
        return papers

    def unpaywall(self, doi: str) -> list[PDFLink]:
        if not doi or not self.settings.scholarly_email:
            return []
        reply = self.web.json(
            f"https://api.unpaywall.org/v2/{quote(doi, safe='/')}",
            "Unpaywall",
            params={"email": self.settings.scholarly_email},
        )
        return [
            PDFLink(url=record["url_for_pdf"], source="Unpaywall OA")
            for record in (reply or {}).get("oa_locations") or []
            if record.get("url_for_pdf")
        ]
