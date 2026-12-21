"""Bounded author bibliography, cross-work citing groups, and industry evidence."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import re
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup

from .ecosystem_impact import load
from .http import Download
from .impact_common import as_dict, canonical_url, exact_excerpt, items, slug
from .models import Paper, merge_papers, normalized, same_paper
from .scholarly import OA, Scholarly, open_alex_paper, person_matches
from .store import timestamp
from .web_impact_search import ACTION, HYPOTHETICAL, article, iso_date
from .web_search import provider


def snapshot(ctx, raw, url, at):
    digest, path = ctx.web.store.blob(raw)
    return Download(raw, url, path.as_posix(), digest), at


def oa_query(ctx, path, **params):
    key = ctx.settings.openalex_api_key
    if key and key.get_secret_value():
        params["api_key"] = key.get_secret_value()
    url = OA + path

    def validate(raw):
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("OpenAlex results missing")

    page = ctx.snapshot(url, "OpenAlex", params=params, validate=validate)
    if not page:
        ctx.errors[-1]["stage"] = (
            "openalex_citation" if params.get("filter", "").startswith("cites:") else "openalex_catalog"
        )
        return {}, None
    data = json.loads(page[0].data)
    return (data if isinstance(data, dict) else {}), page


def cached_author_pages(ctx, identifier):
    connection = ctx.web.store.db
    directory = ctx.web.store.directory.resolve()
    for url, name, at in connection.execute(
        """SELECT final_url,body,fetched_at FROM cache
               WHERE final_url LIKE ? ORDER BY fetched_at DESC LIMIT 24""",
        (OA + "/works?%author.id%" + identifier + "%",),
    ):
        query = parse_qs(urlsplit(url).query).get("filter", [""])[0].split(",")
        path = (directory / name).resolve()
        if f"author.id:{identifier}" not in query or not path.is_relative_to(directory) or not path.is_file():
            continue
        try:
            value = json.loads(path.read_bytes())
        except ValueError:
            continue
        yield value, url, at, name


def select_works(works, limit, prior=()):
    def base(paper):
        return (paper.cited_by_count is not None, paper.cited_by_count or 0, paper.year or 0, paper.key)

    ordered = sorted(works, key=base, reverse=True)
    ids = {paper.key: paper for paper in ordered}
    by_openalex = {paper.openalex_id: paper for paper in ordered if paper.openalex_id}
    selected = {}
    for row in prior:
        paper = ids.get(row.get("id")) or by_openalex.get(row.get("openalex_id"))
        if paper and len(selected) < limit:
            selected.setdefault(paper.key, paper)

    def dimensions(paper):
        return (paper.topic or "", (paper.year or 0) // 4, paper.work_type or "")

    topics, periods, types = (Counter() for _ in range(3))

    def count(paper):
        topic, period, work_type = dimensions(paper)
        topics[topic] += 1
        periods[period] += 1
        types[work_type] += 1

    for paper in selected.values():
        count(paper)
    remaining = {paper.key: paper for paper in ordered if paper.key not in selected}
    while remaining and len(selected) < limit:

        def novelty(paper):
            topic, period, work_type = dimensions(paper)
            completeness = sum(
                map(bool, (paper.doi, paper.openalex_id, paper.abstract, paper.authors, paper.venue))
            )
            return (
                sum(
                    bool(value) and tally[value] == 0
                    for value, tally in ((topic, topics), (period, periods), (work_type, types))
                ),
                completeness,
                paper.year or 0,
                base(paper),
            )

        paper = (
            next(iter(remaining.values())) if len(selected) % 2 == 0 else max(remaining.values(), key=novelty)
        )
        selected[paper.key] = remaining.pop(paper.key)
        count(paper)
    return list(selected.values())


def bibliography(ctx, source, folder, scope, home):
    profile = ctx.profile
    existing = source.get("scholar_publications") or {}
    archived = load(folder / "homepage_publications.json", None) or source.get("homepage_publications") or []
    official = [Paper.model_validate(row) for row in items(archived)]
    official.extend(home)
    # This state is scoped to the original scholar and can explicitly declare catalog completeness.
    catalog_rows = existing.get("papers", []) if existing.get("scholar_id") == profile.scholar_id else []
    catalog = [Paper.model_validate(row) for row in items(catalog_rows)]
    archive_complete = bool(catalog and existing.get("complete") and existing.get("source"))
    graph = Scholarly(ctx.web, ctx.settings)
    identity = profile.academic_ids.get("openalex_id", "")
    if not identity and not archive_complete and (official or profile.academic_ids.get("orcid")):
        identity, comparisons = graph.resolve_scholar(
            scope.model_copy(update={"orcid": profile.academic_ids.get("orcid", "")}), official
        )
        if comparisons:
            profile.identity_evidence.append(
                {
                    "url": OA + "/authors",
                    "kind": "openalex_author_disambiguation",
                    "selected": identity,
                    "comparisons": comparisons,
                }
            )
    if identity and not re.fullmatch(r"(?:https://openalex\.org/)?A\d+", identity):
        identity = ""
    known = []
    index_fetched = index_matched = 0
    sources, index_total = [], None
    if catalog:
        known.extend(catalog)
        sources.append({"source": existing.get("source") or "scholar_publications", "works": len(catalog)})
    if official:
        sources.append(
            {"source": profile.homepage, "works": len({p.key for p in official}), "kind": "homepage"}
        )
        known.extend(
            p
            for p in official
            if not p.authors
            or any(any(person_matches(a.name, name) for name in profile.aliases) for a in p.authors)
        )
    if identity and not archive_complete:
        profile.academic_ids["openalex_id"] = identity
        author_id = identity.rsplit("/", 1)[-1]
        scope_filter = (
            f"author.id:{author_id},from_publication_date:{scope.from_year}-01-01,"
            f"to_publication_date:{scope.to_year}-12-31"
        )
        records = {}
        for number in range(1, (ctx.config.academic_work_limit + 49) // 50 + 1):
            value, evidence = oa_query(
                ctx, "/works", filter=scope_filter, sort="cited_by_count:desc", page=number, per_page=50
            )
            if evidence:
                meta_total = value.get("meta", {}).get("count")
                if type(meta_total) is int:
                    index_total = meta_total
                rows = items(value.get("results"))
                sources.append(
                    {
                        "source": evidence[0].url,
                        "works": len(rows),
                        "snapshot": evidence[0].file,
                        "kind": "author_index",
                    }
                )
                records.update({row["id"]: row for row in rows if row.get("id")})
                if len(rows) < 50:
                    break
            else:
                break
        if len(records) < ctx.config.academic_work_limit:
            for value, url, _, name in cached_author_pages(ctx, author_id):
                rows = items(value.get("results"))
                if parse_qs(urlsplit(url).query).get("filter") == [scope_filter]:
                    meta_total = value.get("meta", {}).get("count")
                    if type(meta_total) is int and index_total is None:
                        index_total = meta_total
                before = len(records)
                for row in rows:
                    if row.get("id"):
                        records.setdefault(row["id"], row)
                if len(records) > before:
                    sources.append(
                        {
                            "source": url,
                            "works": len(records) - before,
                            "snapshot": name,
                            "kind": "cached_author_index",
                        }
                    )
                if len(records) >= ctx.config.academic_work_limit:
                    break
        matched = [
            paper
            for item in records.values()
            if (paper := open_alex_paper(item)).title
            and any(a.openalex_id.rsplit("/", 1)[-1] == author_id for a in paper.authors)
        ]
        index_fetched, index_matched = len(records), len(matched)
        known.extend(matched)
    merged = []
    for work in known:
        if not work.title or not work.year or not scope.from_year <= work.year <= scope.to_year:
            continue
        match = next((i for i, other in enumerate(merged) if same_paper(work, other)), None)
        if match is None:
            merged.append(work)
        else:
            merged[match] = merge_papers(merged[match], work)
    prior = getattr(ctx, "previous_academic_works", []) if ctx.config.academic_selection == "resume" else []
    selected = select_works(merged, ctx.config.academic_work_limit, prior)
    if index_total is None and archive_complete:
        index_total = len(merged)
    ctx.stats.update(
        {
            "publication_sources": sources,
            "works_discovered": len(merged),
            "works_analyzed": len(selected),
            "publication_list_total": index_total,
            "year_range": [scope.from_year, scope.to_year],
            "bibliography_complete_for_scope": index_total is not None
            and len(selected) == len(merged)
            and (archive_complete or index_fetched >= index_total),
            "work_selection": "优先保留本次运行已入选且仍可核验的论文，新增名额兼顾被引量、主题、年份、类型和元数据完整性"
            if prior
            else "按被引量与主题、年份、类型覆盖交替选篇，同时考虑元数据完整性",
            "analyzed_works": [
                {"id": w.key, "title": w.title, "openalex_id": w.openalex_id} for w in selected
            ],
        }
    )
    ctx.stats["bibliography_funnel"] = {
        "index_reported_total": index_total,
        "index_records_fetched": index_fetched,
        "identity_matched": index_matched,
        "deduplicated": len(merged),
        "selected_for_analysis": len(selected),
        "excluded_index_identity_or_title": index_fetched - index_matched,
        "excluded_year_or_title": sum(
            not w.title or not w.year or not scope.from_year <= w.year <= scope.to_year for w in known
        ),
        "merged_duplicates": sum(
            bool(w.title and w.year and scope.from_year <= w.year <= scope.to_year) for w in known
        )
        - len(merged),
        "excluded_analysis_limit": len(merged) - len(selected),
    }
    if not selected:
        ctx.error(profile.homepage, "bibliography_unavailable")
    elif not ctx.stats["bibliography_complete_for_scope"]:
        ctx.error(profile.homepage, "bibliography_partial")
    return selected


def paper_url(paper):
    return next(
        (
            url
            for url in [
                f"https://doi.org/{paper.doi}" if paper.doi else "",
                paper.openalex_id,
                f"https://arxiv.org/abs/{paper.arxiv_id}" if paper.arxiv_id else "",
                f"https://www.semanticscholar.org/paper/{paper.semantic_id}" if paper.semantic_id else "",
                *paper.landing,
            ]
            if canonical_url(url)
        ),
        "",
    )


def identities(author):
    return {
        key: value.rstrip("/").rsplit("/", 1)[-1]
        for key, value in (
            ("orcid", author.orcid),
            ("openalex_id", author.openalex_id),
            ("semantic_id", author.semantic_id),
        )
        if value
    }


def cited_edges(ctx, source, folder, scope, works):
    edges = {}
    citing_aliases = {}
    archived = load(folder / "evidence.json", None)
    if archived is None:
        archived = [
            item.model_dump(mode="json") | {"evidence_id": key}
            for key, item in source.read_evidence()[0].items()
        ]
    profiles = source.get("research_profiles") or {}
    teams = load(folder / "important_teams.json", []) + profiles.get("teams", [])
    people = load(folder / "important_people.json", []) + profiles.get("people", [])
    known_teams, known_people = defaultdict(list), defaultdict(list)
    directory = ctx.web.store.directory.resolve()
    for row in items(teams):
        if (
            row.get("status") != "VERIFIED"
            or not row.get("team_id")
            or not canonical_url(row.get("source"))
            or not row.get("raw")
            or not row.get("snapshot")
        ):
            continue
        path = (directory / row["snapshot"]).resolve()
        if (
            path.is_relative_to(directory)
            and path.is_file()
            and sha256(path.read_bytes()).hexdigest() == path.name
        ):
            known_teams[row.get("evidence_id")].append(row)
    for row in items(people):
        if row.get("status") == "VERIFIED" and row.get("identifiers") and row.get("distinctions"):
            known_people[row.get("evidence_id")].append(row)

    def add(work, citing, record, relations, *, proof=None, evidence_id=None, origin):
        if not paper_url(citing) or not relations or same_paper(work, citing):
            return
        if not Scholarly(ctx.web, ctx.settings).eligible_citing(citing, work, scope):
            return
        aliases = [
            (field, getattr(citing, field))
            for field in ("doi", "arxiv_id", "openalex_id", "semantic_id")
            if getattr(citing, field)
        ]
        resolved = {citing_aliases[alias] for alias in aliases if alias in citing_aliases}
        citing_key = next(iter(resolved)) if len(resolved) == 1 else citing.key
        for alias in aliases:
            citing_aliases.setdefault(alias, citing_key)
        citing = citing.model_copy(update={"entity_key": citing_key})
        key = (work.key, citing_key)
        if key not in edges:
            same = next(
                (k for k, edge in edges.items() if k[0] == work.key and same_paper(edge["paper"], citing)),
                None,
            )
            key = same or key
        edge = edges.setdefault(
            key,
            {
                "work": work,
                "paper": citing,
                "record": record,
                "relations": list(relations),
                "proof": proof,
                "origins": set(),
                "teams": [],
                "people": [],
            },
        )
        edge["paper"] = merge_papers(edge["paper"], citing)
        edge["origins"].add(origin)
        if proof:
            edge["proof"] = proof
            edge["record"] = record
        edge["relations"] = list(dict.fromkeys(edge["relations"] + relations))
        edge["teams"].extend(
            team for team in known_teams.get(evidence_id, []) if citing.title in team.get("outputs", [])
        )
        edge["people"].extend(known_people.get(evidence_id, []))
        return key

    for row in items(archived):
        relations = [
            r
            for r in row.get("relations", [])
            if str(r).startswith((OA, "https://api.semanticscholar.org", "https://opencitations.net"))
        ]
        if not relations or not row.get("target") or not row.get("citing"):
            continue
        target = Paper.model_validate(row["target"])
        matched = next((work for work in works if same_paper(work, target)), None)
        if matched:
            add(
                matched,
                Paper.model_validate(row["citing"]),
                {k: row[k] for k in ("target", "citing", "relations")},
                relations,
                evidence_id=row.get("evidence_id"),
                origin="archived_citation_graph",
            )
    limit = ctx.config.academic_citations_per_work
    statuses = []
    by_work = Counter(key[0] for key in edges)
    for work in works:
        identifier = work.openalex_id.rsplit("/", 1)[-1]
        row = {
            "work_id": work.key,
            "title": work.title,
            "status": "not_attempted",
            "requests": 0,
            "archived_edges": by_work[work.key],
        }
        statuses.append(row)
        if not limit or not re.fullmatch(r"W\d+", identifier) or by_work[work.key] >= limit:
            row["reason"] = (
                "citation_query_disabled"
                if not limit
                else "no_openalex_work_id"
                if not re.fullmatch(r"W\d+", identifier)
                else "archived_sample_sufficient"
            )
            continue
        baseline = {key for key in edges if key[0] == work.key}
        before = ctx.web.calls
        data, evidence = oa_query(
            ctx, "/works", filter=f"cites:{identifier}", sort="cited_by_count:desc", per_page=limit
        )
        row["requests"] = ctx.web.calls - before
        ctx.count("citation_metadata_queries")
        if evidence:
            rows = data["results"]
            row.update(
                status=("cache_miss_fetch_success" if rows else "cache_miss_fetch_empty")
                if row["requests"]
                else "cache_hit",
                returned=len(rows),
                snapshot=evidence[0].file,
            )
            for raw in items(rows):
                citing = open_alex_paper(raw)
                if citing.title and any(
                    str(ref).rsplit("/", 1)[-1] == identifier for ref in raw.get("referenced_works") or []
                ):
                    source = "openalex_referenced_works" if row["requests"] else "cached_openalex_cite_filter"
                    add(work, citing, raw, [evidence[0].url], proof=evidence, origin=source)
        else:
            reason = ctx.web.last_error or "parse_error"
            row.update(
                reason=reason,
                status={
                    "not_in_cache": "fetch_disabled",
                    "http_budget_exhausted": "fetch_skipped_budget",
                }.get(reason, "fetch_error"),
            )
        # Previously verified cite-filter snapshots can use another page size.
        for citing, relation, raw, origin_proof in Scholarly(ctx.web, ctx.settings).cached_citation_pages(
            identifier, with_metadata=True
        ):
            if key := add(
                work, citing, raw, [relation], proof=origin_proof, origin="cached_openalex_cite_filter"
            ):
                baseline.add(key)
                if len(baseline) >= limit:
                    break
    edges_by_work = Counter(key[0] for key in edges)
    for row in statuses:
        row["collected_edges"] = edges_by_work[row["work_id"]]
        if (
            row["status"] not in {"cache_hit", "cache_miss_fetch_success", "cache_miss_fetch_empty"}
            and row["collected_edges"]
        ):
            row["fallback"] = "graph_fallback"
    ctx.stats["citation_queries"] = statuses
    ctx.stats["citation_query_outcomes"] = dict(Counter(row["status"] for row in statuses))
    ctx.stats["works_with_empty_citation_query"] = sum(
        row.get("returned") == 0 and not row["collected_edges"] for row in statuses
    )
    return list(edges.values())


def academic(ctx, source, folder, scope, home):
    works = bibliography(ctx, source, folder, scope, home)
    edges = cited_edges(ctx, source, folder, scope, works)
    with_citations = len({e["work"].key for e in edges})
    ctx.stats.update(
        citation_relations=len(edges),
        works_with_citations=with_citations,
        citing_edges=len(edges),
        unique_citing_works=len({e["paper"].key for e in edges}),
        works_with_citation_data=with_citations,
        works_without_citation_data=len(works) - with_citations,
        citation_origins=dict(Counter(origin for e in edges for origin in e["origins"])),
    )
    ctx.stats["bibliography_funnel"].update(
        works_with_citation_data=with_citations, works_without_citation_data=len(works) - with_citations
    )
    if not edges:
        ctx.error("", "citation_metadata_unavailable")
        return []
    # Bridge authors across ID systems only through a unique, nonconflicting record.
    author_groups, groups = defaultdict(list), {}
    bridges = defaultdict(set)
    institution_ids = defaultdict(set)
    for edge in edges:
        for author in edge["paper"].authors:
            ids = identities(author)
            if ids.get("orcid"):
                for kind in ("openalex_id", "semantic_id"):
                    if ids.get(kind):
                        bridges[kind, ids[kind]].add(ids["orcid"])
        for entry in items(edge["record"].get("authorships")):
            author_id = str(as_dict(entry.get("author")).get("id") or "").rsplit("/", 1)[-1]
            if not re.fullmatch(r"A\d+", author_id):
                continue
            for institution in items(entry.get("institutions")):
                identifier = str(institution.get("id") or "").rsplit("/", 1)[-1]
                name = normalized(institution.get("display_name") or "")
                if name and re.fullmatch(r"I\d+", identifier):
                    institution_ids[(edge["paper"].key, author_id, name)].add(identifier)
    for edge in edges:
        work, citing = edge["work"], edge["paper"]
        # Same paper coauthor and possible same-name scholar identities are kept out of the external groups.
        self_ids = {(k, v.rsplit("/", 1)[-1]) for k, v in ctx.profile.academic_ids.items()}
        for a in work.authors:
            self_ids.update(identities(a).items())
        for rank, author in enumerate(citing.authors):
            ids = identities(author)
            namesake = any(person_matches(author.name, name) for name in ctx.profile.aliases)
            if namesake or self_ids.intersection(ids.items()):
                continue
            canon = {value for key in ids.items() for value in bridges.get(key, ())}
            if ids.get("orcid"):
                canon.add(ids["orcid"])
            conflict = len(canon) > 1
            if len(canon) == 1:
                identity = "orcid:" + next(iter(canon))
            elif ids and not conflict:
                kind = next(iter(ids))
                identity = f"{kind}:{ids[kind]}"
            else:
                identity = f"unresolved:{citing.key}:{rank}"
            author_groups[identity].append((author, edge))
        for team in edge["teams"]:
            if any(
                normalized(team["name"]) == normalized(t["name"])
                for t in ctx.profile.teams
                if t["verification_status"] == "verified"
            ):
                continue
            key = "team:" + team["team_id"]
            groups.setdefault(
                key,
                {
                    "name": team["name"],
                    "group_type": "team",
                    "affiliations": set(),
                    "edges": [],
                    "identity_evidence": [],
                },
            )
            groups[key]["affiliations"].update([team.get("institution")] if team.get("institution") else [])
            groups[key]["edges"].append(edge)
            if team not in groups[key]["identity_evidence"]:
                groups[key]["identity_evidence"].append(team)
    for key, rows in author_groups.items():
        author = rows[0][0]
        groups[key] = {
            "name": author.name,
            "group_type": "author",
            "affiliations": set(),
            "edges": [e for _, e in rows],
            "identity_evidence": [],
            "identifiers": identities(author),
        }
        for person, edge in rows:
            groups[key]["affiliations"].update(person.affiliations)
            for profile in edge["people"]:
                ids = profile["identifiers"]
                if (
                    any(
                        person_id == str(ids.get(kind, "")).rstrip("/").rsplit("/", 1)[-1]
                        for kind, person_id in identities(person).items()
                    )
                    and profile not in groups[key]["identity_evidence"]
                ):
                    groups[key]["identity_evidence"].append(profile)
            if key.startswith("unresolved:"):
                continue
            for affiliation in person.affiliations:
                label = normalized(affiliation)
                author_id = identities(person).get("openalex_id", "")
                candidates = institution_ids[(edge["paper"].key, author_id, label)]
                identifier = next(iter(candidates)) if len(candidates) == 1 else ""
                inst_key = "institution:openalex:" + identifier if identifier else "institution:" + label
                institution = groups.setdefault(
                    inst_key,
                    {
                        "name": affiliation,
                        "group_type": "institution",
                        "affiliations": set(),
                        "edges": [],
                        "identity_evidence": [],
                        "author_keys": set(),
                        "identifiers": {"openalex_id": identifier} if identifier else {},
                    },
                )
                institution["affiliations"].add(affiliation)
                institution["edges"].append(edge)
                institution["author_keys"].add(key)
    ranked = sorted(
        groups.items(),
        key=lambda entry: (
            entry[0].startswith("unresolved:"),
            -len({e["work"].key for e in entry[1]["edges"]}),
            -len({e["paper"].key for e in entry[1]["edges"]}),
            entry[0],
        ),
    )
    limit = ctx.config.academic_citing_author_limit
    primary = [entry for entry in ranked if entry[1]["group_type"] in {"author", "team"}][:limit]
    affiliations = [entry for entry in ranked if entry[1]["group_type"] == "institution"][:limit]
    result = [academic_case(ctx, key, group) for key, group in primary + affiliations]
    ctx.stats.update(
        citing_groups_discovered=len(groups),
        citing_groups_retained=len(result),
        unresolved_author_observations=sum(key.startswith("unresolved:") for key in groups),
        distinct_citing_authors=sum(not key.startswith("unresolved:") for key in author_groups),
        distinct_citing_teams=sum(group["group_type"] == "team" for group in groups.values()),
        distinct_affiliations=sum(key.startswith("institution:openalex:") for key in groups),
        unresolved_affiliation_labels=sum(
            key.startswith("institution:") and not key.startswith("institution:openalex:") for key in groups
        ),
    )
    return result


def academic_case(ctx, key, group):
    edges = list({(e["work"].key, e["paper"].key): e for e in group["edges"]}.values())
    work_ids = sorted({e["work"].key for e in edges})
    named = group["name"]
    unresolved = key.startswith("unresolved:")
    citing = {e["paper"].key: e["paper"] for e in edges}
    group_type = group["group_type"]
    if group_type == "institution":
        kind = "CITING_INSTITUTION"
    else:
        kind = ("RECURRING_" if len(work_ids) >= 2 and not unresolved else "CITING_") + group_type.upper()
    references = [
        {
            "work_id": e["work"].key,
            "work_title": e["work"].title,
            "citing_id": e["paper"].key,
            "citing_title": e["paper"].title,
            "url": paper_url(e["paper"]),
            "graph_sources": e["relations"],
            "source_snapshot": e["proof"][0].file if e["proof"] else None,
        }
        for e in edges
    ]
    # Include data records underlying the aggregated claim, with their original graph source locators.
    origin = references[0]["url"]
    payload = json.dumps(
        {
            "identity": key,
            "name": named,
            "source_records": [
                {"reference": ref, "source_record": edge["record"]} for ref, edge in zip(references, edges)
            ],
        },
        ensure_ascii=False,
        indent=2,
    ).encode()
    archive = snapshot(ctx, payload, origin, timestamp())
    excerpt = next(line.strip() for line in payload.decode().splitlines() if '"citing_title":' in line)
    statement = (
        f"当前样本有 {len(citing)} 篇署名含「{named}」的引用论文，涉及 {len(work_ids)} 篇目标作品。身份尚未确认。"
        if unresolved
        else f"{named}关联的 {len(citing)} 篇引用论文共引用了该学者的 {len(work_ids)} 篇不同作品。"
    )
    return ctx.case(
        None,
        "academic_group",
        origin,
        "citation_graph_aggregation",
        category="academic",
        impact_type=kind,
        title=named,
        publisher=named,
        publisher_type=group_type,
        description=statement,
        impact_explanation=statement,
        related_work_ids=work_ids,
        evidence=archive,
        evidence_url=origin,
        evidence_text=excerpt,
        verification_status="candidate" if unresolved else "verified",
        confidence="low" if unresolved else "medium",
        metrics={
            "distinct_works_cited": len(work_ids),
            "total_citations": len(citing),
            "distinct_identified_authors": len(group["author_keys"]) if "author_keys" in group else None,
        },
        details={
            "identity_key": key,
            "affiliations": sorted(group["affiliations"]),
            "identifiers": group.get("identifiers", {}),
            "identity_evidence": group["identity_evidence"],
            "representative_citing_papers": sorted(references, key=lambda row: row["citing_title"])[:5],
            "research_topics": sorted({e["paper"].topic for e in edges if e["paper"].topic}),
            "citation_relationships": references,
            "evidence_kind": "archived_metadata_aggregate",
        },
    )


WEB_TYPES = {
    "INDUSTRY_COLLABORATION",
    "INDUSTRIAL_ADOPTION",
    "PRODUCT_INTEGRATION",
    "PRODUCTION_DEPLOYMENT",
    "TECHNICAL_COMMUNITY_USE",
    "TECHNICAL_COMMUNITY_INTEGRATION",
    "PUBLIC_HOSTED_SERVICE",
    "MENTION_ONLY",
}
PROJECT_SEARCH = {
    "third_party_use": 'application OR "we used" OR adopted OR "we evaluated" OR benchmark',
    "technical_integration": 'integration OR "integrated into" OR "added support" OR framework OR API',
    "tutorial_reproduction": 'tutorial OR "we reproduced" OR reproduce OR implementation',
}
OWN_ACTION = re.compile(r"\b(?:we|our)\b|我们|本公司", re.I)
EXPLICIT_USE = re.compile(
    r"\b(?:use|used|adopt(?:ed)?|deployed|integrated|runs?|running|serves?|collaborat\w*|partnered)\b|已采用|已部署|集成|合作",
    re.I,
)
WEB_ACTIONS = {
    "INDUSTRY_COLLABORATION": r"\b(?:partnered|collaborat(?:ed|ion)|joint project|jointly developed)\b|开展合作|联合研发",
    "INDUSTRIAL_ADOPTION": ACTION["INDUSTRIAL_ADOPTION"] + r"|已采用",
    "PRODUCT_INTEGRATION": r"\b(?:integrated|built into|powering|incorporated)\b|集成",
    "PRODUCTION_DEPLOYMENT": ACTION["PRODUCTION_DEPLOYMENT"] + r"|\bproduction environment\b|生产环境",
    "TECHNICAL_COMMUNITY_USE": r"\b(?:use[ds]?|using|ran|run[s]?|implement(?:s|ed)?|reproduc(?:e[ds]?|ing)|"
    r"evaluat(?:e[ds]?|ing)|benchmark(?:s|ed|ing)?|tested)\b|使用|复现|评测|实测",
    "TECHNICAL_COMMUNITY_INTEGRATION": r"\b(?:integrat(?:e[ds]?|ing)|added support for|incorporated|built into|"
    r"wired into|implemented (?:a |an )?(?:adapter|plugin))\b|接入|集成|添加了支持",
    "PUBLIC_HOSTED_SERVICE": ACTION["PUBLIC_HOSTED_API"] + r"|在线服务",
}
WEB_EXPLANATIONS = {
    "INDUSTRY_COLLABORATION": "来源公开说明了与该学者或团队开展的企业合作。",
    "INDUSTRIAL_ADOPTION": "企业在公开材料中说明其采用了相关技术。",
    "PRODUCT_INTEGRATION": "发布者公开说明已将相关技术集成到产品或服务中。",
    "PRODUCTION_DEPLOYMENT": "企业公开说明了该技术在生产环境中的部署。",
    "TECHNICAL_COMMUNITY_USE": "外部发布者在公开材料中记录了对相关技术的使用、复现或评测。",
    "TECHNICAL_COMMUNITY_INTEGRATION": "外部发布者在公开材料中说明了如何将相关技术接入其工具、框架或系统。",
    "PUBLIC_HOSTED_SERVICE": "平台公开提供相关技术的在线服务。当前证据仅支持服务已公开。",
}
WITHDRAWN_USE = re.compile(
    r"\b(?:we|our (?:company|team))\s+(?:no longer (?:use|deploy|provide)|"
    r"(?:have )?stopped (?:using|deploying|providing))\b|我们(?:已停用|不再使用|不再部署)",
    re.I,
)
COMMUNITY_TYPES = {"TECHNICAL_COMMUNITY_USE", "TECHNICAL_COMMUNITY_INTEGRATION"}
COMMERCIAL_TYPES = {
    "INDUSTRY_COLLABORATION",
    "INDUSTRIAL_ADOPTION",
    "PRODUCT_INTEGRATION",
    "PRODUCTION_DEPLOYMENT",
}
COMPANY_ROLE = (
    r"(?:co[- ]?founder|founder|chief scientist|chief technology officer|chief scientific officer|CTO|"
    r"(?:technical|research) (?:lead|director)|head of (?:research|engineering|technology))"
)
COMPANY_NAME = (
    r"(?P<company>[A-Z][\w&'-]*(?:[ \t]+(?:[A-Z][\w&'-]*|of|and)){0,7})(?:\s+(?:Ltd\.?|Inc\.?|LLC|Corp\.?))?"
)
ROLE_COMPANY = re.compile(
    rf"(?P<role>(?i:{COMPANY_ROLE})(?:\s+and\s+(?i:{COMPANY_ROLE}))?)\s+(?:of|at)\s+{COMPANY_NAME}"
)
FOUNDED_COMPANY = re.compile(rf"(?P<role>(?i:co[- ]?founded|founded))\s+{COMPANY_NAME}")
ZH_COMPANY = re.compile(
    r"(?:(?:担任|出任|任)(?P<company>[\u3400-\u9fffA-Za-z0-9]{2,30}?)(?:公司)?(?:的)?"
    r"(?P<role>首席科学家|首席技术官|技术负责人|研发负责人|研究负责人|联合创始人|创始人)|"
    r"(?P<found>联合创立|联合创办|创立|创办)(?:了)?(?P<created>[\u3400-\u9fffA-Za-z0-9]{2,30}?)(?:公司)?(?=[，。；\s]|$))"
)
BUSINESS = re.compile(
    r"\b(?:company|corporation|commerciali[sz]\w*|startup|enterprise|industry|industrial\w*|"
    r"business|Ltd|Inc|LLC|Corp)\b|公司|企业|商业化|产业化",
    re.I,
)
SECTORS = {
    "automotive": r"\b(?:automotive|vehicle|cockpit|in-car)\b|汽车|座舱|车载",
    "education": r"\b(?:education|classroom|schools?)\b|教育|课堂",
    "enterprise": r"\b(?:enterprise|contact center|business services)\b|企业服务|客服",
}
SOURCE_PRIORITY = {"first_party": 0, "uncertain": 1, "third_party": 2}
PROJECT_SITES = {"github.com": "github", "huggingface.co": "huggingface"}
BYLINE = re.compile(
    r"^[ \t]*(?:(?i:author\s*[:：]|作者\s*[:：])\s*([^\n,|]{2,80})|"
    r"[Bb]y[ \t]+([A-Z][\w.'’-]*(?:[ \t]+[A-Z][\w.'’-]*){1,4}))[ \t]*$",
    re.M,
)
PUBLISHER_ACTION = re.compile(r"\b(?:I|we|our)\b|我们|本人|本项目", re.I)
PROJECT_ACTION = re.compile(
    r"\b(?:this|the) (?:repository|project|plugin|benchmark|model|implementation) "
    r"(?:uses|implements|reproduces|evaluates|benchmarks|integrates|adds support for)\b",
    re.I,
)
UNCONFIRMED_PRACTICE = re.compile(
    r"\b(?:how to|can|could|may|might|would|will|plan(?:s|ned)? to|intend(?:s)? to|"
    r"should|please|not|never|don't|doesn't|didn't)\b|仅供参考|可用于|尚未|计划|并未|没有",
    re.I,
)


def contains(text, name):
    if name and re.search(r"[\u3400-\u9fff]", name):
        return name in text
    return bool(name and re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text, re.I))


def verified_team_names(profile):
    titles = [t["name"] for t in profile.teams if t["verification_status"] == "verified"]
    return list(
        dict.fromkeys(
            title
            for text in titles
            for title in [*(term for term in re.findall(r"\(([A-Z][A-Z0-9-]{3,})\)", text)), text]
        )
    )


def affiliated_companies(ctx, cases):
    profile = ctx.profile
    homepage = canonical_url(profile.homepage)
    directory = ctx.web.store.directory.resolve()
    sources = [
        (e.get("url"), e.get("snapshot"), e.get("sha256"), e.get("quote")) for e in profile.identity_evidence
    ]
    sources += [
        (c.evidence_url, c.evidence_snapshot, c.evidence_sha256, c.evidence_text)
        for c in cases
        if c.category == "industry" and c.evidence_text
    ]
    companies = {}
    for url, filename, digest, excerpt in dict.fromkeys(sources):
        if not canonical_url(url) or not filename or not digest:
            continue
        path = (directory / filename).resolve()
        try:
            if not path.is_relative_to(directory):
                continue
            raw = path.read_bytes()
        except OSError:
            continue
        if sha256(raw).hexdigest() != digest:
            continue
        soup = BeautifulSoup(raw, "html.parser")
        visible = soup.get_text(" ", strip=True)
        official = canonical_url(url) == homepage and any(
            canonical_url(e.get("url")) == homepage and e.get("snapshot") == filename
            for e in profile.identity_evidence
        )
        names = list(dict.fromkeys([profile.name, *profile.aliases]))
        if not official and not (
            any(contains(visible[:1500], name) for name in names)
            and any(contains(visible[:1500], institution) for institution in profile.affiliations)
        ):
            continue
        sections = [tag.get_text(" ", strip=True) for tag in soup.select("p, li")]
        for quote in re.split(
            r"(?<=[.!?。；])\s+|(?<=[。；])|\n", "\n".join([excerpt or "", *sections, visible[:1800]])
        ):
            if not 12 <= len(quote) <= 800 or not exact_excerpt(quote, visible):
                continue
            role = ROLE_COMPANY.search(quote) or FOUNDED_COMPANY.search(quote) or ZH_COMPANY.search(quote)
            if not role:
                continue
            prefix = quote[: role.start()]
            if re.search(
                r"\b(?:not|never|may|would|could|plans? to|interviewed|met with|introduced|invited|"
                r"spoke with|quoted|according to)\b|并非|不是|计划|采访|会见|邀请",
                prefix,
                re.I,
            ):
                continue
            named_subject = any(
                re.search(r"(?:^|[，。.!?]\s*)" + re.escape(name) + r"(?:\b|(?=[任担创曾，]))", prefix, re.I)
                for name in names
                if name
            )
            first_person = official and bool(re.match(r"^\s*(?:I\b|我)", prefix, re.I))
            if not (named_subject or first_person):
                continue
            fields = role.groupdict()
            name = fields.get("company") or fields.get("created") or ""
            base = re.sub(r"\s+(?:Ltd|Inc|LLC|Corp|Corporation)[.]?$", "", name, flags=re.I).strip()
            if not base or any(normalized(base) == normalized(team["name"]) for team in profile.teams):
                continue
            links = [
                canonical_url(urljoin(url, a.get("href", "")))
                for a in soup.select("a[href]")
                if normalized(a.get_text(" ", strip=True)) == normalized(base)
            ]
            executive = re.search(
                r"\b(?:chief|CTO|technical lead|research director)\b|首席|技术负责人|研发负责人|研究负责人",
                role[0],
                re.I,
            )
            if not (
                BUSINESS.search(quote)
                or (
                    executive
                    and not re.search(
                        r"\b(?:lab|university|institute|college|school|"
                        r"faculty|department)\b|实验室|大学|学院|研究院",
                        base,
                        re.I,
                    )
                )
            ):
                continue
            key = normalized(base)
            if key not in companies:
                companies[key] = {
                    "name": base,
                    "aliases": [base],
                    "roles": [],
                    "evidence": [],
                    "official_urls": [],
                    "sectors": [],
                }
            company = companies[key]
            company["aliases"] = list(dict.fromkeys([*company["aliases"], name]))
            position = fields.get("role") or fields.get("found")
            if position not in company["roles"]:
                company["roles"].append(position)
            proof = {
                "role": position,
                "quote": quote.strip(),
                "url": canonical_url(url),
                "snapshot": filename,
                "sha256": digest,
            }
            if proof not in company["evidence"]:
                company["evidence"].append(proof)
            company["official_urls"] = list(dict.fromkeys([*company["official_urls"], *filter(None, links)]))
            business_context = " ".join(section for section in sections if contains(section, base)) or quote
            company["sectors"] = sorted(
                set(company["sectors"])
                | {
                    sector
                    for sector, pattern in SECTORS.items()
                    if re.search(pattern, business_context, re.I)
                }
            )
            if re.search(
                r"\b(?:speech|voice) (?:and language )?(?:processing |recognition )?technolog\w*\b|语音技术",
                business_context,
                re.I,
            ):
                company["sectors"] = sorted(set(company["sectors"]) | {"automotive", "enterprise"})
    return list(companies.values())


def company_anchors(companies):
    intents = {
        "customer_deployment": '"customer case" OR deployment OR "customer story"',
        "product_integration": '"product integration" OR solution OR "technology adoption"',
        "commercial_production": 'production OR "commercial application" OR "production vehicles"',
        "industry_partnership": 'partnership OR "joint development" OR collaboration',
    }
    anchors = []
    for intent, terms in intents.items():
        for company in companies:
            sectors = company["sectors"] or ["automotive", "education", "enterprise"]
            sector_terms = (
                [f'"{sector} deployment"' for sector in sectors] if intent == "commercial_production" else []
            )
            if "automotive" in sectors and intent == "product_integration":
                sector_terms.append('"smart cockpit integration"')
            if "automotive" in sectors and intent == "commercial_production":
                sector_terms.append('"automotive production"')
            filters = " OR ".join([terms, *sector_terms])
            subject = " OR ".join(f'"{alias}"' for alias in company["aliases"][:3])
            anchors.append(
                {
                    "name": company["name"],
                    "kind": "company",
                    "related": normalized(company["name"]),
                    "purpose": intent,
                    "aliases": company["aliases"],
                    "query": f"({subject}) ({filters}) -site:github.com -site:huggingface.co",
                }
            )
    return anchors


def company_source(company, url, publisher, text):
    aliases = company["aliases"]
    publisher_name = re.sub(r"\s+(?:ltd|inc|llc|corp|corporation|limited)$", "", normalized(publisher))
    named_publisher = publisher_name == normalized(company["name"])
    host = (urlsplit(url).hostname or "").removeprefix("www.")
    declared_hosts = {
        (urlsplit(entry).hostname or "").removeprefix("www.") for entry in company["official_urls"]
    }
    label = re.sub(r"[^a-z0-9]", "", company["name"].casefold())
    domains = {
        entry[entry.index(label + ".") :]
        for entry in declared_hosts
        if label and label in entry.split(".")[:-1]
    }
    declared_host = host in declared_hosts or any(
        host == domain or host.endswith("." + domain) for domain in domains
    )
    return named_publisher or (declared_host and any(contains(text, alias) for alias in aliases))


def company_source_priority(url, item, companies):
    text = item["title"] + " " + item.get("description", "")
    official = any(company_source(company, url, item.get("publisher", ""), text) for company in companies)
    industry_source = re.search(
        r"\b(?:association|conference|government|industry news|trade publication|industry report)\b|行业协会|行业媒体|政府",
        text,
        re.I,
    )
    action = re.search(
        r"\b(?:deployed|integrated|selected|adopted|partnered|production vehicles|jointly developed)\b|已部署|量产|已集成",
        text,
        re.I,
    )
    actor = re.search(r"\b(?:we|our|customer|partner|manufacturer)\b|我们|客户|合作伙伴", text, re.I)
    if official:
        return 1 if action else 0
    if action and actor and not industry_source:
        return 3
    return 2 if industry_source else 1


def project_listing(url, title):
    host = urlsplit(url).hostname or ""
    if host in PROJECT_SITES or host.endswith(".github.io") or host in {"arxiv.org", "pypi.org"}:
        return True
    return bool(
        re.search(
            r"\b(?:open.source project|project overview|repository directory|model card)\b|开源项目简介",
            title,
            re.I,
        )
        and not re.search(
            r"\b(?:deployed|integrated|customer|partnership|production)\b|客户|部署|量产|集成", title, re.I
        )
    )


def company_application(impact, quote, body, publisher, actor, company, source_url, relation):
    if project_listing(source_url, ""):
        return None
    names = {normalized(alias) for alias in company["aliases"]}
    actor = actor.strip() if isinstance(actor, str) else ""
    statements = [
        sentence
        for sentence in re.split(r"(?<=[.!?。；])\s+|(?<=[。；])", quote)
        if any(contains(sentence, alias) for alias in company["aliases"])
    ]
    completed = r"deployed|integrated|adopted|installed|implemented|used|uses|jointly developed|partnered|已部署|已集成|已采用|已量产|联合研发"
    organization = r"(?:[A-Z][A-Za-z0-9&.-]*(?:[ -](?:[A-Z][A-Za-z0-9&.-]*|of|and|the)){0,6})"
    for sentence in statements:
        signed = re.search(
            r"\bsigned (?:an? |the )?(?:memorandum of (?:cooperation|understanding)|"
            r"(?:strategic |cooperation |partnership )?agreement)\b|已?签署.{0,20}(?:协议|备忘录)",
            sentence,
            re.I,
        )
        if signed and relation == "third_party" and publisher:
            parties = sentence[: signed.start()]
            other = re.sub(r"\([^)]*\)", "", parties)
            other = re.sub("|".join(re.escape(alias) for alias in company["aliases"]), "", other, flags=re.I)
            # Remove the company and keep the other signatory, including names after a press-release dateline.
            other = re.split(r"[,—:]", other)[-1].strip()
            other = re.sub(r"^(?:and|with)\s+|\s+(?:and|with)$", "", other).strip()
            if re.fullmatch(organization, other):
                return {"impact_type": "INDUSTRY_COLLABORATION", "basis": "signed_agreement", "actor": other}
        if re.search(
            r"\b(?:aims? to|agreed to|expected to|would|will|plans? to|demo|prototype|not|never)\b|意向|拟合作|未来|计划|尚未",
            sentence,
            re.I,
        ):
            continue
        scenario = re.search(
            r"\b(?:product|service|platform|system|solution|vehicle|production|customer|campus|tool|robot|"
            r"classroom|editor|cockpit|deployment)\w*\b|产品|服务|平台|系统|车型|量产|部署|客户|座舱",
            sentence,
            re.I,
        )
        if impact != "INDUSTRY_COLLABORATION" and not scenario:
            continue
        if impact != "INDUSTRY_COLLABORATION" and re.search(r"\bdeployment\b|量产", sentence, re.I):
            offset = body.casefold().find(sentence.casefold())
            context = body[max(0, offset - 650) : offset + len(sentence)] if offset >= 0 else sentence
            disclosure = re.search(
                r"\b(?:draft prospectus|prospectus|regulatory filing)\b|招股说明书|招股书", context, re.I
            )
            attribution = any(
                re.search(re.escape(alias) + r"\s+(?:says|stated|disclosed|reported)\b", sentence, re.I)
                for alias in company["aliases"]
            )
            delivered = re.search(
                r"\b(?:provided|supplied|delivered|integrated)\b|已提供|已交付", sentence, re.I
            )
            if (
                disclosure
                and attribution
                and delivered
                and actor
                and contains(sentence, actor)
                and normalized(actor) not in names
            ):
                return {"impact_type": "PRODUCTION_DEPLOYMENT", "basis": "company_disclosure", "actor": actor}
        if not publisher or relation != "third_party":
            continue
        match = re.search(
            r"(?P<actor>\b" + organization + r"|\bWe)\s+(?:has\s+)?(?P<action>(?i:" + completed + r"))\b",
            sentence,
        )
        if not match:
            continue
        named = match["actor"]
        if named.casefold() == "we":
            named = publisher
        if normalized(named) in names or re.search(
            r"\b(?:how to|can|could|may|might)\b|可用于", sentence, re.I
        ):
            continue
        if actor and normalized(actor) != normalized(named):
            documented_alias = bool(
                re.search(re.escape(actor) + r"\s*\(" + re.escape(named) + r"\)", body, re.I)
            )
            if not documented_alias:
                continue
        action = match["action"].casefold()
        actual_type = (
            "PRODUCTION_DEPLOYMENT"
            if action in {"deployed", "installed", "已部署", "已量产"}
            else "PRODUCT_INTEGRATION"
            if action in {"integrated", "已集成"}
            else "INDUSTRY_COLLABORATION"
            if action in {"partnered", "jointly developed", "联合研发"}
            else "INDUSTRIAL_ADOPTION"
        )
        return {"impact_type": actual_type, "basis": "third_party_report", "actor": named}
    return None


def platform_account(url):
    parts = urlsplit(url)
    host = parts.hostname or ""
    if host.endswith(".github.io") and re.fullmatch(
        r"[a-z0-9][a-z0-9-]*", account := host.removesuffix(".github.io")
    ):
        return "github", account
    platform = PROJECT_SITES.get(parts.hostname)
    path = parts.path.strip("/").split("/")
    if platform == "github" and path[0] == "orgs":
        path = path[1:2] if len(path) > 1 else []
    if platform == "huggingface" and path[0] in {"spaces", "datasets", "collections"}:
        path = path[1:]
    account = path[0].casefold() if path else ""
    if (
        not platform
        or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", account)
        or account
        in {
            "orgs",
            "topics",
            "models",
            "spaces",
            "datasets",
            "collections",
            "search",
            "blog",
            "docs",
            "join",
            "explore",
        }
    ):
        return None
    if len(path) > 2 and path[2] in {
        "issues",
        "discussions",
        "pull",
        "pulls",
        "commit",
        "commits",
        "community",
        "discuss",
    }:
        return None
    return platform, account


def source_identities(profile, cases):
    teams = [team for team in profile.teams if team["verification_status"] == "verified"]
    names = {normalized(name) for name in [profile.name, *profile.aliases] if name}
    affiliations = list(profile.affiliations)
    labels = verified_team_names(profile)
    entries = {
        url
        for value in [profile.homepage, *(team["homepage"] for team in teams)]
        if (url := canonical_url(value))
    }
    profiles = set(entries)
    accounts = {
        (a["platform"].casefold(), a["account"].casefold())
        for a in profile.verified_accounts
        if a.get("verification_status", "verified") == "verified"
    }
    ownership = defaultdict(set)
    for case in cases:
        if case.verification_status != "verified" or case.impact_type not in {
            "SCHOLAR_PROJECT",
            "LAB_PROJECT",
        }:
            continue
        if account := platform_account(case.source_url):
            accounts.add(account)
        if case.source_type in {"github_project", "hf_project"} and (name := slug(case.title)):
            owner = name.split("/", 1)[0]
            platform = "github" if case.source_type == "github_project" else "huggingface"
            accounts.add((platform, owner.casefold()))
            ownership[normalized(owner)].add(name)
        for field in ("authors", "maintainers"):
            people = case.details.get(field) or []
            for person in people if isinstance(people, list) else [people]:
                metadata = as_dict(person)
                name = person if isinstance(person, str) else metadata.get("name", "")
                if isinstance(name, str) and name.strip():
                    names.add(normalized(name))
                entries_for_person = [metadata.get(key) for key in ("url", "homepage", "profile_url")]
                for value in entries_for_person:
                    if url := canonical_url(value):
                        profiles.add(url)
                        if account := platform_account(url):
                            accounts.add(account)
    return {
        "entries": entries,
        "profiles": profiles,
        "accounts": accounts,
        "names": names,
        "teams": labels,
        "affiliations": affiliations,
        "ownership": ownership,
    }


def article_author(raw, url):
    soup = BeautifulSoup(raw, "html.parser")

    def author_link(value):
        return canonical_url(urljoin(url, value)) if isinstance(value, str) and value.strip() else ""

    for entry in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(entry.string or "")
        except ValueError:
            continue
        rows = data if isinstance(data, list) else as_dict(data).get("@graph", [data])
        for item in items(rows):
            author = as_dict(item).get("author")
            authors = author if isinstance(author, list) else [author]
            if len(authors) == 1 and authors[0]:
                author = authors[0]
                if isinstance(author, str):
                    return author, ""
                if isinstance(author, dict):
                    return str(author.get("name") or ""), author_link(author.get("url"))
    metadata = soup.find_all("meta", attrs={"name": re.compile(r"^(?:author|citation_author)$", re.I)})
    names = {str(meta.get("content") or "").strip() for meta in metadata} - {""}
    link = soup.select_one('article a[rel="author"], main a[rel="author"]')
    return (
        next(iter(names)) if len(names) == 1 else link.get_text(" ", strip=True) if link else "",
        author_link(link.get("href")) if link else "",
    )


def source_relation(identities, url, *, publisher="", author="", author_url="", text="", preliminary=False):
    page = canonical_url(url)
    actor_url = canonical_url(author_url)
    platform = PROJECT_SITES.get(urlsplit(url).hostname)
    namespace = platform_account(url)
    author_account = platform_account(actor_url)
    if page and (page in identities["entries"] or page in identities["profiles"]):
        return "first_party", "页面是档案已核验的学者、团队或项目维护者入口"
    if (actor_url and actor_url in identities["profiles"]) or author_account in identities["accounts"]:
        return "first_party", "作者资料链接指向已核验入口或官方账号"
    if namespace in identities["accounts"]:
        return "first_party", "页面由该平台已核验的官方账号或项目所有者发布"
    if not author and not preliminary and (byline := BYLINE.search(text[:1000])):
        author = (byline[1] or byline[2]).strip()
    author_name = normalized(author or publisher)
    team_names = {normalized(value) for value in identities["teams"]}
    affiliations = {normalized(value) for value in identities["affiliations"]}
    if not author and author_name in identities["ownership"]:
        if any(contains(text[:1200], value) for value in identities["affiliations"]) and any(
            qualified_project_in(text[:1200], name) for name in identities["ownership"][author_name]
        ):
            return "first_party", "发布方与项目所有者同名，并有完整项目标识和机构上下文"
        return "uncertain", "发布方与归档中的项目所有者同名，缺少项目归属上下文"
    if author_name in identities["names"] or author_name in team_names:
        # Match the byline or attributed publisher, plus independent identity context on this page.
        contexts = identities["affiliations"] if author_name in team_names else identities["teams"]
        same_host = any(urlsplit(entry).hostname == urlsplit(url).hostname for entry in identities["entries"])
        if any(contains(text[:1200], value) for value in contexts) or (
            same_host and author_name in team_names
        ):
            return "first_party", "署名与目标身份匹配，并有团队、机构或已核验入口的上下文"
        return "uncertain", "署名与已知身份同名，缺少身份关联证据"
    if namespace or (platform and author_account and author_account[0] == platform):
        _, account = namespace or author_account
        return "third_party", f"页面发布账号 {account} 与该平台的已核验官方账号不同"
    if platform:
        return "uncertain", "公共平台页面缺少可归属的发布账号"
    if author_name and author_name not in affiliations | {"unknown", "anonymous", "admin", "editorial team"}:
        if not preliminary or actor_url or publisher:
            return "third_party", "页面署名或发布方元数据标明独立发布主体"
    return "uncertain", "网页缺少足以确认发布主体及其关系的信息"


def industry_projects(cases, configured):
    projects = [
        c
        for c in cases
        if c.verification_status == "verified"
        and c.impact_type in {"SCHOLAR_PROJECT", "LAB_PROJECT"}
        and c.related_project_ids
        and (c.source_type != "hf_project" or c.details.get("release_kind") != "derivative_or_unconfirmed")
    ]
    projects.sort(
        key=lambda c: (
            c.details.get("ownership_basis") == "official_project_link",
            c.source_type == "github_project",
            c.metrics.get("stars") or c.metrics.get("downloads") or 0,
        ),
        reverse=True,
    )
    groups = {}
    for case in projects:
        parts = urlsplit(case.source_url)
        qualified = slug(case.title) or slug("/".join(parts.path.strip("/").split("/")[:2]))
        if not qualified:
            continue
        owner, name = qualified.split("/", 1)
        family = re.split(r"[-_](?:v?\d|r-\d)", name, maxsplit=1, flags=re.I)[0]
        key = (owner.casefold(), normalized(family))
        group = groups.setdefault(
            key,
            {
                "name": qualified,
                "related": case.related_project_ids[0],
                "owner": owner,
                "qualified": [],
                "aliases": [],
                "members": [],
            },
        )
        aliases = [
            name,
            family,
            *([case.title] if not slug(case.title) else []),
            *(
                value
                for lookup in [case.title, *case.related_project_ids]
                for value in configured.get(lookup, [])
            ),
        ]
        # Single dictionary words are weak identifiers. Require a compound, a technical token, or an explicit qualified name.
        aliases = [
            alias.strip()
            for alias in aliases
            if alias.strip()
            and (
                len(normalized(alias).replace(" ", "")) >= 5
                and re.search(r"[a-z][A-Z]|[A-Za-z]\d|\d[A-Za-z]|[-_ ]|[A-Z]{4,}", alias)
                and normalized(alias)
                not in {"artificial intelligence", "language model", "open source", "large language model"}
            )
        ]
        group["qualified"].append(qualified)
        group["aliases"].extend(aliases)
        group["members"].append((qualified, case.related_project_ids))
    occurrences = Counter(
        alias for group in groups.values() for alias in {normalized(name) for name in group["aliases"]}
    )
    for group in groups.values():
        group["aliases"] = list(
            dict.fromkeys(name for name in group["aliases"] if occurrences[normalized(name)] == 1)
        )
    # Allocate the earliest project slots across distinct owners before sampling another project from one owner.
    first = {}
    for group in groups.values():
        first.setdefault(group["owner"].casefold(), group)
    return [*first.values(), *(group for group in groups.values() if group not in first.values())]


def industry_anchors(profile, projects):
    def clean(name):
        return re.sub(r'["\r\n]+', " ", name).strip()

    scholar = profile.aliases[0] if profile.aliases else profile.name
    institution = profile.affiliations[0] if profile.affiliations else ""
    anchors = [
        {
            "name": scholar,
            "kind": "scholar",
            "related": institution,
            "query": f'"{clean(scholar)}" '
            + (f'"{clean(institution)}" ' if institution else "")
            + "industry OR company OR collaboration",
            "purpose": "industry_collaboration",
        }
    ]
    teams = {}
    for team in profile.teams:
        if team["verification_status"] == "verified":
            aliases = re.findall(r"\(([A-Z][A-Z0-9-]{3,})\)", team["name"])
            name = next(iter(aliases), team["name"])
            teams.setdefault(normalized(name), (name, team["homepage"]))
    for account in profile.verified_accounts:
        if account.get("relation") == "team" and account.get("organization"):
            name = account["account"]
            teams.setdefault(normalized(name), (name, account["url"]))
    anchors.extend(
        {
            "name": name,
            "kind": "team",
            "related": url,
            "query": f'"{clean(name)}" '
            + (f'"{clean(institution)}" ' if institution else "")
            + "(industrial application OR industry collaboration)",
            "purpose": "team_industry",
        }
        for name, url in teams.values()
    )
    for project in projects:
        names = list(dict.fromkeys([project["name"], *project["aliases"][:1], *project["qualified"][:2]]))
        subject = " OR ".join(f'"{clean(name)}"' for name in names)
        for intent, terms in PROJECT_SEARCH.items():
            anchors.append(
                {
                    "name": project["name"],
                    "kind": "project",
                    "related": project["related"],
                    "query": f"({subject}) ({terms})",
                    "purpose": intent,
                    "aliases": names,
                }
            )
    return list({row["query"].casefold(): row for row in anchors}.values())


def project_alias_in(text, alias):
    # A short name in another owner's qualified ID is not a standalone mention.
    return bool(re.search(r"(?<![\w/-])" + re.escape(alias) + r"(?![\w/-])", text, re.I))


def qualified_project_in(text, name):
    return bool(re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text, re.I))


def project_matches(body, projects):
    return [
        project
        for project in projects
        if any(qualified_project_in(body, name) for name in project["qualified"])
        or any(project_alias_in(body, name) for name in project["aliases"])
    ]


def project_evidence(quote, body, projects):
    matched = []
    for project in projects:
        exact = [
            key for name, keys in project["members"] if qualified_project_in(quote, name) for key in keys
        ]
        if exact:
            matched.extend(exact)
        elif any(project_alias_in(quote, alias) for alias in project["aliases"]) and (
            any(qualified_project_in(body, name) for name in project["qualified"])
            or contains(quote, project["owner"])
        ):
            matched.append(project["related"])
    return list(dict.fromkeys(matched))


def followup_anchors(leads, attempted, limit):
    directions = (
        ("deployment", r"\bproduction\b|\bdeploy\w*\b|生产部署"),
        ("product integration", r"\bintegrat\w*\b|\bplugins?\b|产品集成"),
        ("implementation case study", r"\badopt\w*\b|\bimplements?\b|应用案例"),
    )
    additions = {}
    used = {row["query"].casefold() for row in attempted}
    for url in select_web_pages(leads, len(leads)):
        row = leads[url]
        text = row["lead"].get("title", "") + " " + row["lead"].get("description", "")
        purpose = next((term for term, pattern in directions if re.search(pattern, text, re.I)), "")
        if not purpose:
            continue
        for anchor in row["anchors"]:
            short = anchor["name"].split("/")[-1].strip()
            if anchor["kind"] == "scholar" or not (
                qualified_project_in(text, anchor["name"])
                or any(project_alias_in(text, alias) for alias in anchor.get("aliases", [short]))
            ):
                continue
            query = f'"{anchor["name"]}" "{purpose}"'
            if query.casefold() in used or anchor["name"] in additions:
                continue
            additions[anchor["name"]] = {
                **anchor,
                "query": query,
                "purpose": "followup_" + purpose.replace(" ", "_"),
                "lead_url": url,
            }
            if len(additions) >= limit:
                return list(additions.values())
    return list(additions.values())


def select_web_pages(leads, limit):
    selected, covered, domains, sources, intents = [], set(), Counter(), set(), set()
    remaining = dict(leads)
    signals = {}
    for url, row in remaining.items():
        copy = row["lead"].get("title", "") + " " + row["lead"].get("description", "")
        host = (urlsplit(url).hostname or "").removeprefix("www.")
        matching = [
            anchor
            for anchor in row["anchors"]
            if qualified_project_in(copy, anchor["name"])
            or any(
                project_alias_in(copy, name)
                for name in anchor.get("aliases", [anchor["name"].split("/")[-1]])
            )
        ]
        projects = {anchor["related"] for anchor in matching if anchor["kind"] == "project"}
        source = (
            host
            if host in {"github.com", "huggingface.co"}
            else "community"
            if re.search(r"\b(?:forum|discussion|community|reddit)\b", url, re.I)
            else "technical_blog"
            if re.search(r"\b(?:blog|tutorial|guide|medium)\b", url + " " + copy, re.I)
            else "vendor"
            if re.search(r"\b(?:customers?|case.study|production|product)\b", url + " " + copy, re.I)
            else "other"
        )
        purposes = {anchor.get("purpose") for anchor in matching} - {None}
        concrete_lead = bool(
            re.search(
                r"\b(?:we|i) (?:used|use|integrated|evaluated|tested|benchmarked|reproduced|"
                r"deployed|implemented)\b|\b(?:now supports|added support for)\b|已接入|我们使用|我们复现",
                copy,
                re.I,
            )
        )
        signals[url] = projects, source, purposes, host, len(matching), concrete_lead
    first_party_limit = min(2, max(1, limit // 5))
    first_party_count = 0
    while remaining and len(selected) < limit:

        def rank(url):
            row = remaining[url]
            projects, source, purposes, host, matches, concrete_lead = signals[url]
            return (
                SOURCE_PRIORITY[row.get("source_relation", "uncertain")],
                row.get("company_priority", 0),
                bool(projects - covered),
                bool(matches and concrete_lead),
                bool(matches),
                source not in sources,
                bool(purposes - intents),
                -domains[host],
                row["lead"].get("score") or 0,
                -row["rank"],
                matches,
            )

        url = max(remaining, key=rank)
        row = remaining.pop(url)
        if row.get("source_relation") == "first_party":
            if first_party_count >= first_party_limit:
                break
            first_party_count += 1
        selected.append(url)
        projects, source, purposes, host, *_ = signals[url]
        covered.update(projects)
        sources.add(source)
        intents.update(purposes)
        domains[host] += 1
    return selected


def community_publisher(url, metadata):
    if account := platform_account(url):
        return account[1]
    if urlsplit(url).hostname in PROJECT_SITES:
        return ""
    return metadata


def classify_web(ctx, url, body, context):
    if not ctx.settings.llm_enabled or not ctx.config.llm_budget:
        return {}, "", "model_unavailable"
    payload = {
        "source_type": "scholar_web",
        "allowed": sorted(WEB_TYPES),
        "documents": [{"id": "article", "text": body}],
        **context,
    }
    parsed = valid_type = False
    for attempt in range(2):
        before = ctx.model.calls
        response = ctx.model.ask("scholar_industry", payload)
        reply = as_dict(response)
        if not isinstance(response, dict):
            if response is None and ctx.model.calls == before:
                return {}, "", "model_cache_miss" if ctx.web.cache_only else "model_unavailable"
            return (
                {},
                "",
                getattr(ctx.model, "last_outcome", "invalid_json") if response is None else "invalid_json",
            )
        if not parsed:
            ctx.count("model_json_parsed")
            parsed = True
        category = reply.get("impact_type")
        if (
            not isinstance(category, str)
            or category not in WEB_TYPES
            or (attempt and category != payload["repair"]["impact_type"])
        ):
            return {}, "", "invalid_impact_type"
        if not valid_type:
            ctx.count("pages_valid_impact_type")
            valid_type = True
        if reply.get("document_id") != "article":
            return {}, "", "invalid_document_id"
        quote = reply.get("evidence_text")
        if not isinstance(quote, str) or len(quote.strip()) < 12:
            return {}, "", "quote_too_short"
        matched = exact_excerpt(quote, payload["documents"][0]["text"])
        if matched:
            if attempt:
                ctx.count("quote_repairs_succeeded")
            return reply, matched, None
        if attempt or ctx.web.cache_only:
            return {}, "", "quote_not_found"
        ctx.web.store.event(
            "scholar_web_validation", {"url": url, "stage": "quote_repair", "reason": "quote_not_found"}
        )
        ctx.count("quote_repairs_attempted")
        names = [
            *context.get("projects", []),
            *context.get("teams", []),
            *context.get("aliases", []),
            *(alias for aliases in context.get("project_aliases", {}).values() for alias in aliases),
        ]
        matches = [
            match.start() for name in names if name and (match := re.search(re.escape(name), body, re.I))
        ]
        start = max(0, min(matches) - 450) if matches else 0
        payload = {
            **payload,
            "documents": [{"id": "article", "text": body[start : start + 3000]}],
            "repair": {
                "impact_type": reply["impact_type"],
                "instruction": "Copy one contiguous, verbatim passage from article. Preserve the original wording.",
            },
        }
    return {}, "", "quote_not_found"


def industry(ctx, cases):
    profile = ctx.profile
    search = provider(
        ctx.web,
        ctx.settings,
        search_cache_days=ctx.config.search_cache_days,
        page_cache_days=ctx.config.page_cache_days,
    )
    if not search.available:
        ctx.stats["skipped"] = True
        ctx.error("", "missing_TAVILY_API_KEY")
        return []
    projects = industry_projects(cases, ctx.config.project_aliases)
    anchors = industry_anchors(profile, projects)
    companies = affiliated_companies(ctx, cases)
    company_queries = company_anchors(companies)
    ctx.stats["affiliated_companies"] = companies
    teams = list(
        dict.fromkeys(
            [*verified_team_names(profile), *(row["name"] for row in anchors if row["kind"] == "team")]
        )
    )
    identities = source_identities(profile, cases)
    verified_web = {
        (canonical_url(c.source_url), c.impact_type): c
        for c in cases
        if c.category == "industry" and c.verification_status == "verified"
    }
    leads = {}
    attempted = []

    def query_anchor(anchor, phase):
        query = anchor["query"]
        response = search.search(query, ctx.config.web_results)
        attempted.append(
            {**anchor, "round": phase, "status": response.status, "results": len(response.results)}
        )
        ctx.count("tavily_queries")
        if response.status not in {"SUCCESS", "EMPTY"}:
            ctx.error(
                "",
                response.failure_detail.get("error", response.status),
                stage="tavily_search",
                anchor=anchor["name"],
            )
        if response.status in {"AUTH_REQUIRED", "RATE_LIMITED", "ACCESS_DENIED"}:
            return False
        for rank, item in enumerate(response.results):
            url = item["url"]
            parts = urlsplit(url)
            if anchor["kind"] == "company" and project_listing(url, item["title"]):
                continue
            if parts.hostname == "github.com" and parts.query == "tab=readme-ov-file":
                url = parts._replace(query="").geturl()
                item = {**item, "url": url}
            row = leads.setdefault(url, {"lead": item, "rank": rank, "queries": [], "anchors": []})
            row["rank"] = min(rank, row["rank"])
            for key in ("publisher", "author", "author_url"):
                if item.get(key) and not row["lead"].get(key):
                    row["lead"][key] = item[key]
            row["queries"].append(query)
            row["anchors"].append(anchor)
            lead = row["lead"]
            row["source_relation"], row["relation_reason"] = source_relation(
                identities,
                url,
                publisher=lead.get("publisher", ""),
                author=lead.get("author", ""),
                author_url=lead.get("author_url", ""),
                text=lead["title"] + "\n" + lead.get("description", ""),
                preliminary=True,
            )
            if any(a["kind"] == "company" for a in row["anchors"]):
                row["company_priority"] = company_source_priority(url, lead, companies)
                if any(
                    company_source(
                        company,
                        url,
                        lead.get("publisher", ""),
                        lead["title"] + " " + lead.get("description", ""),
                    )
                    for company in companies
                ):
                    row["source_relation"], row["relation_reason"] = "first_party", "由关联企业发布"
        return True

    targeted = [anchor for anchor in anchors if anchor["kind"] == "project"]
    supplemental = [anchor for anchor in anchors if anchor["kind"] != "project"]
    total_budget = ctx.config.web_queries
    company_budget = min(len(company_queries), min(4, max(1, total_budget // 2))) if company_queries else 0
    total = total_budget - company_budget
    supplement_count = min(2, max(0, total - min(3, len(targeted)))) if targeted else total
    extra = (
        min(ctx.config.web_followup_queries, (total - supplement_count) % len(PROJECT_SEARCH))
        if targeted
        else 0
    )
    project_budget = max(0, total - supplement_count - extra)
    # Under tight budgets, keep some coverage for later projects by interleaving the unallocated queries.
    complete = project_budget // len(PROJECT_SEARCH) * len(PROJECT_SEARCH)
    remainder = targeted[complete:]
    interleaved = [
        anchor for purpose in PROJECT_SEARCH for anchor in remainder if anchor["purpose"] == purpose
    ]
    targeted = targeted[:complete] + interleaved
    first_round = (
        company_queries[:company_budget] + targeted[:project_budget] + supplemental[:supplement_count]
    )
    available = all(query_anchor(anchor, 1) for anchor in first_round)
    if available:
        budget = min(ctx.config.web_followup_queries, ctx.config.web_queries - len(attempted))
        followups = followup_anchors(leads, attempted, budget) if budget and leads else []
        for anchor in (
            followups
            + targeted[project_budget:]
            + supplemental[supplement_count:]
            + company_queries[company_budget:]
        ):
            if len(attempted) >= ctx.config.web_queries or not query_anchor(
                anchor, 2 if "lead_url" in anchor else 1
            ):
                break
    ctx.stats["web_query_plan"] = attempted
    covered_anchors = {row["name"] for row in attempted if row["status"] in {"SUCCESS", "EMPTY", "PARTIAL"}}
    ctx.stats["web_uncovered_anchors"] = list(
        dict.fromkeys(row["name"] for row in anchors + company_queries if row["name"] not in covered_anchors)
    )
    ordered = select_web_pages(leads, ctx.config.web_pages)
    selected = set(ordered)
    source_counts = Counter(row["source_relation"] for row in leads.values())
    examined_counts = dict.fromkeys(SOURCE_PRIORITY, 0)
    ctx.stats.update(
        web_candidate_source_relations={key: source_counts[key] for key in SOURCE_PRIORITY},
        web_examined_source_relations=examined_counts,
        web_candidate_sources=[
            {
                "url": url,
                "title": row["lead"]["title"],
                "source_relation": row["source_relation"],
                "relation_reason": row["relation_reason"],
                "selected": url in selected,
            }
            for url, row in leads.items()
        ],
    )
    extracted = search.extract(ordered, reuse_pages=True)
    ctx.stats.update(
        web_candidates=len(leads),
        pages_examined=len(ordered),
        provider_extracted=len(extracted.pages),
        provider_page_cache_hits=extracted.cache_hits,
    )
    for url, reason in extracted.errors.items():
        ctx.error(url, "tavily_extract_failed", stage="tavily_extract", cause=reason)
    results = []
    for url in ordered:
        lead = leads[url]
        page = extracted.pages.get(url)
        used_extract = bool(page and len(page.text.strip()) >= 100)
        if used_extract:
            evidence, title, publisher, published, body = (
                page.snapshot,
                page.title,
                page.publisher,
                page.published_at,
                page.text[:8000],
            )
            author, author_url = page.author, page.author_url
        else:
            before = len(ctx.errors)
            evidence = ctx.snapshot(url, "public web article", cache_days=ctx.config.page_cache_days)
            title, publisher, published, _, body = (
                article(evidence[0].data) if evidence else ("", "", None, None, "")
            )
            author, author_url = article_author(evidence[0].data, evidence[0].url) if evidence else ("", "")
            if not evidence:
                del ctx.errors[before:]
                ctx.error(url, "direct_fetch_failed", stage="direct_fetch", cause=ctx.web.last_error)
        relevant = False
        failure = "body_too_short"
        candidates = []
        matched_companies = []
        if len(body) >= 100:
            ctx.count("pages_with_text")
            candidates = project_matches(body, projects)
            matched_companies = [
                company
                for company in companies
                if not project_listing(url, title or lead["lead"]["title"])
                and any(contains(body, alias) for alias in company["aliases"])
            ]
            identity_context = any(contains(body, name) for name in profile.affiliations)
            official_team = any(
                contains(body, t["name"]) for t in profile.teams if t["verification_status"] == "verified"
            )
            relevant = (
                official_team
                or bool(candidates or matched_companies)
                or (identity_context and any(contains(body, name) for name in [*profile.aliases, *teams]))
            )
            failure = "anchor_not_found"
        reply, quote = {}, ""
        source_url = canonical_url(evidence[0].url) if evidence else url
        relation, reason = source_relation(
            identities, source_url, publisher=publisher, author=author, author_url=author_url, text=body
        )
        if (
            relevant
            and used_extract
            and relation == "uncertain"
            and urlsplit(source_url).hostname not in PROJECT_SITES
        ):
            metadata = ctx.snapshot(source_url, "public web article", cache_days=ctx.config.page_cache_days)
            if metadata:
                _, site_publisher, metadata_date, _, metadata_body = article(metadata[0].data)
                site_author, site_author_url = article_author(metadata[0].data, metadata[0].url)
                publisher, author, author_url = (
                    site_publisher or publisher,
                    site_author or author,
                    site_author_url or author_url,
                )
                published = published or metadata_date
                relation, reason = source_relation(
                    identities,
                    source_url,
                    publisher=publisher,
                    author=author,
                    author_url=author_url,
                    text=metadata_body or body,
                )
        if any(company_source(company, source_url, publisher, body) for company in matched_companies):
            relation, reason = "first_party", "由关联企业发布"
        examined_counts[relation] += 1
        publishing_organization = publisher
        publisher = community_publisher(source_url, publisher or author)
        if relevant:
            ctx.count("pages_relevant")
            context = dict(
                scholar=profile.name,
                aliases=profile.aliases,
                affiliations=profile.affiliations,
                teams=teams,
                projects=[p["name"] for p in candidates],
                project_aliases={
                    p["name"]: list(dict.fromkeys(p["qualified"] + p["aliases"])) for p in candidates
                },
                publisher=publisher,
                author=author,
                source_relation=relation,
                relation_reason=reason,
            )
            if matched_companies:
                context["affiliated_companies"] = [
                    {k: company[k] for k in ("name", "aliases", "roles")} for company in matched_companies
                ]
            reply, quote, failure = classify_web(ctx, url, body, context)
        if failure and not (failure == "body_too_short" and not evidence):
            ctx.error(url, failure, stage="model_evidence" if relevant else "relevance" if body else "body")
        if quote:
            ctx.count("pages_classified")
            ctx.count("pages_quote_matched")
        impact = reply.get("impact_type", "MENTION_ONLY")
        if impact in COMMERCIAL_TYPES:
            publisher = publishing_organization
        named_team = any(
            contains(quote, team["name"])
            for team in profile.teams
            if team["verification_status"] == "verified"
        ) or (
            any(contains(quote, name) for name in teams)
            and (
                any(contains(body, name) for name in profile.affiliations)
                or any(
                    qualified_project_in(body, name)
                    for project in candidates
                    for name in project["qualified"]
                )
            )
        )
        linked_projects = project_evidence(quote, body, candidates)
        scoped_scholar = any(contains(quote, name) for name in profile.aliases) and (
            any(contains(body, name) for name in profile.affiliations)
            or any(contains(body, name) for name in teams)
        )
        company_mentions = [
            company
            for company in matched_companies
            if any(contains(quote, alias) for alias in company["aliases"])
        ]
        company = company_mentions[0] if len(company_mentions) == 1 and impact in COMMERCIAL_TYPES else None
        personal = bool(
            impact in COMMERCIAL_TYPES
            and scoped_scholar
            and any(
                re.search(
                    r"(?:^|[.;。]\s*)" + re.escape(name) + r"\s+(?:(?:personally|directly)\s+)?"
                    r"(?:led|directed|oversaw|co-developed|developed|partnered|collaborated|integrated|deployed)\b",
                    quote,
                    re.I,
                )
                or re.search(re.escape(name) + r"(?:本人|亲自)?(?:主导|领导|负责|联合研发|推动部署)", quote)
                for name in profile.aliases
            )
        )
        scope = "scholar_industry_impact" if personal else "affiliated_company_impact" if company else None
        application = None
        linked = linked_projects or named_team or scoped_scholar or company
        supported = bool(linked and impact in WEB_ACTIONS and re.search(WEB_ACTIONS[impact], quote, re.I))
        action_text = quote
        if supported:
            names = [
                *profile.aliases,
                *profile.affiliations,
                *teams,
                publisher,
                *(name for project in candidates for name in project["qualified"] + project["aliases"]),
            ]
            for name in sorted(set(filter(None, names)), key=len, reverse=True):
                action_text = re.sub(re.escape(name), "", action_text, flags=re.I)
        withdrawn = bool(linked and WITHDRAWN_USE.search(quote))
        evidence_failure = None
        if quote and impact in WEB_ACTIONS and not supported:
            evidence_failure = "action_not_supported" if linked else "anchor_not_found"
        if impact in COMMUNITY_TYPES and supported:
            if not publisher:
                evidence_failure = "publisher_not_supported"
            elif not (
                PUBLISHER_ACTION.search(action_text) or PROJECT_ACTION.search(action_text)
            ) or UNCONFIRMED_PRACTICE.search(action_text):
                evidence_failure = "action_not_supported"
            supported = not evidence_failure
        if impact in COMMERCIAL_TYPES:
            # The company must identify itself and describe a concrete action using the linked technology.
            supported = bool(
                supported
                and publisher
                and reply.get("publisher_type") == "company"
                and urlsplit(source_url).hostname not in PROJECT_SITES
                and OWN_ACTION.search(action_text)
                and EXPLICIT_USE.search(action_text)
                and not HYPOTHETICAL.search(action_text)
                and not re.search(
                    r"\b(?:may|intend|potentially)\b|计划|有望|尚未|未部署|可部署", action_text, re.I
                )
            )
            if company and not personal:
                application = company_application(
                    impact,
                    quote,
                    body,
                    publisher,
                    reply.get("application_actor"),
                    company,
                    source_url,
                    relation,
                )
                supported = bool(application)
                if application:
                    impact = application["impact_type"]
                    evidence_failure = None
            if company_mentions and not scope:
                supported = False
            if quote and not supported and not evidence_failure:
                evidence_failure = (
                    "publisher_not_supported"
                    if not publisher
                    or reply.get("publisher_type") != "company"
                    or urlsplit(source_url).hostname in PROJECT_SITES
                    else "action_not_supported"
                )
        disclosed = bool(application and application["basis"] == "company_disclosure")
        own_use = bool(quote and impact in WEB_ACTIONS and relation == "first_party" and not disclosed)
        if impact in WEB_ACTIONS and relation != "third_party" and not disclosed:
            supported = False
            if quote and not own_use:
                evidence_failure = "source_relation_uncertain"
        previous = verified_web.get((source_url, impact))
        reversal = bool(
            withdrawn
            and previous
            and publisher
            and normalized(publisher) == normalized(previous.publisher or "")
        )
        if evidence_failure and not (reversal or own_use):
            ctx.error(url, evidence_failure, stage="verification")
        status = (
            "rejected"
            if reversal or own_use or (impact == "MENTION_ONLY" and quote)
            else "verified"
            if supported and not withdrawn
            else "candidate"
        )
        if status == "verified":
            ctx.count("pages_verified")
            if scope:
                ctx.count(scope)
        if status == "rejected" and impact == "MENTION_ONLY" and not reversal:
            ctx.count("pages_mention_only")
        publisher_type = reply.get("publisher_type")
        explanation = WEB_EXPLANATIONS.get(impact, "")
        if application:
            explanation = {
                "company_disclosure": "招股或监管披露材料记载了在具体产品中的技术交付。",
                "signed_agreement": "双方已签署合作文件。",
                "third_party_report": {
                    "PRODUCTION_DEPLOYMENT": "公开报道记载了具体场景中的实际部署。",
                    "PRODUCT_INTEGRATION": "公开材料记载了已完成的产品集成。",
                }.get(impact, explanation),
            }[application["basis"]]
        results.append(
            ctx.case(
                None,
                "scholar_web",
                source_url,
                "tavily_scholar_search",
                category="industry",
                impact_type=impact,
                title=title or leads[url]["lead"]["title"],
                publisher=publisher or urlsplit(url).hostname,
                publisher_type=publisher_type
                if publisher_type in ("individual", "research_team", "company")
                else None,
                related_project_ids=linked_projects,
                evidence=evidence,
                evidence_url=source_url if evidence else None,
                evidence_text=quote,
                published_at=iso_date(published),
                verification_status=status,
                confidence="medium" if supported else "low",
                description=str(reply.get("summary") or "")[:500],
                impact_explanation="同一发布方公开说明已停止相关使用。"
                if reversal
                else "这是项目、团队或关联企业发布的第一方材料。"
                if own_use
                else (
                    f"关联企业「{company['name']}」的案例。{explanation}"
                    if company and not personal
                    else explanation
                )
                if status == "verified"
                else (
                    "文章提及相关对象，原文尚无具体行为证据。"
                    if status == "rejected"
                    else "已找到相关线索，现有材料尚不足以确认实际关联或应用。"
                ),
                details={
                    "queries": lead["queries"],
                    "search_anchors": lead["anchors"],
                    "search_metadata": lead["lead"],
                    "source_relation": relation,
                    "relation_reason": reason,
                    "search_source_relation": lead["source_relation"],
                    "author": author,
                    "author_url": author_url,
                    "industry_scope": scope,
                    "affiliated_company": company,
                    "application_actor": application["actor"]
                    if application and status == "verified"
                    else None,
                    "application_evidence_basis": application["basis"]
                    if application and status == "verified"
                    else None,
                    "validation_failure": evidence_failure or failure,
                    "explicit_counterevidence": reversal,
                    "body_source": "provider_extract" if used_extract else "direct_html",
                    "use_case": str(reply.get("use_case") or "")[:500],
                },
            )
        )
    return results
