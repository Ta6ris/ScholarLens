from collections import Counter
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from pydantic import ValidationError

from citationscope import ecosystem_impact, scholar_community as community, scholar_impact as impact
from citationscope.http import Web
from citationscope.llm import Model
from citationscope.models import Author, Paper, Scope, Settings
from citationscope.store import Store

HOME = "https://university.example/ada/"
TEAM = "https://lab.example/"
ORG = "ExampleLab"
SCOPE = Scope(
    scholar="Ada Example",
    scholar_zh="",
    institution="Example University",
    institution_zh="",
    homepage=HOME,
    orcid="0000-0001-2345-6789",
    from_year=2020,
    to_year=2026,
)
HOME_HTML = (
    f"<h1>Ada Example</h1><p>Example University</p><p>Head of the "
    f"<a href='{TEAM}'>Example Lab</a></p><p><a href='https://github.com/anotherada'>Related GitHub</a></p>"
    "<p>Personal profile <a href='https://github.com/ada-official'>GitHub</a></p>"
)


@pytest.fixture
def make_context(tmp_path, monkeypatch):
    monkeypatch.setattr("citationscope.http.time.sleep", lambda _: None)
    resources = []

    def create(handler, answer=None, **options):
        store = Store(tmp_path / "data", "scholar-test")
        calls = []

        def respond(request):
            calls.append(request)
            return handler(request)

        settings = Settings(_env_file=None, openai_api_key="mock", openai_model="mock", tavily_api_key="mock")
        config = impact.ScholarImpactConfig(**options)
        web = Web(store, config.http_budget, transport=httpx.MockTransport(respond))
        model = SimpleNamespace(calls=0, ask=lambda _, data: answer(data) if answer else None)
        ctx = impact.ScholarCollector(web, model, settings, config)
        ctx.profile = impact.ScholarProfile(
            scholar_id="S-test",
            name=SCOPE.scholar,
            aliases=[SCOPE.scholar],
            affiliations=[SCOPE.institution],
            homepage=HOME,
        )
        resources.append((web, store))
        return ctx, calls

    yield create
    for web, store in resources:
        web.client.close()
        store.close()


def read_identity(req):
    if str(req.url) == HOME:
        return httpx.Response(200, text=HOME_HTML)
    if str(req.url) == TEAM:
        return httpx.Response(200, text="<h1>Example Lab</h1><script src='js/data.js'></script>")
    if req.url.path == "/js/data.js":
        return httpx.Response(
            200,
            text='window.Site = {\n  lab: {\n    github: "https://github.com/ExampleLab",\n'
            '    links: [{ href: "https://huggingface.co/ExampleLab" }],\n  },\n'
            '  papers: [\n    {url: "https://github.com/WrongOrg"}\n  ],\n'
            '  repos: [\n    {name: "Core", url: "https://github.com/ExampleLab/Core"},\n  ],\n}',
        )
    return httpx.Response(404)


def test_official_identity_and_static_team_directory(make_context):
    ctx, _ = make_context(read_identity)
    profile, _, pages = impact.profile_for(ctx, SCOPE, {}, ctx.config)
    direct = impact.discover_accounts(profile, pages)
    assert (profile.name, profile.homepage, profile.aliases) == ("Ada Example", HOME, ["Ada Example"])
    assert profile.affiliations == ["Example University"]
    assert profile.academic_ids["orcid"] == SCOPE.orcid
    assert {(a["platform"], a["account"]) for a in profile.verified_accounts} == {
        ("github", "ada-official"),
        ("github", ORG),
        ("huggingface", ORG),
    }
    assert [a["account"] for a in profile.account_candidates] == ["anotherada"]
    assert profile.teams[0]["verification_status"] == "verified"
    assert list(direct) == [("github", "examplelab/core")]

    wrong, _ = make_context(lambda _: httpx.Response(200, text="<h1>Ada Example</h1><p>Other University</p>"))
    # Use a different URL so the previously archived correct page does not mask the fixture.
    result, _, pages = impact.profile_for(
        wrong, SCOPE.model_copy(update={"homepage": "https://different.example/"}), {}, wrong.config
    )
    assert not pages and not result.identity_evidence


def test_project_and_fork_and_hf_identity_are_separate(make_context):
    def respond(req):
        if req.url.host in {"university.example", "lab.example"}:
            return read_identity(req)
        path = req.url.path
        if path == "/orgs/ExampleLab/repos":
            return httpx.Response(
                200, json=[{"full_name": "ExampleLab/Core"}, {"full_name": "WrongOrg/Other"}]
            )
        if path == "/users/ada-official/repos":
            return httpx.Response(200, json=[{"full_name": "ada-official/Unattributed"}])
        if path in {"/repos/ExampleLab/Core", "/repos/ada-official/Unattributed"}:
            return httpx.Response(
                200,
                json={
                    "full_name": path.removeprefix("/repos/"),
                    "fork": False,
                    "owner": {"type": "Organization"},
                    "stargazers_count": 7,
                },
            )
        if path == "/repos/ExampleLab/Core/forks":
            return httpx.Response(200, json=[{"full_name": "outside/Core"}])
        if path == "/repos/outside/Core":
            return httpx.Response(
                200,
                json={"full_name": "outside/Core", "fork": True, "parent": {"full_name": "ExampleLab/Core"}},
            )
        if path.endswith("/issues"):
            return httpx.Response(200, json=[])
        if path == "/api/models":
            return httpx.Response(
                200,
                json=[{"id": "ExampleLab/Base", "downloads": 6}]
                if "author" in req.url.params
                else [{"id": "other/Base-Adapter", "downloads": 2}, {"id": "ExampleLab/Base"}],
            )
        if path == "/api/models/ExampleLab/Base":
            return httpx.Response(200, json={"id": "ExampleLab/Base"})
        if path.endswith("/Base/README.md") or path == "/ExampleLab/Base/raw/main/README.md":
            return httpx.Response(200, text="Official model instructions for the project.")
        if path == "/other/Base-Adapter/raw/main/README.md":
            return httpx.Response(
                200, text="---\nbase_model: ExampleLab/Base\nbase_model_relation: adapter\n---\n"
            )
        return httpx.Response(404)

    ctx, _ = make_context(respond)
    profile, _, pages = impact.profile_for(ctx, SCOPE, {}, ctx.config)
    cases = impact.opensource(ctx, impact.discover_accounts(profile, pages))
    assert len([c for c in cases if c.title == "ExampleLab/Core"]) == 1
    by_title = {c.title: c for c in cases}
    assert by_title["ExampleLab/Core"].impact_type == "LAB_PROJECT"
    assert by_title["ada-official/Unattributed"].impact_type == "UNKNOWN_OWNERSHIP"
    assert by_title["outside/Core"].impact_type == "DIRECT_FORK"
    assert by_title["ExampleLab/Base"].impact_type == "LAB_PROJECT"
    assert by_title["other/Base-Adapter"].impact_type == "MODEL_DERIVATIVE"
    assert by_title["other/Base-Adapter"].details["original_impact_type"] == "ADAPTER"
    assert not any(c.title.startswith("WrongOrg/") for c in cases)
    for case in cases:
        if case.verification_status == "verified":
            assert (
                hashlib.sha256((ctx.web.store.directory / case.evidence_snapshot).read_bytes()).hexdigest()
                == case.evidence_sha256
            )
    assert "target_work" not in by_title["ExampleLab/Core"].model_dump()


def paper(name, number, author=None):
    return Paper(
        title=name, year=2024, doi=f"10.9999/{number}", cited_by_count=number, authors=author or []
    ).model_dump(mode="json")


