from types import SimpleNamespace as NS
import pytest
from test_research_harness_v5 import EDGE, archived, settings
from citationscope import v61 as v
from citationscope.store import Store
from citationscope.v6_pair import Ledger
import sqlite3


def row(text,group=False):
    return dict(text=text,document_id="v",anchor="[9]",grouped=group,location="body",page=1,evidence_id="b")


def test_ids():
    a={"S2":row("One distinctive phrase here.")}
    for value in ("[S2]","One distinctive phrase","S2: One distinctive phrase"):
        assert v.identify(value,a,"v")["id"]=="S2"
    for value in ("S1","S2: Incorrect quote here","One ... here","unrelated text within"):
        with pytest.raises(ValueError):
            v.identify(value,a,"v")
    with pytest.raises(ValueError):
        v.identify("S2",a,"old")
    with pytest.raises(ValueError):
        v.identify("One distinctive phrase",{**a,"S3":a["S2"]},"v")
    assert v.schema({},[])["properties"]["facts"]["maxItems"]==0


def fact(kind="ACTUAL_USE",**kw):
    return v.Fact(kind=kind,statement="A specific use for tagging",evidence=["S1"],**kw)


@pytest.mark.parametrize("text,kind,valid",[
 ("We utilize SigmaNet [9] to tag new data.","ACTUAL_USE",True),
 ("We will use SigmaNet [9] to tag data.","ACTUAL_USE",False),
 ("They use SigmaNet [9] for tagging.","ACTUAL_USE",False),
 ("We do not use SigmaNet [9] for tagging.","ACTUAL_USE",False),
 ("We compare SigmaNet [9] but use Other for tagging.","ACTUAL_USE",False),
 ("We compare SigmaNet [9].","BENCHMARK_COMPARISON",True),
 ("We trained SigmaNet [9] for tagging.","BASELINE_RETRAINING",True),
 ("We compare SigmaNet [9].","BASELINE_RETRAINING",False),
 ("We follow the same protocol as SigmaNet [9].","BENCHMARK_COMPARISON",False),
 ("We follow the same protocol as SigmaNet [9].","PROTOCOL_REUSE",True),
 ("We adopt SigmaNet [9] as backbone.","METHOD_ADOPTION",True),
 ("We adopt SigmaNet [9] as backbone.","METHOD_EXTENSION",False)])
def test_support(text,kind,valid):
    assert (v.support(fact(kind),row(text),EDGE) is None)==valid


def test_binding():
    anchor=row("We adopt SigmaNet [9] as backbone.")
    edge=NS(target=NS(title="SigmaNet: Graph methods",key="t"),paper=NS(key="c"),evidence_id="i")
    idx=NS(bound={"b":NS(quote=anchor["text"],anchor="[9]")},digest="v")
    assert v.conflict(row("OtherNet [9] uses graphs."),edge,True,idx)
    assert not v.conflict(anchor,edge,True,idx)
    assert v.support(fact(),{**anchor,"grouped":True},edge)
    assert not v.support(fact(clause=anchor["text"]),{**anchor,"grouped":True},edge)
    pool={"S1":anchor,"S2":dict(row("OtherNet uses something."),evidence_id="o")}
    def admit(order):
        state=dict(records={},revisions=[],rejected=[])
        raw=dict(fact("METHOD_ADOPTION").model_dump(),evidence=order)
        assert not v.accept(raw,state,pool,idx,True,edge)[0]
        return list(state["records"])
    assert admit(["S1","S2"])==admit(["S2","S1"])


def test_query():
    path={"search_document":("search_document","")}
    a=dict(op="read",where="search_document",question="Which model?",query="Graph")
    assert v.command(a,path,[])==("search_document","Graph")
    for x,used in [(dict(a,query="keyword"),[]),(a,[["search_document","graph"]])]:
        with pytest.raises(ValueError):
            v.command(x,path,used)


def test_runtime(tmp_path):
    st=Store(tmp_path,"run")
    doc,blocks=archived(st)
    good=fact("METHOD_ADOPTION").model_dump()
    bad=dict(good,evidence=["unbound quotation text"])
    replies=[dict(facts=[good,bad],next=dict(op="finish")),dict(corrections={})]
    model=NS(store=st,settings=settings("V6.1"),ask=lambda *a:replies.pop(0),calls=0,budget=12)
    for _ in range(2):
        v.investigate(EDGE,None,model,doc,blocks,{},"fixture")
    result=st.get("research:"+EDGE.evidence_id)
    assert len(result["claims"])==1 and result["stop"]=="PARTIAL" and not replies
    st.close()


def test_budget(tmp_path):
    t=Ledger(tmp_path,"test",10)
    t.total_cap=96
    with sqlite3.connect(t.path) as db:
        db.executemany("insert into calls(arm,at,status) values (?,0,'reserved')",[(str(i),) for i in range(96)])
    with pytest.raises(RuntimeError):
        t.reserve()


@pytest.mark.parametrize("limit",[True,False])
def test_interrupt(tmp_path,limit):
    st=Store(tmp_path,"interrupt")
    doc,blocks=archived(st)
    replies=[dict(facts=[fact("METHOD_ADOPTION").model_dump()],
                  next=dict(op="read",where="read_context:S1",question="Any modification?")),None]
    model=NS(store=st,settings=settings("V6.1"),ask=lambda *a:replies.pop(0),calls=int(limit),budget=1)
    v.investigate(EDGE,None,model,doc,blocks,{},"fixture")
    result=st.get("research:"+EDGE.evidence_id)
    assert len(result["claims"])==1 and result["stop"]==("BUDGET" if limit else "TECHNICAL")
    st.close()


def test_fix_success(tmp_path):
    st=Store(tmp_path,"fix")
    doc,blocks=archived(st)
    raw=dict(fact("METHOD_ADOPTION").model_dump(),evidence=["We adopt ... [4]"])
    replies=[dict(facts=[raw],next=dict(op="finish")),dict(corrections={"0":["S1"]})]
    model=NS(store=st,settings=settings("V6.1"),ask=lambda *a:replies.pop(0),calls=0,budget=12)
    v.investigate(EDGE,None,model,doc,blocks,{},"fixture")
    result=st.get("research:"+EDGE.evidence_id)
    assert len(result["steps"])==1 and result["steps"][0]["recovered"]==[0]
    assert settings("V6").harness_version!=model.settings.harness_version
    st.close()
