import json
from types import SimpleNamespace

import httpx
import pytest

from citationscope import ecosystem_impact, github_forks, github_issues, hf_derivatives, web_impact_search
from citationscope.http import Web
from citationscope.impact_common import Collector, EcosystemImpactCase, ImpactConfig
from citationscope.models import Paper, Settings
from citationscope.store import Store

PAPER = Paper(title="F5-TTS: Speech with Flow Matching", arxiv_id="2410.06885")
FORK = "dev/f5-port"
UPSTREAM = "SWivid/F5-TTS"
ISSUE = f"https://github.com/{UPSTREAM}/issues/7"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("citationscope.http.ORDER_INTERVAL", {})
    monkeypatch.setattr("citationscope.http.time.sleep", lambda _: None)
    resources = []

    def create(respond, answer=None, *, refresh=False, **config):
        store = Store(tmp_path, "impact")
        calls = []

        def request(req):
            calls.append(req)
            return respond(req)

        settings = Settings(_env_file=None, openai_api_key="mock", openai_model="mock",
                            tavily_api_key="mock")
        web = Web(store, 100, transport=httpx.MockTransport(request), refresh=refresh)
        model = SimpleNamespace(calls=0, budget=120, ask=lambda _, payload: answer(payload) if answer else None)
        resources.append((web, store))
        return Collector(web, model, settings, ImpactConfig(**config)), calls

    yield create
    for web, store in resources:
        web.client.close()
        store.close()


def fork_response(req, readme=None):
    path = req.url.path
    if path.endswith("/forks"):
        assert req.url.params["sort"] == "stargazers"
        return httpx.Response(200, json=[{"full_name": FORK, "stargazers_count": 6}])
    if path.endswith("/compare/main...dev:dev"):
        return httpx.Response(503)
    if path == f"/repos/{FORK}":
        return httpx.Response(200, json={"full_name": FORK, "fork": True, "default_branch": "dev",
                                        "parent": {"full_name": UPSTREAM}})
    if path == f"/repos/{UPSTREAM}":
        return httpx.Response(200, json={"default_branch": "main"})
    if path == f"/repos/{FORK}/readme" and readme:
        return httpx.Response(200, text=readme)
    if path == f"/repos/{UPSTREAM}/readme":
        return httpx.Response(200, text="Upstream already supports speech generation.")
    return httpx.Response(404)


def test_fork_compare_and_readme_missing(client):
    ctx, calls = client(fork_response)
    case, = github_forks.collect(ctx, PAPER, [UPSTREAM])
    assert case.impact_type == "DIRECT_FORK" and case.verification_status == "verified"
    assert case.details["source_repository"] == UPSTREAM
    assert case.metrics["ahead_by"] is None
    assert any("compare" in call.url.path for call in calls)
    assert {"http_404", "http_503"} <= {error["reason"] for error in ctx.errors}


def test_fork_port_requires_original_readme_evidence(client):
    quote = "We ported F5-TTS to the native Example framework."
    ctx, _ = client(lambda req: fork_response(req, quote),
                    lambda _: {"document_id": "readme", "impact_type": "PORT", "evidence_text": quote})
    case, = github_forks.collect(ctx, PAPER, [UPSTREAM])
    assert case.impact_type == "PORT" and case.evidence_text == quote
    assert case.evidence_sha256


@pytest.mark.parametrize(("category", "comment", "status"), [
    ("THIRD_PARTY_INTEGRATION", "We integrated F5-TTS into our captioning pipeline for recorded talks.", "verified"),
    ("REAL_WORLD_USAGE", "We use F5-TTS to generate audio descriptions for our events.", "verified"),
    ("ORDINARY_BUG_REPORT", "I get an installation error and cannot run the setup script.", "rejected"),
    ("REAL_WORLD_USAGE", "How can I use F5-TTS to generate descriptions for a live event?", "candidate"),
])
def test_issues_pr_excluded_and_comment_is_evidence(client, category, comment, status):
    row = {"number": 7, "title": "Use and integration", "comments": 1, "body": "Community discussion"}
    comment_url = ISSUE + "#issuecomment-100"

    def respond(req):
        if req.url.path.endswith("/issues"):
            return httpx.Response(200, json=[dict(row, number=8, pull_request={}), row])
        if req.url.path.endswith("/issues/7"):
            return httpx.Response(200, json=row)
        if req.url.path.endswith("/comments"):
            assert req.url.params["per_page"] == "5"
            return httpx.Response(200, json=[{"body": comment, "html_url": comment_url,
                                            "author_association": "NONE", "user": {"login": "developer"}}])
        pytest.fail(req.url)

    ctx, calls = client(respond, lambda _: {"document_id": comment_url,
                                           "impact_type": category, "evidence_text": comment})
    case, = github_issues.collect(ctx, PAPER, [UPSTREAM])
    assert case.verification_status == status and case.evidence_url == comment_url
    assert case.evidence_text == comment
    assert all("/8" not in call.url.path for call in calls)