def test_academic_cross_work_dedup_and_unresolved_author(make_context, tmp_path):
    ctx, _ = make_context(lambda _: httpx.Response(404), academic_citations_per_work=0)
    archive = tmp_path / "existing"
    archive.mkdir()
    source = Store(tmp_path / "source", "run")
    work_a, work_b = paper("Target A", 1), paper("Target B", 2)
    source.put(
        "scholar_publications",
        {
            "scholar_id": ctx.profile.scholar_id,
            "source": HOME,
            "complete": True,
            "papers": [work_a, work_b, work_b],
        },
    )
    common = Author(
        name="Sam Researcher", openalex_id="https://openalex.org/A100", affiliations=["Other University"]
    )
    namesake = Author(name="Sam Researcher", openalex_id="https://openalex.org/A200")
    unresolved = Author(name="Sam Researcher")
    c1 = paper("Citing A", 3, [common, namesake, unresolved])
    c2 = c1
    edges = [
        {
            "evidence_id": evidence_id,
            "target": target,
            "citing": citing,
            "relations": ["https://api.openalex.org/works?filter=cites:W3"],
        }
        for evidence_id, target, citing in [("A", work_a, c1), ("B", work_b, c2), ("A", work_a, c1)]
    ]
    (archive / "evidence.json").write_text(json.dumps(edges), encoding="utf-8")
    _, team_path = ctx.web.store.blob(b"Partner Lab publishes the citing research.")
    source.put(
        "research_profiles",
        {
            "teams": [
                {
                    "evidence_id": key,
                    "status": "VERIFIED",
                    "team_id": "T1",
                    "name": "Partner Lab",
                    "source": "https://partner.example/",
                    "raw": "Partner Lab publishes the citing research.",
                    "snapshot": team_path.as_posix(),
                    "outputs": [title],
                }
                for key, title in (("A", "Citing A"), ("B", "Citing A"))
            ]
        },
    )
    try:
        rows = community.academic(ctx, source, archive, SCOPE, [])
    finally:
        source.close()
    counts = Counter(c.impact_type for c in rows)
    assert counts["RECURRING_AUTHOR"] == 2 and counts["CITING_AUTHOR"] == 1
    assert counts["RECURRING_TEAM"] == 1
    assert len([c for c in rows if c.verification_status == "candidate"]) == 1
    assert ctx.stats["works_analyzed"] == 2 and ctx.stats["citation_relations"] == 2
    assert ctx.stats["works_with_citations"] == 2
    assert ctx.stats["citing_edges"] == 2 and ctx.stats["unique_citing_works"] == 1
    assert ctx.stats["distinct_citing_authors"] == 2 and ctx.stats["distinct_citing_teams"] == 1
    recurring = next(c for c in rows if c.impact_type == "RECURRING_AUTHOR")
    assert recurring.metrics["distinct_works_cited"] == 2 and recurring.metrics["total_citations"] == 1
    assert "采用" not in recurring.impact_explanation


def test_bibliography_partial_does_not_use_fixed_representatives(make_context, tmp_path):
    ctx, _ = make_context(lambda _: httpx.Response(404), academic_citations_per_work=0)
    folder = tmp_path / "run"
    folder.mkdir()
    (folder / "representatives.json").write_text(json.dumps([{"paper": paper("Frozen example", 1)}]))
    source = Store(tmp_path / "disk", "original")
    try:
        assert community.academic(ctx, source, folder, SCOPE, []) == []
    finally:
        source.close()
    assert ctx.stats["publication_list_total"] is None
    assert not ctx.stats["bibliography_complete_for_scope"]
    assert "bibliography_unavailable" in {row["reason"] for row in ctx.errors}


def openalex_row(number, *, refs=(), author="A99"):
    return {
        "id": f"https://openalex.org/W{number}",
        "title": f"Paper {number}",
        "publication_year": 2024,
        "doi": f"https://doi.org/10.9999/{number}",
        "cited_by_count": 1,
        "referenced_works": [f"https://openalex.org/W{ref}" for ref in refs],
        "authorships": [
            {"author": {"id": f"https://openalex.org/{author}", "display_name": "Example Author"}}
        ],
    }


def test_openalex_bibliography_pagination(make_context, tmp_path):
    def respond(req):
        page = int(req.url.params["page"])
        rows = [openalex_row(n) for n in (range(1, 51) if page == 1 else [51])]
        if page == 2:
            rows.append(openalex_row(52, author="A100"))
        return httpx.Response(200, json={"meta": {"count": 80}, "results": rows})

    ctx, calls = make_context(respond)
    ctx.profile.academic_ids["openalex_id"] = "A99"
    works = community.bibliography(ctx, ctx.web.store, tmp_path, SCOPE, [])
    assert [r.url.params["page"] for r in calls] == ["1", "2"]
    assert len(works) == 51
    funnel = ctx.stats["bibliography_funnel"]
    assert (funnel["index_reported_total"], funnel["index_records_fetched"], funnel["identity_matched"]) == (
        80,
        52,
        51,
    )


def test_openalex_online_cache_empty_failure_and_budget(make_context, tmp_path):
    def respond(req):
        value = req.url.params["filter"]
        if value == "cites:W3":
            return httpx.Response(403)
        rows = [openalex_row(10, refs=(1,))] if value == "cites:W1" else []
        return httpx.Response(200, json={"results": rows})

    ctx, calls = make_context(respond, http_budget=3)
    works = [community.open_alex_paper(openalex_row(n)) for n in range(1, 5)]
    edges = community.cited_edges(ctx, ctx.web.store, tmp_path, SCOPE, works)
    assert len(edges) == 1 and len(calls) == 3
    assert [r["status"] for r in ctx.stats["citation_queries"]] == [
        "cache_miss_fetch_success",
        "cache_miss_fetch_empty",
        "fetch_error",
        "fetch_skipped_budget",
    ]
    ctx.stats.clear()
    ctx.web.cache_only = True
    edges = community.cited_edges(ctx, ctx.web.store, tmp_path, SCOPE, works)
    assert len(edges) == 1 and len(calls) == 3
    assert [r["status"] for r in ctx.stats["citation_queries"]] == [
        "cache_hit",
        "cache_hit",
        "fetch_disabled",
        "fetch_disabled",
    ]
    assert ctx.stats["citation_queries"][1]["returned"] == 0
    assert "returned" not in ctx.stats["citation_queries"][2]


