from types import SimpleNamespace as NS
from citationscope.v87 import settle,check,expand
from citationscope.models import Excerpt
from citationscope.locator import Location
import pytest

def test_claim_specific():
    pending={k:dict(kind="ACTUAL_USE",source=k,error="use_action_missing") for k in ["S1","S2"]}
    s=dict(errors=[],reviews=[[]],proposals=[dict(source="S1",kind="ACTUAL_USE")])
    settle(dict(pending=pending),s,dict(resolutions={k:dict(decision="correct",index=0) for k in pending},gaps=[]))
    assert list(s["resolved"])==["S1"] and s["errors"]==["open_claims"]

@pytest.mark.parametrize("gaps,error,ok",[([], "use_action_missing",True),(["conflict"],"use_action_missing",False),
                                          ([], "conflicting:subject",False),(None,"advantage_unresolved",False)])
def test_withdraw(gaps,error,ok):
    s=dict(errors=[])
    settle(dict(pending={"P":dict(error=error)}),s,dict(gaps=gaps,resolutions={"P":dict(decision="withdraw",
        reason="Only a general mention, no direct use.")}))
    assert bool(s["errors"])!=ok

def test_bind():
    quote="ZR-TEST [4] supplies a training corpus."
    b=NS(text=quote+" This resource is useful for training classifiers.",page=1,number=1,reference=False)
    loc=Location([Excerpt(quote=quote,context=quote,page=1,block=1,anchor="[4]",section="intro",span_id="a")],True,"")
    edge=NS(target=NS(title="ZR-TEST: Example",abstract=""))
    x=expand(loc,[b],edge)
    assert len(x)==1 and x[0].quote==b.text
    f=NS(kind="POSITIVE_EVALUATION",beneficiary="target",advantage=b.text[len(quote)+1:],joint=False)
    row=dict(text=b.text,link=x[0].probe_source,location="body")
    assert not check(f,row,edge,"advantage_unresolved","The referenced resource has explicit value.")
    assert check(f,row,edge,"advantage_unresolved","")
    assert check(f,dict(row,grouped=True),edge,None,"The list states a shared effect.")
    assert check(f,dict(row,link="named_use:a"),edge,None,"The list states a shared effect.")
    assert check(f,dict(row,text=b.text.replace("is useful","is not useful")),edge,None,"The text is negated.")