@pytest.mark.parametrize(("card", "kind", "state"), [
    ("---\nbase_model: SWivid/F5-TTS\nbase_model_relation: adapter\n---\n", "ADAPTER", "verified"),
    ("---\nbase_model:\n- SWivid/F5-TTS\n- other/base\nbase_model_relation: merge\n---\n", "MODEL_MERGE", "verified"),
    ("---\nbase_model: [SWivid/F5-TTS]\nbase_model_relation: quantized\n---\n", "QUANTIZATION", "verified"),
    ("This is a port of [the model](https://huggingface.co/SWivid/F5-TTS) for MLX.", "PORT", "verified"),
    ("F5-TTS test card. No declared relationship.", "MODEL_DERIVATIVE", "candidate"),
])
def test_model_card_lineage(client, card, kind, state):
    def respond(req):
        if req.url.path == "/api/models":
            return httpx.Response(200, json=[{"id": "other/F5-TTS", "downloads": 13}] * 2)
        return httpx.Response(200, text=card if req.url.path.startswith("/other/") else "# Base model")

    ctx, calls = client(respond)
    case, = hf_derivatives.collect(ctx, PAPER, [{"platform": "models", "name": UPSTREAM}], ["F5-TTS"], set())
    assert case.impact_type == kind and case.verification_status == state
    assert case.details["publisher_relation"] == "third_party"
    assert len([r for r in calls if r.url.path.startswith("/other/")]) == 1


def test_same_huggingface_org_and_missing_card(client):
    def respond(req):
        if req.url.path == "/api/organizations/SWivid/overview":
            return httpx.Response(200, json={"name": "SWivid"})
        return httpx.Response(404)

    ctx, _ = client(respond)
    case = hf_derivatives.inspect(ctx, PAPER, UPSTREAM, "SWivid/adapter", {}, {"alias"}, None)
    assert case.details["publisher_relation"] == "original_organization"
    assert case.verification_status == "candidate"


def test_web_dedup_body_and_api_vs_production(client):
    quote = "Our F5-TTS API can be deployed in production as described in this example."
    html = f'<html><head><title>F5-TTS docs</title><meta property="og:site_name" content="Example">' \
           f'<meta property="article:published_time" content="2025-02-02"></head><body>' \
           f'<nav>Unrelated menu</nav><article>{quote} An authenticated endpoint is available publicly.</article></body></html>'

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [
                {"title": "Docs", "url": "https://example.com/api/?utm_source=search"},
                {"title": "Docs", "url": "https://example.com/api#page"},
                {"title": "Blocked", "url": "https://example.com/blocked"},
            ]})
        if req.url.path == "/extract":
            return httpx.Response(200, json={
                "results": [{"url": "https://example.com/api", "raw_content": quote +
                             " An authenticated endpoint is available publicly.",
                             "publisher": "Example", "published_date": "2025-02-02"}],
                "failed_results": [{"url": "https://example.com/blocked"}],
            })
        return httpx.Response(403)

    ctx, calls = client(respond, lambda _: {"document_id": "article", "impact_type": "PRODUCTION_DEPLOYMENT",
                                           "publisher_type": "company", "evidence_text": quote})
    docs, blocked = web_impact_search.collect(ctx, PAPER, "F5-TTS")
    assert docs.verification_status == blocked.verification_status == "candidate"
    assert blocked.published_at is None and not blocked.evidence_text
    assert docs.published_at == "2025-02-02"
    assert [json.loads(r.content)["query"] for r in calls if r.url.path == "/search"] == web_impact_search.search_queries("F5-TTS")
    extract, = [r for r in calls if r.url.path == "/extract"]
    assert json.loads(extract.content)["urls"] == ["https://example.com/api", "https://example.com/blocked"]
    assert [r.url.path for r in calls if r.url.host == "example.com"] == ["/blocked"]
    assert "Unrelated menu" not in web_impact_search.article(html)[-1]
    ctx.model.ask = lambda *_: {"document_id": "article", "impact_type": "PUBLIC_HOSTED_API",
                               "publisher_type": "company", "evidence_text": quote}
    assert web_impact_search.collect(ctx, PAPER, "F5-TTS")[0].verification_status == "verified"
    ctx.model.ask = lambda *_: {"document_id": "article", "impact_type": "PUBLIC_HOSTED_API",
                               "evidence_text": "The text of this quote does not exist on the site"}
    assert web_impact_search.collect(ctx, PAPER, "F5-TTS")[0].verification_status == "candidate"