@pytest.mark.parametrize(
    "status,headers,delay",
    [
        (429, {"Retry-After": "30"}, 30),
        (403, {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1045"}, 45),
    ],
)
def test_github_cooldown_dedup_and_resume(make_context, monkeypatch, status, headers, delay):
    now = [1000]
    monkeypatch.setattr("citationscope.http.time.time", lambda: now[0])
    rate_limited = [True]

    def respond(req):
        if req.url.host == "huggingface.co":
            return httpx.Response(200, json=[])
        if req.url.path == "/orgs/one/repos" and req.url.params.get("page") is None:
            return httpx.Response(200, json=[{"full_name": "one/main"}])
        if rate_limited[0]:
            return httpx.Response(status, headers=headers)
        return httpx.Response(200, json=[])

    ctx, calls = make_context(respond, github_repo_limit=3, github_repo_page_size=1)
    gh = {"platform": "github", "organization": True, "account": "one"}
    ctx.profile.verified_accounts = [
        gh,
        gh | {"account": "two"},
        gh | {"platform": "huggingface", "account": "hf"},
    ]
    checkpoint = {"accounts": {}}
    assert ("github", "one/main") in impact.project_candidates(ctx, {}, checkpoint)
    assert [r.url.host for r in calls] == ["api.github.com", "api.github.com", "huggingface.co"]
    assert len([r for r in ctx.errors if r["reason"] == "source_cooldown"]) <= 1
    assert checkpoint["accounts"]["one"]["retry_at"] == 1000 + delay
    assert list(checkpoint["accounts"]["one"]["pages"]) == ["1"]
    now[0] += delay + 1
    rate_limited[0] = False
    impact.project_candidates(ctx, {}, checkpoint)
    assert len(calls) == 5
    assert [r.url.params.get("page") for r in calls[3:]] == ["2", None]
    assert all(row["status"] == "complete" for row in checkpoint["accounts"].values())


def test_tavily_verified_team_project_anchors_and_diverse_pages(archive_run):
    _, record, _ = archive_run
    profile = impact.ScholarProfile(
        scholar_id="S-test",
        name="Kai Yu",
        affiliations=["Shanghai Jiao Tong University"],
        teams=[
            {
                "name": "Language (X-LANCE) Lab",
                "homepage": "https://x-lance.example",
                "verification_status": "verified",
            }
        ],
        verified_accounts=[
            {
                "account": "OpenDFM",
                "organization": True,
                "relation": "team",
                "url": "https://github.com/OpenDFM",
            }
        ],
    )
    cases = [
        record(
            name,
            "open_source",
            "github_project",
            title=name,
            impact_type="LAB_PROJECT",
            related_project_ids=[name],
        )
        for name in ["X-LANCE/SLAM-LLM", "OpenDFM/ChemDFM"]
    ]
    projects = community.industry_projects(cases, {})
    anchors = community.industry_anchors(profile, projects)
    assert list(dict.fromkeys(row["name"] for row in anchors)) == [
        "Kai Yu",
        "X-LANCE",
        "OpenDFM",
        "X-LANCE/SLAM-LLM",
        "OpenDFM/ChemDFM",
    ]
    for project in projects:
        assert {row["purpose"] for row in anchors if row["name"] == project["name"]} == set(
            community.PROJECT_SEARCH
        )
    assert len({row["query"] for row in anchors}) == len(anchors)
    leads = {
        f"https://{host}/{i}": {"lead": {"title": anchor["name"]}, "anchors": [anchor], "rank": i}
        for i, (host, anchor) in enumerate(
            [
                ("one.example", anchors[1]),
                ("one.example", anchors[1]),
                ("two.example", anchors[2]),
                ("three.example", anchors[-1]),
            ]
        )
    }
    selected = community.select_web_pages(leads, 3)
    assert len({httpx.URL(url).host for url in selected}) == 3


@pytest.mark.parametrize(
    "response,error",
    [
        ("not JSON", "invalid_json"),
        ({"impact_type": "UNKNOWN", "document_id": "article"}, "invalid_impact_type"),
        ({"impact_type": "MENTION_ONLY", "document_id": "other"}, "invalid_document_id"),
        (
            {"impact_type": "MENTION_ONLY", "document_id": "article", "evidence_text": "short"},
            "quote_too_short",
        ),
        (
            {
                "impact_type": "MENTION_ONLY",
                "document_id": "article",
                "evidence_text": "This input is absent.",
            },
            "quote_not_found",
        ),
    ],
)
def test_industry_model_validation_reasons(make_context, response, error):
    replies = []

    def answer(data):
        replies.append(data)
        return response

    ctx, _ = make_context(lambda _: httpx.Response(404), answer)
    assert community.classify_web(ctx, "https://example.org/", "An original article.", {})[2] == error
    assert len(replies) == (2 if error == "quote_not_found" else 1)


def test_industry_repairs_excerpt_once(make_context):
    original = "Ada Example is named in this public article."

    def answer(data):
        return {
            "impact_type": "MENTION_ONLY",
            "document_id": "article",
            "evidence_text": original if "repair" in data else "Ada's work is mentioned in the article.",
        }

    ctx, _ = make_context(lambda _: httpx.Response(404), answer)
    assert community.classify_web(ctx, "https://example.org/", original, {})[1:] == (original, None)
    assert ctx.stats["quote_repairs_attempted"] == ctx.stats["quote_repairs_succeeded"] == 1


def test_tavily_reuses_individual_evidence_in_changed_batch(make_context):
    first, second = "https://one.example/a", "https://two.example/b"

    def respond(req):
        urls = json.loads(req.content)["urls"]
        return httpx.Response(
            200,
            json={
                "results": [
                    {"url": url, "raw_content": f"Original public text from {url}.", "publisher": "Publisher"}
                    for url in urls
                ],
                "failed_results": [],
            },
        )

    ctx, calls = make_context(respond)
    search = community.provider(ctx.web, ctx.settings)
    previous = search.extract([first, second])
    ctx.web.cache_only = True
    retained = search.extract([second], reuse_pages=True)
    assert len(calls) == 1 and retained.cache_hits == 1
    assert retained.pages[second] == previous.pages[second]


def test_industry_extract_failure_with_successful_html_fallback(make_context):
    url = "https://acme.example/article"
    quote = "We integrated Ada Example's method from Example University into our production editor."

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [{"url": url, "title": "Acme project"}]})
        if req.url.path == "/extract":
            return httpx.Response(200, json={"results": [], "failed_results": [{"url": url}]})
        return httpx.Response(
            200,
            text=f'<html><meta property="og:site_name" content="Acme"><title>Acme project</title>'
            f"<main><p>{quote} Additional public detail about the engineering project.</p></main></html>",
        )

    ctx, _ = make_context(
        respond,
        lambda _: {
            "impact_type": "PRODUCT_INTEGRATION",
            "document_id": "article",
            "evidence_text": quote,
            "publisher_type": "company",
        },
    )
    (case,) = community.industry(ctx, [])
    assert case.verification_status == "verified" and case.details["body_source"] == "direct_html"
    assert [e["reason"] for e in ctx.errors] == ["tavily_extract_failed"]


def test_balanced_works_preserve_existing_selection_and_include_new_topics():
    papers = [
        Paper(title=f"Older work {i}", year=2012, cited_by_count=90 - i, topic="Prior topic")
        for i in range(5)
    ]
    papers.append(
        Paper(title="New methodology", year=2026, cited_by_count=1, topic="New topic", work_type="preprint")
    )
    assert community.select_works(papers, 2) == [papers[0], papers[-1]]
    assert community.select_works(papers, 2, [{"id": papers[2].key}, {"id": papers[1].key}]) == [
        papers[2],
        papers[1],
    ]


def test_followup_targets_observed_action_and_stays_bounded():
    anchor = {
        "kind": "project",
        "name": "Lab/Model",
        "related": "github:lab/model",
        "query": '"Lab/Model" integration OR deployment',
    }
    url = "https://company.example/use"
    leads = {url: {"lead": {"title": "Model production deployment"}, "anchors": [anchor], "rank": 0}}
    followup = community.followup_anchors(leads, [anchor], 1)
    assert (
        len(followup) == 1
        and followup[0]["lead_url"] == url
        and followup[0]["purpose"] == "followup_deployment"
    )
    assert community.followup_anchors(leads, [anchor, followup[0]], 1) == []


