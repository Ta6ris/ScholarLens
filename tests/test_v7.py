from types import SimpleNamespace as NS
import pytest
import httpx
from citationscope import v7
from citationscope.models import Paper,Author


def paper(title="Method",doi="10.1/x",year=2024):
    return Paper(title=title,year=year,doi=doi,authors=[Author(name="A Person")])


def test_identity_and_paging():
    pool,raw=[],[]
    t=paper()
    for page in range(2):
        v7.ingest(t,[t],[paper("Alias"),paper("Method","10.1/y"),paper("New","10.1/z")],
                  pool,str(page),60,"2023-01-01",raw)
    assert len(pool)==1 and pool[0]["sources"]==["0","1"]
    assert sum(r["reason"]=="target_mirror" for r in raw)==4
    v7.ingest(t,[t],[],pool,"down",60,"2023-01-01",raw)
    assert len(pool)==1


def test_budget_on_resume(tmp_path):
    path=tmp_path/"a"
    m=v7.Ledger(path)
    m.relation="one"
    for _ in range(12):
        m.reserve("model","service")
    again=v7.Ledger(path)
    again.relation="one"
    with pytest.raises(httpx.RequestError):
        again.reserve("model","service")
    again.relation="other"
    again.reserve("model","service")
    assert again.count("model")==13 and again.count("http")==0


def test_version_rebinding_and_screen():
    idx=NS(digest="b",bound=dict.fromkeys("abcdef"),fragments={i:dict(text=i,section="methods") for i in "abcdef"})
    s=[dict(version="a",span_id="f",text="f")]
    assert {"text":"f","section":"methods"} not in v7.first_screen(idx,s)
    s[0]["version"]="b"
    assert v7.first_screen(idx,s)[0]["text"]=="f"


def test_actions():
    a=dict(op="inspect",ids=["C01","C01"],reason="test")
    assert not v7.menu_valid(a,["C01"],3,{})
    a["ids"]=["C02"]
    assert not v7.menu_valid(a,["C01"],3,{})
    assert not v7.menu_valid(a,["C02"],3,{},True)
    assert v7.action_key(dict(mode="behavior_search",query="A Study"))==v7.action_key(
        dict(mode="behavior_search",query="a study"))
    assert v7.menu_valid(dict(op="finish",remaining_gap="no data",reason="stop"),[],2,{})


def test_stop_and_expand(tmp_path,monkeypatch):
    p=tmp_path/"branch"
    b=dict(actions=[],growth=[],material={},extra=[],stop="",pending=[],read=[])
    d=dict(pool=[dict(id="C01")],order=["C01"],ranking=[])
    rt=NS(ledger=NS(count=lambda k:0))
    replies=iter([dict(op="expand",mode="next_page",reason="missing"),
                  dict(op="finish",reason="insufficient",remaining_gap="unresolved")])
    monkeypatch.setattr(v7,"decide",lambda *args:next(replies))
    monkeypatch.setattr(v7,"material",lambda rt,d,x:x.update(spans=[],doc=None))
    def act(b,path,a,shown):
        b["actions"].append(dict(action=a))
        if a["op"]=="finish":
            b["stop"]="finish"
    v7.adaptive(rt,d,b,p,lambda *args:None,act,lambda b:[])
    assert b["growth"][0]["previewed"]==["C01"] and b["stop"]=="finish" and not b["read"]


def test_no_document_recovery_without_model(tmp_path,monkeypatch):
    monkeypatch.setattr(v7,"ROOT",tmp_path)
    v7.save(tmp_path/"manifest.json",dict(reader="test"))
    d=dict(key="synthetic",target=paper().model_dump())
    x=dict(id="C01",paper=paper("Study","10.1/z").model_dump(),sources=["graph"],
           overlap="",origin="initial",doc=None,spans=[])
    rt=NS(ledger=NS(rows=[],count=lambda k:0,relation=""),model=NS(blocked=False))
    first=v7.deep(rt,d,x)
    assert first["stop"]=="NO_DOCUMENT" and not first["B"]
    assert v7.deep(rt,d,x)==first



def test_group_reuse_and_scenarios(monkeypatch,tmp_path):
    d=dict(key="generic",target=paper().model_dump(),ranking=["C01","C02","C03"],
           order=["C01","C02","C03"],pool=[dict(id="C0"+str(i),spans=[],doc=None,
                paper=paper("Paper "+str(i),"10.1/test"+str(i)).model_dump(),
                sources=["graph"],origin="initial",overlap="") for i in range(1,4)])
    monkeypatch.setattr(v7,"ROOT",tmp_path)
    v7.save(tmp_path/"manifest.json",dict(reader="test"))
    monkeypatch.setattr(v7,"prepare",lambda *args:d)
    monkeypatch.setattr(v7,"decide",lambda *a:dict(op="inspect",ids=d["ranking"],reason="fixed"))
    def runtime():
        return NS(ledger=v7.Ledger(tmp_path/"req"),model=NS(blocked=False),
                  web=NS(client=NS(close=lambda:None)),store=NS(db=NS(close=lambda:None)))
    monkeypatch.setattr(v7,"Runtime",runtime)
    v7.experiment(runtime(),"generic","e1")
    assert len(list((tmp_path/"relations").glob("*.json")))==3
    assert v7.read(tmp_path/"generic-M2.json")["read"]==v7.read(tmp_path/"generic-M1.json")["read"]


def test_report_refuses_unbacked_praise():
    from citationscope.v7_report import evaluate
    with pytest.raises(AssertionError):
        evaluate(dict(B=True,A=False,claims=[]))


def test_scene_selection_and_duplicate_id():
    idx=NS(digest="a",bound={"p":1,"q":2},fragments={i:dict(text=i,section="experiment") for i in "pq"})
    spans=[dict(version="a",span_id=i,text=i) for i in "qpq"]
    assert [x["text"] for x in v7.first_screen(idx,spans)]==["q","p"]
    assert not v7.menu_valid(dict(op="expand",mode="behavior_search",query="<query>",reason="test"),
                             [],3,{"behavior_search":True})


def test_missing_acronym_is_not_a_new_work():
    p=paper("A Method for Verifying Linked Document Records")
    q=paper("DOC: A Method for Verifying Linked Document Records","10.1/y")
    assert v7.identical(p,q)
    assert not v7.identical(p,q.model_copy(update={"authors":[Author(name="Other Name")]}))
