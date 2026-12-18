import json

import httpx
import pytest
from pydantic import SecretStr

from citationscope.http import Web
from citationscope.models import Settings
from citationscope.retrieval import Retrieval
from citationscope.scholarly import Scholarly
from citationscope.store import Store
from citationscope.web_search import Tavily


@pytest.fixture
def make_provider(tmp_path, monkeypatch):
    monkeypatch.setattr("citationscope.http.time.sleep", lambda _: None)
    active = []

    def create(respond, **web_options):
        store = Store(tmp_path, "tavily-test")
        calls = []

        def send(request):
            assert request.method == "POST"
            assert request.headers["Authorization"] == "Bearer test-token"
            assert "test-token" not in str(request.url) and b"test-token" not in request.content
            calls.append(request)
            return respond(request)

        web = Web(store, 20, transport=httpx.MockTransport(send), **web_options)
        active.append((web, store))
        return Tavily(web, SecretStr("test-token")), calls

    yield create
    for web, store in active:
        web.client.close()
        store.close()


def test_search_normalization_budget_and_body_cache(make_provider):
    def respond(request):
        payload = json.loads(request.content)
        assert payload["max_results"] == 1
        assert payload["include_raw_content"] is False
        return httpx.Response(200, json={"results": [{
            "title": payload["query"], "content": "Discovery snippet.", "score": 0.82,
            "url": "https://example.org/project/?utm_source=search#top",
        }, {"title": "Extra", "url": "https://example.org/extra"}]})

    provider, calls = make_provider(respond)
    first = provider.search("one", 1)
    second = provider.search("two", 1)
    assert first.results == [{"title": "one", "description": "Discovery snippet.",
                              "score": 0.82, "url": "https://example.org/project"}]
    assert second.results[0]["title"] == "two"
    assert provider.search("one", 1).provenance == first.provenance
    assert len(calls) == 2
    assert "test-token" not in json.dumps(provider.web.store.events("http"))

    with provider.web.store.db:
        provider.web.store.db.execute("UPDATE cache SET fetched_at='2000-01-01T00:00:00+00:00'")
    assert provider.search("one", 1).status == "SUCCESS"
    assert len(calls) == 3


def test_extract_partial_failure_and_snapshot_cache(make_provider):
    first, second = "https://example.org/a", "https://example.org/b"

    def respond(request):
        assert request.url.path == "/extract"
        assert json.loads(request.content)["urls"] == [first, second]
        return httpx.Response(200, json={"results": [
            {"url": first, "raw_content": "Original body.", "published_date": "2025-02-01"},
            {"url": "https://unrequested.org/", "raw_content": "Unrelated body."},
        ], "failed_results": [{"url": second, "error": "could not extract"}]})

    provider, calls = make_provider(respond)
    result = provider.extract([second, first, first])
    assert set(result.pages) == {first}
    assert result.errors == {second: "extract_failed"}
    page = result.pages[first]
    assert page.text == "Original body."
    assert page.published_at == "2025-02-01"
    assert (provider.web.store.directory / page.snapshot[0].file).read_bytes() == b"Original body."
    assert provider.extract([first, second]).pages[first].snapshot == page.snapshot
    assert len(calls) == 1


@pytest.mark.parametrize(("mode", "expected", "attempts"), [
    (401, "AUTH_REQUIRED", 1), (429, "RATE_LIMITED", 1),
    (503, "SOURCE_UNAVAILABLE", 2), ("timeout", "TIMEOUT", 2),
    ("network", "SOURCE_UNAVAILABLE", 2), ("invalid", "PARSE_ERROR", 1),
])
def test_search_failures(make_provider, mode, expected, attempts):
    def respond(request):
        if mode == "timeout":
            raise httpx.ReadTimeout("timeout", request=request)
        if mode == "network":
            raise httpx.ConnectError("unavailable", request=request)
        if mode == "invalid":
            return httpx.Response(200, json={"results": None})
        return httpx.Response(mode)

    provider, calls = make_provider(respond)
    assert provider.search("example").status == expected
    assert len(calls) == attempts


def test_extract_request_failure_preserves_all_pending_urls(make_provider):
    provider, calls = make_provider(lambda _: httpx.Response(403))
    urls = ["https://example.org/a", "https://example.org/b"]
    result = provider.extract(urls)
    assert not result.pages
    assert result.errors == dict.fromkeys(urls, "http_403")
    assert len(calls) == 1


def test_public_profile_search_uses_shared_provider(make_provider):
    provider, calls = make_provider(lambda _: httpx.Response(200, json={"results": [
        {"title": "Official profile", "url": "https://example.edu/profile", "content": "Profile lead"},
    ]}))
    settings = Settings(_env_file=None, tavily_api_key="test-token")
    tools = Retrieval(Scholarly(provider.web, settings))
    assert tools.catalog("search_public_web")["tavily"]["available"]
    assert tools.search("tavily", "author profile", operation="search_public_web").status == "SUCCESS"
    settings.tavily_api_key = None
    assert tools.search("tavily", "author profile", operation="search_public_web").status == "AUTH_REQUIRED"
    assert not tools.catalog("search_public_web")["tavily"]["available"]
    assert len(calls) == 1