def test_project_search_budget_and_offline_misses(make_context, archive_run):
    _, record, _ = archive_run
    cases = [
        record(
            f"Org{i}/VoiceLab{i}",
            "open_source",
            "github_project",
            impact_type="LAB_PROJECT",
            related_project_ids=[f"github:org{i}/voicelab{i}"],
        )
        for i in range(4)
    ]

    def respond(req):
        payload = json.loads(req.content)
        assert payload["max_results"] == 5
        return httpx.Response(200, json={"results": []})

    ctx, calls = make_context(respond, web_queries=8)
    ctx.profile.teams = [
        {"name": "Official Lab", "homepage": "https://official.example", "verification_status": "verified"}
    ]
    assert community.industry(ctx, cases) == []
    assert len(calls) == 8
    plan = ctx.stats["web_query_plan"]
    assert Counter(row["kind"] for row in plan) == {"project": 6, "team": 1, "scholar": 1}
    assert len({row["related"] for row in plan if row["kind"] == "project"}) == 2
    ctx.web.cache_only = True
    ctx.stats.clear()
    assert community.industry(ctx, cases) == []
    assert len(calls) == 8
    assert {row["status"] for row in ctx.stats["web_query_plan"]} == {"EMPTY"}


def test_project_aliases_distinguish_owners_and_generic_names(archive_run):
    _, record, _ = archive_run
    projects = [
        record(name, "open_source", source, impact_type="LAB_PROJECT", related_project_ids=[name])
        for name, source in [
            ("SpeechLab/AudioFlow", "github_project"),
            ("SpeechLab/AudioFlow-v2", "hf_project"),
            ("Different/AudioFlow", "github_project"),
            ("SpeechLab/Core", "github_project"),
        ]
    ]
    groups = community.industry_projects(projects, {})
    assert not community.project_matches("Our AudioFlow work uses one core engine.", groups)
    (voice,) = community.project_matches("We ran SpeechLab/AudioFlow-v2 for audio rendering.", groups)
    assert voice["name"] == "SpeechLab/AudioFlow"
    assert community.project_evidence("We ran SpeechLab/AudioFlow-v2 for audio rendering.", "", [voice]) == [
        "SpeechLab/AudioFlow-v2"
    ]
    assert not community.project_matches("We ran Unknown/AudioFlow-v2 from an unrelated repository.", groups)


@pytest.mark.parametrize(
    "quote,context,publisher,claim,status",
    [
        (
            "We evaluated AudioFlow on our multilingual recordings.",
            "See SpeechLab/AudioFlow for the upstream source.",
            "Outside",
            "TECHNICAL_COMMUNITY_USE",
            "verified",
        ),
        (
            "We integrated SpeechLab/AudioFlow into our BatchVoice toolkit.",
            "",
            "Outside",
            "TECHNICAL_COMMUNITY_INTEGRATION",
            "verified",
        ),
        (
            "AudioFlow is a voice project featured in this release roundup.",
            "",
            "Outside",
            "MENTION_ONLY",
            "rejected",
        ),
        (
            "We evaluated AudioFlow on our multilingual recordings.",
            "",
            "Outside",
            "TECHNICAL_COMMUNITY_USE",
            "candidate",
        ),
        (
            "We plan to integrate SpeechLab/AudioFlow into our BatchVoice toolkit.",
            "",
            "Outside",
            "TECHNICAL_COMMUNITY_INTEGRATION",
            "candidate",
        ),
        (
            "We evaluated SpeechLab/AudioFlow on our own recordings.",
            "",
            "SpeechLab",
            "TECHNICAL_COMMUNITY_USE",
            "candidate",
        ),
        (
            "We evaluated OtherLab/AudioFlow on our own recordings.",
            "",
            "Outside",
            "TECHNICAL_COMMUNITY_USE",
            "candidate",
        ),
    ],
)
def test_industry_project_alias_candidate_and_evidence(
    make_context, archive_run, quote, context, publisher, claim, status
):
    _, record, _ = archive_run
    project = record(
        "SpeechLab/AudioFlow",
        "open_source",
        "github_project",
        impact_type="LAB_PROJECT",
        related_project_ids=["github:speechlab/audioflow"],
    )
    url = "https://publication.example/engineering"

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [{"url": url, "title": "AudioFlow technical note"}]})
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": url,
                        "publisher": publisher,
                        "raw_content": quote
                        + " "
                        + context
                        + " The public engineering note describes the background of the experiment.",
                    }
                ],
                "failed_results": [],
            },
        )

    answers = []

    def classify(data):
        answers.append(data)
        return {
            "impact_type": claim,
            "document_id": "article",
            "evidence_text": quote,
            "publisher_type": "individual",
        }

    ctx, _ = make_context(respond, classify)
    (case,) = community.industry(ctx, [project])
    assert case.verification_status == status
    assert len(answers) == (0 if "OtherLab" in quote else 1)
    if status == "verified":
        assert case.evidence_text == quote and case.related_project_ids == ["github:speechlab/audioflow"]


def test_web_page_selection_diversifies_projects_and_sources():
    candidates = [
        ("https://github.com/ext/runner", "AudioFlow", "third_party_use", 0),
        ("https://github.com/ext/runner2", "AudioFlow", "third_party_use", 1),
        ("https://huggingface.co/ext/model", "ChemModel", "technical_integration", 4),
        ("https://outside.example/blog/reproduction", "AudioFlow", "tutorial_reproduction", 3),
        ("https://vendor.example/customers", "ChemModel", "third_party_use", 4),
    ]
    leads = {
        url: {
            "lead": {"title": name},
            "rank": rank,
            "anchors": [
                {
                    "kind": "project",
                    "related": name,
                    "name": "Lab/" + name,
                    "aliases": [name],
                    "purpose": purpose,
                }
            ],
        }
        for url, name, purpose, rank in candidates
    }
    assert set(community.select_web_pages(leads, 4)) == set(leads) - {"https://github.com/ext/runner2"}


def test_industry_source_identity_uses_account_byline_and_context(archive_run):
    _, record, _ = archive_run
    profile = impact.ScholarProfile(
        scholar_id="S-test",
        name="Ada Example",
        homepage="https://example.edu/people/ada",
        affiliations=["Example University"],
        teams=[
            {
                "name": "Speech Lab",
                "homepage": "https://example.edu/speech",
                "verification_status": "verified",
            }
        ],
        verified_accounts=[
            {"platform": "github", "account": "SpeechLab"},
            {"platform": "huggingface", "account": "AdaLab"},
        ],
    )
    project = record(
        "SpeechLab/AudioFlow",
        "open_source",
        "github_project",
        impact_type="LAB_PROJECT",
        source_url="https://github.com/SpeechLab/AudioFlow",
        details={"maintainers": [{"name": "Taylor Reed", "url": "https://github.com/taylor-reed"}]},
    )
    ids = community.source_identities(profile, [project])

    def relation(url, **evidence):
        kind, reason = community.source_relation(ids, url, **evidence)
        assert reason
        return kind

    assert relation(profile.homepage) == "first_party"
    assert relation("https://github.com/SpeechLab/AudioFlow/blob/main/README.md") == "first_party"
    assert relation("https://speechlab.github.io/audioflow") == "first_party"
    assert relation("https://huggingface.co/AdaLab/Model") == "first_party"
    assert relation("https://github.com/taylor-reed/notebooks") == "first_party"
    assert (
        relation(
            "https://publication.example/post",
            author="Taylor Reed",
            author_url="https://github.com/taylor-reed",
        )
        == "first_party"
    )
    assert relation("https://github.com/outside/tool") == "third_party"
    assert relation("https://huggingface.co/SpeechLab/SeparateModel") == "third_party"
    assert relation("https://github.com/SpeechLab/AudioFlow/issues/5") == "uncertain"
    assert (
        relation(
            "https://example.edu/vision/blog",
            publisher="Vision Lab",
            author="Tina Lee",
            text="Vision Lab at Example University ran an independent experiment.",
        )
        == "third_party"
    )
    assert relation("https://example.edu/portal", publisher="Example University") == "uncertain"
    assert (
        relation("https://publication.example/post", publisher="Outside", author="Ada Example") == "uncertain"
    )
    assert (
        relation(
            "https://publication.example/post",
            publisher="Outside",
            author="Ada Example",
            text="Ada Example, Speech Lab, explains the design.",
        )
        == "first_party"
    )


