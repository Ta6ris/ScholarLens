"""Fault injection relies only on mock transports and synthetic data."""
import httpx
import pytest

from citationscope.http import Web
from citationscope.llm import Model
from citationscope.models import Settings, Paper, Citation
from citationscope.store import Store
from citationscope.pilot import portfolio, score
from citationscope.analysis import priority
from citationscope.fulltext import try_links, known_links
from citationscope.scholarly import Scholarly
from test_citation_scope import pdf


@pytest.fixture
def store(tmp_path):
    db = Store(tmp_path, "test")
    yield db
    db.close()


def settings():
    return Settings(_env_file=None, openai_model="mock", openai_api_key="mock",
                    openai_requests_per_minute=0, model_retries=2)


@pytest.mark.parametrize("failure", ["timeout","429","broken_json","wrong_schema"])
def test_model_recovery(failure, store, monkeypatch):
    monkeypatch.setattr("citationscope.llm.time.sleep", lambda _:None)
    calls = []

    def respond(request):
        calls.append(request)
        content = '{"action":"accept","findings":[]}'
        if len(calls) == 1:
            if failure == "timeout":
                raise httpx.ReadTimeout("simulated")
            if failure == "429":
                return httpx.Response(429,headers={"Retry-After":"7"})
            content = "{" if failure == "broken_json" else "{}"
        return httpx.Response(200,json={"choices":[{"message":{"content":content}}]})

    model = Model(settings(), store, 2, httpx.MockTransport(respond))
    result = model.ask("citation_analysis", {})
    assert result["action"] == "accept"
    assert model.ask("citation_analysis", {}) == result
    assert model.ask("citation_analysis", {"different":True}) is None
    assert len(calls) == 2
    if failure == "429":
        assert store.events("llm")[0]["retry_after"] == 7


def test_auth_error_stops_attempts(store):
    model = Model(settings(), store, 5, httpx.MockTransport(lambda _:httpx.Response(401)))
    assert model.ask("citation_analysis", {}) is None
    assert model.ask("citation_analysis", {}) is None
    assert model.blocked and model.calls == 1


def test_wrong_version(store):
    transport = httpx.MockTransport(lambda _:httpx.Response(200,content=pdf("Unrelated quantum experiment", "Introduction", "No matching record.")))
    web = Web(store, 3, transport=transport)
    paper = Paper(title="The structural effects of acoustic features on recognition", arxiv_id="2401.12345")
    tried = {}
    assert not try_links(paper,known_links(paper),Scholarly(web,settings()),tried)[0]
    assert "empty_or_version_mismatch" in tried.values()


def test_resume_after_interruption(store):
    store.put("analysis_plan", ["E-pending"])
    store.put("active_task", {"id":"E-pending"})
    other = Store(store.directory,store.run)
    completed,_ = other.read_evidence()
    assert other.get("active_task")["id"] in set(other.get("analysis_plan")) - completed.keys()
    other.close()


def test_missing_metrics_and_diversity():
    row = dict(resources=[], score=.8,homepage_match=True,contribution_signal_quote="source")
    score(row,[dict(technical=True,located=True)],[],{})
    assert row["signals"]["ecosystem"] is None
    assert row["investigation"] == round(.45*(30/35)+.55*.85,5)
    options = [dict(investigation=n,domain=d,mature=m) for n,d,m in [
        (.95,"A",False),(.94,"A",False),(.84,"B",True)]]
    assert options[2] in portfolio(options,2)


def test_verifier_must_match_label_and_exact_text():
    from citationscope.models import Finding, Kind
    from citationscope.audit import agrees
    finding = Finding(label=Kind.ADOPTION, span_id="S1", quote="We use the network from [2].",
                      reason="Direct use", confidence=.9)
    assert agrees({"label":"METHOD_ADOPTION","proof":"We use the network"},finding)
    assert not agrees({"label":"METHOD_ADOPTION","proof":"We use another method"},finding)
    assert not agrees({"label":"METHOD_EXTENSION","proof":"We use the network"},finding)


def test_split_independent_dataset_credit_and_exclude_time_range():
    from citationscope.locator import named_usage, numeric_setting
    target = Paper(title="ABC-TTS: A speech model")
    body = "We use ABC-TTS (Li et al. 2020) to generate speech from D (Smith et al. 2015)."
    assert named_usage(body, target) == body.split(" (Smith")[0]
    assert not named_usage(body.replace("2020", "2020; Doe 2021"), target)
    assert numeric_setting("Time [45-90] min", "[45-90]")
    assert numeric_setting("[2, 2, 4, 4] layers", "[2, 2, 4, 4]")
    assert not numeric_setting("Early work [45-90]", "[45-90]")


def test_version_binding():
    from citationscope.gaps import version,plan
    from citationscope.models import ReferenceMatch
    target = Paper(title="A method",arxiv_id="2410.06885",year=2025)
    ref = ReferenceMatch(reference_id="1",method="arxiv_id",text="arXiv:2410.06885v2.",page=8,year_key="2024")
    result = version(target,ref)
    assert result["same_version_family"] and "年份" in plan([],result)[0]
    assert not version(target,ref.model_copy(update={"text":"arXiv:2410.068859"}))["same_version_family"]


def test_distinct_action_and_mixed_citations():
    from citationscope.locator import named_usage,model_alias
    target = Paper(title="SciEval: A benchmark")
    assert model_alias(target)=="SciEval"
    assert named_usage("We use SciEval [3] and test on D [5].",target)=="We use SciEval [3]"
    assert not named_usage("We use SciEval [3,4] and test on D [5].",target)


def test_frozen_plan():
    e = Citation(target=Paper(title="Paper A"),paper=Paper(title="Paper B"),relations=[])
    from citationscope.analysis import freeze
    second = e.model_copy(update={"paper":Paper(title="New study",doi="10.1111/test")})
    scores={e.evidence_id:{"score":2},second.evidence_id:{"score":1}}
    assert freeze([second,e],scores,1,[]) == [e.evidence_id]



def test_production_keeps_probes_while_evaluation_excludes_them(store):
    from types import SimpleNamespace
    from citationscope.models import Scope
    from citationscope.pilot import trial
    target = Paper(title="A new architecture",doi="10.1111/abc")
    probe = Paper(title="Study on speech",doi="10.1111/def")
    unseen = Paper(title="Independent data",doi="10.1111/ghi")
    row = dict(paper=target.model_dump(),key=target.key,score=.8,mature=True,homepage_match=True,
               contribution_signal_quote="",domain="speech")
    store.put("pilot:"+target.key,dict(resources=[],counts={},pool=[
        (p.model_dump(),["test"]) for p in (probe,unseen)],probes=[
            dict(paper=probe.model_dump(),technical=True,located=True,positive=True)]))
    trial([row],Scope(scholar="Example",pilot_works=1,representatives=1),
          SimpleNamespace(web=SimpleNamespace(store=store)))
    cohort = store.get("candidate:"+target.key)
    assert [e["paper"]["doi"] for e in cohort["holdout"]]==[unseen.doi]
    assert cohort["sample"][0]["paper"]["doi"]==probe.doi