def test_cache_age_refresh_and_original_time(client):
    first, calls = client(lambda _: httpx.Response(200, text="original"))
    url = "https://example.org/sample"
    reply = first.web.get(url, "test")
    fetched = first.web.last_fetched_at
    assert first.web.get(url, "test", cache_days=7).sha256 == reply.sha256
    assert first.web.last_fetched_at == fetched and len(calls) == 1
    refresh, calls = client(lambda _: httpx.Response(200, text="refreshed"), refresh=True)
    assert refresh.web.get(url, "test").data == b"refreshed"
    assert refresh.web.get(url, "test", cache_days=3).data == b"refreshed"
    assert len(calls) == 1
    with refresh.web.store.db:
        refresh.web.store.db.execute("UPDATE cache SET fetched_at='2000-01-01T00:00:00+00:00'")
    assert refresh.web.get(url, "test", cache_days=3)
    assert len(calls) == 2


def test_tavily_production_requires_publisher_metadata(client):
    url = "https://example.com/case"
    quote = "We deployed F5-TTS in production for the narration of our published accessibility material."
    body = quote + " The production workflow serves audio versions of our news and documentation."

    def respond(req):
        if req.url.path == "/search":
            return httpx.Response(200, json={"results": [{"title": "Case", "url": url}]})
        if req.url.path == "/extract":
            return httpx.Response(200, json={"results": [{"url": url, "raw_content": body}], "failed_results": []})
        return httpx.Response(200, text='<meta property="og:site_name" content="Example">'
                              '<meta property="article:published_time" content="2025-03-02">')

    ctx, calls = client(respond, lambda _: {"document_id": "article", "impact_type": "PRODUCTION_DEPLOYMENT",
                                           "publisher_type": "company", "evidence_text": quote})
    case, = web_impact_search.collect(ctx, PAPER, "F5-TTS")
    assert case.verification_status == "verified" and case.evidence_text == quote
    assert case.publisher == "Example" and case.published_at == "2025-03-02"
    assert case.details["body_source"] == "provider_extract"
    assert [r.url.path for r in calls if r.method == "GET"] == ["/case"]


def test_unified_old_format_stable_partial_and_console(client, tmp_path, monkeypatch):
    folder = tmp_path / "sample"
    folder.mkdir()
    files = {
        "representative_ranking": [{"selected": True, "paper": PAPER.model_dump(mode="json")}],
        "ecosystem": [{"selected": True, "target": PAPER.title, "platform": "GitHub", "name": UPSTREAM}],
        "adoption": [{"target": PAPER.title, "name": "dev/old", "type": "legacy"}],
        "coverage": {},
    }
    for name, value in files.items():
        (folder / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")
    (folder / "agent_decisions.jsonl").touch()

    ctx, _ = client(fork_response)
    ctx.settings.tavily_api_key = None
    works = ecosystem_impact.inputs(folder, ctx.web.store)
    assert works[0][2] == {"dev/old"}
    def unavailable(*_):
        raise RuntimeError("mock module failure")

    monkeypatch.setattr(github_issues, "collect", unavailable)
    first = ecosystem_impact.collect(folder, ctx, works, discover_missing=False)
    assert first["modules"]["github_issue"]["status"] == "failed"
    assert first["modules"]["web_article"]["status"] == first["modules"]["huggingface_model"]["status"] == "skipped"
    result = ecosystem_impact.collect(folder, ctx, works, only="github", discover_missing=False)
    assert len(result["cases"]) == 1
    assert result["cases"][0]["case_id"] == first["cases"][0]["case_id"]
    assert EcosystemImpactCase.model_validate(result["cases"][0]).verification_status == "verified"
    assert json.loads((folder / "adoption.json").read_bytes()) == files["adoption"]
    pytest.importorskip("fastapi")
    from citationscope import console
    monkeypatch.setattr(console, "root", tmp_path)
    assert console.result("sample")["ecosystem_impact"] == result


def test_suite_opt_in_and_failure_isolation(tmp_path, monkeypatch):
    from citationscope import experiments, paired, suite

    folder = tmp_path / "outputs" / "example"
    folder.mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["suite", "example"])
    calls = []

    def subprocess_run(args, *, check):
        calls.append((args[-2], check))
        return SimpleNamespace(returncode=1 if not check else 0)

    monkeypatch.setattr(suite.subprocess, "run", subprocess_run)
    monkeypatch.setattr(paired, "run", lambda _: {})
    monkeypatch.setattr(experiments, "run", lambda _: calls.append(("summarize", True)))
    suite.main()
    assert all(module != "citationscope.ecosystem_impact" for module, _ in calls)
    (folder / "manifest.json").write_text('{"scope":{"ecosystem_impact":{"enabled":true}}}', encoding="utf-8")
    calls.clear()
    suite.main()
    assert calls[0] == ("citationscope.ecosystem_impact", False)
    assert calls[-1] == ("summarize", True)