def test_web_page_selection_prioritizes_source_relation_and_caps_first_party():
    leads = {
        f"https://{index}.example/article": {
            "lead": {"title": "Engineering", "score": 1 - index / 10},
            "anchors": [],
            "rank": index,
            "source_relation": relation,
        }
        for index, relation in enumerate(
            ["first_party", "first_party", "first_party", "uncertain", "third_party", "third_party"]
        )
    }
    selected = community.select_web_pages(leads, 6)
    assert [leads[url]["source_relation"] for url in selected] == [
        "third_party",
        "third_party",
        "uncertain",
        "first_party",
    ]
    assert len(leads) == 6


@pytest.mark.parametrize(
    "url,publisher,author,quote_valid,relation,status",
    [
        ("https://github.com/SpeechLab/AudioFlow", "", "", True, "first_party", "rejected"),
        ("https://outside.example/engineering", "Outside Systems", "", True, "third_party", "verified"),
        ("https://outside.example/engineering", "Outside Systems", "", False, "third_party", "candidate"),
        (
            "https://outside.example/engineering",
            "Outside Systems",
            "Ada Example",
            True,
            "uncertain",
            "candidate",
        ),
        ("https://example.edu/speech", "Speech Lab", "Ada Example", True, "first_party", "rejected"),
    ],
)
def test_industry_source_verification_gates_attributed_use(
    make_context, archive_run, url, publisher, author, quote_valid, relation, status
):
    _, record, _ = archive_run
    project = record(
        "SpeechLab/AudioFlow",
        "open_source",
        "github_project",
        impact_type="LAB_PROJECT",
        source_url="https://github.com/SpeechLab/AudioFlow",
        related_project_ids=["github:speechlab/audioflow"],
    )
    quote = "We integrated SpeechLab/AudioFlow into our BatchVoice toolkit for multilingual audio processing."

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "url": url,
                            "title": "AudioFlow integration",
                            "publisher": publisher,
                            "author": author,
                        }
                    ]
                },
            )
        if req.url.path == "/extract":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "url": url,
                            "publisher": publisher,
                            "author": author,
                            "raw_content": quote
                            + " Here are the details and steps used for the actual integration.",
                        }
                    ],
                    "failed_results": [],
                },
            )
        return httpx.Response(200, text="<html><main>Article metadata</main></html>")

    def answer(payload):
        assert payload["source_relation"] == relation and payload["relation_reason"]
        return {
            "impact_type": "TECHNICAL_COMMUNITY_INTEGRATION",
            "document_id": "article",
            "evidence_text": quote if quote_valid else "We shipped a completely different feature.",
            "publisher_type": "company",
        }

    ctx, _ = make_context(respond, answer)
    ctx.profile.teams = [
        {"name": "Speech Lab", "homepage": "https://example.edu/speech", "verification_status": "verified"}
    ]
    (case,) = community.industry(ctx, [project])
    assert case.verification_status == status and case.details["source_relation"] == relation
    assert ctx.stats["web_examined_source_relations"][relation] == 1
    assert ctx.stats["web_candidate_sources"][0]["selected"]
    if status == "verified":
        assert case.evidence_text == quote and case.evidence_sha256 and case.related_project_ids
    elif not quote_valid:
        assert case.details["validation_failure"] == "quote_not_found"


def test_direct_html_author_metadata_resolves_source_relationship(make_context):
    url = "https://example.edu/another-lab/post"
    quote = (
        "We integrated the speech method of Ada Example at Example University into our BatchVoice project."
    )

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [{"url": url, "title": "Speech engineering note"}]})
        if req.url.path == "/extract":
            return httpx.Response(200, json={"results": [], "failed_results": [{"url": url}]})
        return httpx.Response(
            200,
            text=f'<meta property="og:site_name" content="Example University">'
            '<main><a rel="author" href="/people/ben">Ben Outside</a>'
            f"<p>{quote} More details describe our internal setup and use.</p></main>",
        )

    ctx, _ = make_context(
        respond,
        lambda _: {
            "impact_type": "TECHNICAL_COMMUNITY_INTEGRATION",
            "document_id": "article",
            "evidence_text": quote,
            "publisher_type": "research_team",
        },
    )
    (case,) = community.industry(ctx, [])
    assert case.details["search_source_relation"] == "uncertain"
    assert case.details["source_relation"] == "third_party" and case.verification_status == "verified"
    assert case.details["author_url"] == "https://example.edu/people/ben"


def test_partial_merge_reclassifies_old_impact_when_source_is_confirmed_first_party(archive_run):
    _, record, path = archive_run
    older = record("old", "industry", "scholar_web", impact_type="TECHNICAL_COMMUNITY_USE")
    review = record(
        "new",
        "industry",
        "scholar_web",
        impact_type="MENTION_ONLY",
        source_url=older.source_url,
        verification_status="rejected",
        details={"source_relation": "first_party", "relation_reason": "official account"},
    )
    cases, _ = impact.merge_cases(
        [older], [review], (path.parents[2] / "data").resolve(), "2026-12-19T00:00:00Z"
    )
    historical = next(case for case in cases if case.case_id == older.case_id)
    assert historical.verification_status == "rejected"
    assert historical.details["verification_change"]["review_sha256"] == review.evidence_sha256
    assert historical.evidence_sha256 == older.evidence_sha256


def test_community_integration_counts_separately_from_industrial_adoption(archive_run):
    _, record, _ = archive_run
    case = record("integration", "industry", "scholar_web", impact_type="TECHNICAL_COMMUNITY_INTEGRATION")
    modules = {"industry": {"status": "complete", "statistics": {"pages_classified": 1}}}
    stats = impact.statistics([case], modules)
    assert stats["confirmed_third_party_integrations"] == 1
    assert stats["confirmed_industrial_applications"] == stats["confirmed_production_deployments"] == 0
    assert (
        community.community_publisher("https://github.com/independent/tool/blob/main/README.md", "GitHub")
        == "independent"
    )
    assert community.community_publisher("https://github.com/owner/tool/issues/1", "GitHub") == ""


def company_home(ctx):
    html = (
        b"<h1>Ada Example</h1><p>I am a professor at Example University and co-founder and chief scientist of WaveTech Inc.</p>"
        b"<p>I founded WaveTech to commercialize speech recognition technology for vehicles.</p>"
        b"<p>I collaborated with OtherCorp Inc. on an engineering project.</p>"
        b"<p>I joined Example University and founded ResearchLab at the university.</p>"
        b'<p><a href="https://wavetech.example/">WaveTech</a></p>'
    )
    digest, path = ctx.web.store.blob(html)
    ctx.profile.identity_evidence = [
        {"url": HOME, "snapshot": path.as_posix(), "sha256": digest, "quote": "Ada Example"}
    ]


