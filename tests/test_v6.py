from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx
import pytest

from test_research_harness_v5 import EDGE, archived, settings
from citationscope import v6
from citationscope.store import Store
from citationscope.v6_pair import Ledger, costs
from citationscope.v6_audit import audit, V


def fact(**kw):
    return dict({"kind":"METHOD_ADOPTION","statement":"The authors adopt the graph algorithm.","evidence":["S1"]},**kw)


def execute(tmp_path, replies):
    store=Store(tmp_path,"mock")
    doc,blocks=archived(store)
    calls=[]
    def ask(name,packet):
        assert name=="facts_v6"
        calls.append(packet)
        return replies.pop(0)
    model=SimpleNamespace(settings=settings("V6"),store=store,ask=ask,calls=0,budget=12)
    for _ in range(2):
        v6.investigate(EDGE,None,model,doc,blocks,{},"graph algorithm")
    out=store.get("research:"+EDGE.evidence_id)
    store.close()
    return out,calls


def test_one_round_and_partial(tmp_path):
    out,calls=execute(tmp_path,[dict(facts=[fact(),fact(evidence=["S99"]),{}],next=dict(op="finish"))])
    assert len(calls)==len(out["claims"])==1
    assert out["stop"]=="FINISHED" and out["steps"][0]["progress"]=="FINISH"
    assert "evidence:unseen_or_version" in out["issues"]
    assert out["identity"]=="unknown" and out["claims"][0]["finding_id"]


def test_repair(tmp_path):
    out,calls=execute(tmp_path,[dict(facts=[fact()],next={}),dict(next={"op":"finish"})])
    assert len(calls)==2 and len(out["steps"])==len(out["claims"])==1


def test_no_spin(tmp_path):
    out,_=execute(tmp_path,[dict(facts=[fact(statement="reworded "+str(i),evidence=["XX"])],
                                 next=dict(op="read",where="bad")) for i in range(2)])
    assert out["stop"]=="NO_PROGRESS" and "blocked" in str(out["issues"])


def test_resource_survives(tmp_path):
    out,_=execute(tmp_path,[dict(facts=[fact(kind="COMPONENT_REUSE")],next=dict(op="read",where="read_context:S1")),None])
    assert out["stop"]=="MODEL_ERROR" and out["claims"][0]["kind"]=="COMPONENT_REUSE"
    assert not out["claims"][0].get("finding_id")


def test_attribution_and_versions():
    def check(text,group=False,version="a",**kw):
        span=SimpleNamespace(anchor="[4]",location="body",quote=text,marker_grouped=group)
        return v6.check(v6.Fact(**fact(**kw)),{"S1":dict(evidence_id="id",document_id=version)},
                        SimpleNamespace(bound={"id":span},digest="a"),True)
    assert check("We compare against the original [4].")
    assert check("We use the graph model [4].",version="b")
    assert check("Our system outperforms [4].",kind="POSITIVE_EVALUATION",beneficiary="target",advantage="outperforms")
    assert check("We use the same protocol as [4].")
    assert not check("We use the same protocol as [4].",kind="PROTOCOL_REUSE")
    text="We adopt the first model [4] but compare against another [5]."
    assert check(text,True)
    assert not check(text,True,clause="We adopt the first model [4]")


def test_cap(tmp_path):
    def try_one(_):
        t=Ledger(tmp_path,"a",10,httpx.MockTransport(lambda r:httpx.Response(503)))
        t.interval=0
        try:
            t.handle_request(httpx.Request("GET","https://example.org"))
        except RuntimeError as e:
            assert "cap" in str(e)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(try_one,range(15)))
    assert len(costs(tmp_path))==12


def test_read_only():
    with pytest.raises(ValueError):
        audit(V)


def test_reject_then_correct(tmp_path):
    out,_=execute(tmp_path,[dict(facts=[fact(evidence=["S999"])],next=dict(op="read",where="read_context:S1")),
                            dict(facts=[fact()],next=dict(op="finish"))])
    assert len(out["claims"])==1 and out["steps"][0]["added"]
    assert out["steps"][1]["action"]=="finish"


def test_global_reservations_and_restart(tmp_path):
    import sqlite3
    t=Ledger(tmp_path,"other",10)
    with sqlite3.connect(t.path) as db:
        db.executemany("insert into calls(arm,at,status) values (?,0,'reserved')",
                       [(str(n//12),) for n in range(192)])
    with pytest.raises(RuntimeError,match="cap"):
        Ledger(tmp_path,"new",10).reserve()


def test_two_stores_no_response_reuse(tmp_path):
    from citationscope.llm import Model
    requests=[]
    def serve(request):
        requests.append(1)
        return httpx.Response(200,json={"choices":[{"message":{"content":'{"ok":true}'}}]})
    for branch in ["V5","V6"]:
        store=Store(tmp_path/branch,"sample")
        model=Model(settings(branch),store,2,httpx.MockTransport(serve))
        assert model.ask("relation_research",{})==model.ask("relation_research",{})
        assert len(store.events("model_cache"))==1
        store.close()
    assert len(requests)==2


def test_duplicate_evidence_preserves_single_work(tmp_path):
    out,_=execute(tmp_path,[dict(facts=[fact(),fact(statement="Same claim in other words.")],
                                  next=dict(op="finish"))])
    assert len(out["claims"])==1 and "duplicate_fact" in out["issues"]


def test_no_experiment_fields_in_prompt():
    from importlib.resources import files
    from citationscope.v6_pair import IDS
    import inspect
    code=inspect.getsource(v6)+files("citationscope.prompts").joinpath("facts_v6.md").read_text()
    assert not any(i in code for i in IDS)
    assert "kaiyu-" not in code and "historical_label" not in code