def test_company_affiliation_from_profile_snapshot_and_query_intents(make_context):
    ctx, calls = make_context(lambda _: httpx.Response(404))
    company_home(ctx)
    (company,) = community.affiliated_companies(ctx, [])
    assert company["name"] == "WaveTech" and "WaveTech Inc" in company["aliases"]
    assert any("co-founder and chief scientist" in role for role in company["roles"])
    assert company["evidence"][0]["url"] == HOME.rstrip("/") and company["evidence"][0]["sha256"]
    anchors = community.company_anchors([company])
    assert len(anchors) == 4 and all("WaveTech" in row["query"] for row in anchors)
    queries = " ".join(row["query"] for row in anchors)
    assert all(
        term in queries
        for term in (
            "customer case",
            "product integration",
            "automotive production",
            "smart cockpit integration",
            "joint development",
        )
    )
    assert calls == []
    ctx.profile.identity_evidence[0]["sha256"] = "0" * 64
    assert not community.affiliated_companies(ctx, [])


def test_company_sources_rank_customer_and_industry_media_before_own_marketing(make_context):
    ctx, _ = make_context(lambda _: httpx.Response(404))
    company_home(ctx)
    companies = community.affiliated_companies(ctx, [])
    rows = [
        ("https://wavetech.example/product", "WaveTech unveils a product", "WaveTech Inc", "first_party"),
        (
            "https://trade.example/article",
            "Industry report on WaveTech and customer deployments",
            "Trade Publication",
            "third_party",
        ),
        (
            "https://customer.example/story",
            "Our vehicle maker deployed WaveTech",
            "Vehicle Maker",
            "third_party",
        ),
    ]
    leads = {
        url: {
            "lead": {"title": title},
            "anchors": [],
            "rank": i,
            "source_relation": relation,
            "company_priority": community.company_source_priority(
                url, {"title": title, "publisher": publisher}, companies
            ),
        }
        for i, (url, title, publisher, relation) in enumerate(rows)
    }
    assert community.select_web_pages(leads, 3) == [rows[i][0] for i in (2, 1, 0)]


@pytest.mark.parametrize(
    "publisher,url,quote,impact_type,actor,scope,status",
    [
        (
            "Vehicle Maker",
            "https://customer.example/story",
            "We integrated WaveTech voice technology into our vehicle systems and delivered the product to customers.",
            "PRODUCT_INTEGRATION",
            "",
            "affiliated_company_impact",
            "verified",
        ),
        (
            "Trade News",
            "https://trade.example/article",
            "Vehicle Maker deployed WaveTech voice systems across its production vehicles.",
            "INDUSTRIAL_ADOPTION",
            "Vehicle Maker",
            "affiliated_company_impact",
            "verified",
        ),
        (
            "Trade News",
            "https://trade.example/article",
            "Vehicle Maker deployed WaveTech voice systems across its production vehicles.",
            "INDUSTRIAL_ADOPTION",
            "Invented Customer",
            "affiliated_company_impact",
            "candidate",
        ),
        (
            "Trade News",
            "https://trade.example/article",
            "The article names WaveTech in a directory. Vehicle Maker deployed a different voice system in its production vehicles.",
            "INDUSTRIAL_ADOPTION",
            "Vehicle Maker",
            "affiliated_company_impact",
            "candidate",
        ),
        (
            "WaveTech Inc.",
            "https://wavetech.example/story",
            "We integrated WaveTech voice technology into our vehicle systems and delivered the product to customers.",
            "PRODUCT_INTEGRATION",
            "",
            "affiliated_company_impact",
            "rejected",
        ),
        (
            "Vehicle Maker",
            "https://customer.example/story",
            "We plan to deploy WaveTech technology in production vehicles next year.",
            "PRODUCTION_DEPLOYMENT",
            "",
            "affiliated_company_impact",
            "candidate",
        ),
        (
            "Vehicle Maker",
            "https://customer.example/story",
            "Ada Example led the joint development. We partnered with Ada Example from Example University and WaveTech on this project.",
            "INDUSTRY_COLLABORATION",
            "",
            "scholar_industry_impact",
            "verified",
        ),
    ],
)
def test_company_application_archive_and_role_evidence(
    make_context, publisher, url, quote, impact_type, actor, scope, status
):
    def respond(req):
        if req.url.path == "/search":
            q = json.loads(req.content)["query"]
            results = (
                [
                    {"url": url, "title": "WaveTech customer deployment", "publisher": publisher},
                    {"url": "https://github.com/WaveTech/tool", "title": "WaveTech project"},
                ]
                if "WaveTech" in q
                else []
            )
            return httpx.Response(200, json={"results": results})
        assert req.url.path == "/extract" and json.loads(req.content)["urls"] == [url]
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": url,
                        "publisher": publisher,
                        "raw_content": quote
                        + " Further details describe the project, engineering team and development history.",
                    }
                ],
                "failed_results": [],
            },
        )

    ctx, calls = make_context(
        respond,
        lambda payload: {
            "impact_type": impact_type,
            "document_id": "article",
            "evidence_text": quote,
            "publisher_type": "company",
            "application_actor": actor,
        },
        web_queries=6,
    )
    company_home(ctx)
    (case,) = community.industry(ctx, [])
    assert case.verification_status == status and case.details["industry_scope"] == scope
    assert case.details["affiliated_company"]["name"] == "WaveTech"
    assert (
        case.evidence_text == quote
        and case.evidence_sha256
        and case.details["affiliated_company"]["evidence"][0]["sha256"]
    )
    plan = ctx.stats["web_query_plan"]
    assert len([row for row in plan if row["kind"] == "company"]) >= 3 and len(plan) <= 6
    assert len([call for call in calls if call.url.path == "/search"]) == len(plan)
    cached_count = len(calls)
    ctx.web.cache_only = True
    ctx.model = Model(
        ctx.settings,
        ctx.web.store,
        0,
        transport=httpx.MockTransport(lambda _: pytest.fail("network model call")),
    )
    ctx.stats.clear()
    ctx.errors.clear()
    (cached,) = community.industry(ctx, [])
    assert len(calls) == cached_count and cached.verification_status == "candidate"


@pytest.mark.parametrize(
    "impact,quote,context,actor,relation,expected",
    [
        (
            "PRODUCTION_DEPLOYMENT",
            "To upgrade audio performance in a classroom, ETU deployed **WaveTech’s** ceiling microphone solution.",
            "",
            "",
            "third_party",
            ("PRODUCTION_DEPLOYMENT", "third_party_report", "ETU"),
        ),
        (
            "PRODUCT_INTEGRATION",
            "Vehicle Maker and WaveTech signed a Memorandum of Cooperation to jointly develop a vehicle system.",
            "",
            "Vehicle Maker",
            "third_party",
            ("INDUSTRY_COLLABORATION", "signed_agreement", "Vehicle Maker"),
        ),
        (
            "PRODUCTION_DEPLOYMENT",
            "For the 2025 Vehicle Maker CLA deployment, WaveTech says it provided end-to-end voice interaction.",
            "The draft prospectus describes this project. ",
            "Vehicle Maker",
            "uncertain",
            ("PRODUCTION_DEPLOYMENT", "company_disclosure", "Vehicle Maker"),
        ),
        (
            "PRODUCTION_DEPLOYMENT",
            "For the 2025 Vehicle Maker CLA deployment, WaveTech says it provided end-to-end voice interaction.",
            "",
            "Vehicle Maker",
            "uncertain",
            None,
        ),
        (
            "PRODUCTION_DEPLOYMENT",
            "Vehicle Maker plans to deploy WaveTech equipment into its vehicle system.",
            "",
            "Vehicle Maker",
            "third_party",
            None,
        ),
    ],
)
def test_company_application_uses_evidence_specific_acceptance(
    impact, quote, context, actor, relation, expected
):
    company = {"aliases": ["WaveTech"]}
    result = community.company_application(
        impact, quote, context + quote, "Industry News", actor, company, "https://news.example/case", relation
    )
    assert (tuple(result[key] for key in ("impact_type", "basis", "actor")) if result else None) == expected


def test_no_verified_company_preserves_project_search(make_context, archive_run):
    _, record, _ = archive_run
    project = record(
        "ExampleLab/VoiceFlow",
        "open_source",
        "github_project",
        impact_type="LAB_PROJECT",
        related_project_ids=["github:examplelab/voiceflow"],
    )
    ctx, calls = make_context(lambda _: httpx.Response(200, json={"results": []}))
    assert community.industry(ctx, [project]) == []
    assert any("ExampleLab/VoiceFlow" in json.loads(req.content)["query"] for req in calls)
    assert all(row["kind"] != "company" for row in ctx.stats["web_query_plan"])


def test_cached_industry_uses_no_http_or_model_transport(make_context):
    url = "https://outside.example/use"
    quote = "We ran the method of Ada Example at Example University on our recordings for a public benchmark."

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [{"title": "Benchmark", "url": url}]})
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": url,
                        "publisher": "Outside",
                        "raw_content": quote + " Details are in our public engineering notes.",
                    }
                ],
                "failed_results": [],
            },
        )

    ctx, calls = make_context(respond)
    community.industry(ctx, [])
    before = len(calls)
    ctx.web.cache_only = True
    model_calls = []
    ctx.model = Model(ctx.settings, ctx.web.store, 0, transport=httpx.MockTransport(model_calls.append))
    ctx.stats.clear()
    ctx.errors.clear()
    (case,) = community.industry(ctx, [])
    assert len(calls) == before and model_calls == []
    assert case.verification_status == "candidate"
    assert case.details["validation_failure"] == "model_cache_miss"
    assert not ctx.stats.get("pages_classified")


def test_github_repository_stages_resume_without_repeating_success(make_context):
    ctx, _ = make_context(lambda _: httpx.Response(404))
    stages = {}
    seen = []

    def collect(stage, fail=False):
        seen.append(stage)
        if fail:
            ctx.error("https://api.github.com/repos/one/main", "http_503")
            return []
        return [stage]

    assert impact.github_task(ctx, stages, "detail", lambda: collect("detail")) == ["detail"]
    assert impact.github_task(ctx, stages, "forks", lambda: collect("forks", fail=True)) == []
    assert stages["forks"]["status"] == "partial"
    assert impact.github_task(ctx, stages, "detail", lambda: collect("detail")) == ["detail"]
    assert impact.github_task(ctx, stages, "forks", lambda: collect("forks")) == ["forks"]
    assert seen == ["detail", "forks", "forks"] and stages["forks"]["status"] == "complete"


def test_partial_observation_can_record_explicit_reversal(archive_run):
    _, record, path = archive_run
    directory = path.parents[2] / "data"
    before = record("source", "industry")
    store = Store(directory, "fixtures")
    raw = b"We no longer use the original project in our production system."
    digest, blob = store.blob(raw)
    store.close()
    after = before.model_copy(
        update={
            "verification_status": "rejected",
            "evidence_snapshot": blob.as_posix(),
            "evidence_sha256": digest,
            "evidence_text": raw.decode(),
            "collected_at": "2026-12-19T01:00:00Z",
            "details": {"explicit_counterevidence": True},
        }
    )
    rows, retained = impact.merge_cases([before], [after], directory.resolve(), "2026-12-19T01:01:00Z")
    assert not retained and rows[0].verification_status == "rejected"
    assert rows[0].details["verification_change"]["previous_sha256"] == before.evidence_sha256


@pytest.mark.parametrize(
    ("claim", "quote", "state"),
    [
        (
            "INDUSTRIAL_ADOPTION",
            "Ada Example at Example University says we may use the tool at Acme.",
            "candidate",
        ),
        (
            "PRODUCT_INTEGRATION",
            "At Acme we integrated Ada Example's method from Example University into our production editor.",
            "verified",
        ),
        (
            "PUBLIC_HOSTED_SERVICE",
            "We expose Ada Example's method from Example University as a hosted API endpoint.",
            "verified",
        ),
        (
            "INDUSTRY_COLLABORATION",
            "We partnered with Ada Example of Example University on an engineering project.",
            "verified",
        ),
        (
            "PRODUCTION_DEPLOYMENT",
            "We deployed Ada Example's method from Example University into the production environment.",
            "verified",
        ),
        (
            "PRODUCTION_DEPLOYMENT",
            "We plan to deploy Ada Example's method from Example University into the production environment.",
            "candidate",
        ),
        (
            "MENTION_ONLY",
            "Ada Example from Example University is featured in our technology newsletter.",
            "rejected",
        ),
    ],
)
def test_tavily_search_and_industrial_boundaries(make_context, claim, quote, state):
    url = "https://acme.example/article"

    def respond(req):
        if req.url.path == "/search":
            assert "Ada Example" in json.loads(req.content)["query"]
            return httpx.Response(200, json={"results": [{"url": url, "title": "Acme project"}]})
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": url,
                        "publisher": "Acme",
                        "raw_content": quote
                        + " " * 5
                        + "Additional text about the engineering topic appears in this public article.",
                    }
                ],
                "failed_results": [],
            },
        )

    ctx, calls = make_context(
        respond,
        lambda _: {
            "impact_type": claim,
            "document_id": "article",
            "evidence_text": quote,
            "publisher_type": "company",
        },
    )
    (case,) = community.industry(ctx, [])
    assert case.verification_status == state
    assert len([req for req in calls if req.url.path == "/extract"]) == 1
    if state == "verified":
        assert case.evidence_snapshot and case.evidence_sha256 and case.evidence_text == quote
        with pytest.raises(ValidationError):
            impact.ScholarImpactCase.model_validate({**case.model_dump(), "evidence_sha256": None})


def test_incremental_archive_isolation_both_directions(tmp_path, monkeypatch):
    folder = tmp_path / "outputs" / "run"
    folder.mkdir(parents=True)
    manifest = {"scope": SCOPE.model_dump(mode="json")}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    path = folder / "ecosystem_impact.json"
    old = {
        "schema_version": 1,
        "run_id": "run",
        "statistics": {"valuable_forks": 0},
        "modules": {},
        "cases": [],
    }
    path.write_text(json.dumps(old))
    real_web = Web
    monkeypatch.setattr(
        impact,
        "Web",
        lambda *a, **k: real_web(
            *a, **{**k, "url_guard": None}, transport=httpx.MockTransport(read_identity)
        ),
    )
    monkeypatch.setattr(community, "academic", lambda ctx, *args: [])
    result = impact.run("run", only="academic", data_dir=tmp_path / "data", output_dir=folder.parent)
    actual = json.loads(path.read_bytes())
    assert {k: v for k, v in actual.items() if k != "scholar_impact"} == old
    assert list(result["modules"]) == ["academic"]
    ctx = impact.Collector(
        Web(Store(tmp_path / "more", "other"), 1),
        Model(Settings(), Store(tmp_path / "model", "other"), 0),
        Settings(),
        impact.ImpactConfig(),
    )
    try:
        updated = ecosystem_impact.collect(folder, ctx, [], discover_missing=False)
        assert updated["scholar_impact"] == result
        updated = ecosystem_impact.collect(folder, ctx, [], only="github", discover_missing=False)
        assert updated["scholar_impact"] == result
    finally:
        ctx.web.client.close()
        ctx.web.store.close()
        ctx.model.store.close()


@pytest.fixture
def archive_run(tmp_path, monkeypatch):
    folder = tmp_path / "outputs" / "run"
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps({"scope": SCOPE.model_dump(mode="json")}))
    path = folder / "ecosystem_impact.json"
    original = {
        "run_id": "run",
        "schema_version": 1,
        "statistics": {"valuable_forks": 3},
        "modules": {"github_fork": {"status": "complete"}},
        "cases": [{"legacy": True}],
    }
    path.write_text(json.dumps(original))
    profile = impact.ScholarProfile(scholar_id="S-test", name=SCOPE.scholar)
    monkeypatch.setattr(impact, "profile_for", lambda *_: (profile, [], {}))
    store = Store(tmp_path / "data", "fixtures")
    raw = b"Original fixture evidence for an observed relationship."
    digest, snapshot = store.blob(raw)
    store.close()

    def record(key, category, source_type="academic_group", **fields):
        values = dict(
            case_id=key,
            category=category,
            target_scholar_id=profile.scholar_id,
            impact_type="TEST",
            title=key,
            source_type=source_type,
            source_url=f"https://example.org/{key}",
            evidence_url=f"https://example.org/{key}",
            verification_status="verified",
            evidence_text=raw.decode(),
            evidence_snapshot=snapshot.as_posix(),
            evidence_sha256=digest,
            collected_at="2026-01-01T00:00:00Z",
            discovery_method="mock",
        )
        return impact.ScholarImpactCase(**(values | fields))

    def run(**options):
        result = impact.run(
            "run", data_dir=tmp_path / "data", output_dir=folder.parent, cache_only=True, **options
        )
        assert {k: v for k, v in json.loads(path.read_bytes()).items() if k != "scholar_impact"} == original
        for row in result["cases"]:
            impact.ScholarImpactCase.model_validate(row)
        return result

    return run, record, path


@pytest.mark.parametrize("failed", ["academic", "open_source", "industry"])
def test_failed_module_preserves_successful_snapshot(archive_run, monkeypatch, failed):
    run, record, _ = archive_run
    academic = [record(f"work-{i}", "academic") for i in range(40)]
    projects = [record("repo", "open_source", "github_project"), record("fork", "open_source", "github_fork")]
    web = [record(f"page-{i}", "industry", "scholar_web") for i in range(44)]
    monkeypatch.setattr(community, "academic", lambda *_: academic)
    monkeypatch.setattr(impact, "opensource", lambda *_: projects)
    monkeypatch.setattr(community, "industry", lambda *_: web)
    before = run()

    def error(*_):
        raise RuntimeError("fixture")

    owner, method = {
        "academic": (community, "academic"),
        "open_source": (impact, "opensource"),
        "industry": (community, "industry"),
    }[failed]
    monkeypatch.setattr(owner, method, error)
    after = run(only=failed)
    assert after["cases"] == before["cases"]
    assert after["modules"][failed]["status"] == "failed"
    assert after["modules"][failed]["using_previous_snapshot"] is True
    assert after["modules"][failed]["last_success_at"] == before["modules"][failed]["last_success_at"]
    for name in set(impact.MODULES) - {failed}:
        assert after["modules"][name] == before["modules"][name]
    assert run()["modules"][failed]["status"] == "failed"


def test_partial_complete_and_skipped_snapshots(archive_run, monkeypatch):
    run, record, _ = archive_run
    prior = record("prior", "academic", related_work_ids=["paper-a"])
    new = record("new", "academic")
    monkeypatch.setattr(community, "academic", lambda *_: [prior])
    run(only="academic")

    def partial(ctx, *_):
        ctx.error("https://example.org/prior", "http_503")
        return [
            prior.model_copy(
                update={
                    "verification_status": "candidate",
                    "evidence_snapshot": None,
                    "related_work_ids": ["paper-b"],
                }
            ),
            new,
            new,
        ]

    monkeypatch.setattr(community, "academic", partial)
    result = run(only="academic")
    assert len(result["cases"]) == 2 and result["modules"]["academic"]["using_previous_snapshot"]
    saved = next(row for row in result["cases"] if row["case_id"] == "prior")
    assert saved["verification_status"] == "verified" and saved["related_work_ids"] == ["paper-a", "paper-b"]

    def skipped(ctx, *_):
        ctx.stats["skipped"] = True
        return []

    monkeypatch.setattr(community, "academic", skipped)
    assert run(only="academic")["cases"] == result["cases"]
    monkeypatch.setattr(community, "academic", lambda *_: [new])
    complete = run(only="academic")
    assert [row["case_id"] for row in complete["cases"]] == ["new"]
    assert not complete["modules"]["academic"]["using_previous_snapshot"]


def test_atomic_archive_write_failure(archive_run, monkeypatch):
    run, record, path = archive_run
    monkeypatch.setattr(community, "academic", lambda *_: [record("prior", "academic")])
    run(only="academic")
    before = path.read_bytes()
    original_files = set(path.parent.iterdir())

    def refuse_replace(*_):
        raise PermissionError("fixture replacement failure")

    monkeypatch.setattr(Path, "replace", refuse_replace)
    with pytest.raises(PermissionError):
        run(only="academic")
    assert path.read_bytes() == before and set(path.parent.iterdir()) == original_files


def test_statistics_keep_evidence_types_separate(archive_run):
    _, record, _ = archive_run
    cases = [
        record(f"{kind}-{i}", category, source, impact_type=kind)
        for kind, category, source, size in [
            ("LAB_PROJECT", "open_source", "github_project", 7),
            ("DIRECT_FORK", "open_source", "github_fork", 5),
            ("MODEL_DERIVATIVE", "open_source", "huggingface_model", 17),
            ("RECURRING_AUTHOR", "academic", "academic_group", 20),
            ("CITING_INSTITUTION", "academic", "academic_group", 20),
            ("PUBLIC_HOSTED_SERVICE", "industry", "scholar_web", 1),
            ("INDUSTRY_COLLABORATION", "industry", "scholar_web", 1),
            ("INDUSTRIAL_ADOPTION", "industry", "scholar_web", 1),
        ]
        for i in range(size)
    ]
    cases.append(
        record(
            "unconfirmed",
            "industry",
            "scholar_web",
            impact_type="INDUSTRIAL_ADOPTION",
            verification_status="candidate",
        )
    )
    modules = {
        "open_source": {"status": "complete", "statistics": {"github_repos_analyzed": 2}},
        "academic": {"status": "partial", "statistics": {"citing_edges": 547, "unique_citing_works": 511}},
        "industry": {"status": "partial", "statistics": {"pages_classified": 2, "pages_examined": 8}},
    }
    stats = impact.statistics(cases, modules)
    assert stats["team_open_source_projects"] == 7
    assert stats["third_party_repository_copies"] == 5
    assert stats["third_party_code_extensions"] == stats["third_party_actual_use"] == 0
    assert stats["third_party_model_derivatives"] == 17
    assert stats["important_citing_authors"] == stats["retained_citing_affiliations"] == 20
    assert stats["citing_edges"] == 547 and stats["unique_citing_works"] == 511
    assert stats["confirmed_industrial_applications"] == 1
    assert stats["confirmed_production_deployments"] is None
    assert stats["industry_candidate_leads"] == 1
    assert "confirmed_impact" not in stats and "third_party_adoption" not in stats
