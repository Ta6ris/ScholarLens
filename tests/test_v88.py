from types import SimpleNamespace as NS
import pytest
from citationscope.v88 import check, narrow, settle

@pytest.mark.parametrize("kind,ok",[("METHOD_ADOPTION",False),("METHOD_EXTENSION",False),("PROTOCOL_REUSE",True)])
def test_setup(kind,ok):
    row=dict(text="We use the XX-TEST [7] as the baseline and adopt its training setup.",location="body",anchor="[7]")
    edge=NS(target=NS(title="XX-TEST: Example",abstract=""))
    assert (check(NS(kind=kind,joint=False),row,edge,"specific_resource_missing","") is None)==ok

def test_not_dataset():
    assert check(NS(kind="DATASET_REUSE"),dict(text="We confirm its effectiveness on multiple benchmarks."),None,None,"")

def test_narrow():
    parent=dict(text="Original.")
    vis=dict(S1=dict(text="Original. Another sentence.",link="continuation:1"))
    _,new=narrow(dict(kind="ACTUAL_USE",source="S1"),vis,NS(fragments={"1":parent}))
    assert new["S1"]==parent and new!=vis

@pytest.mark.parametrize("kind,gap,ok",[("BACKGROUND_MENTION",[],False),("METHOD_EXTENSION",[],True),("METHOD_EXTENSION",["conflict"],False)])
def test_close(kind,gap,ok):
    s=dict(errors=[])
    settle(dict(records={"x":{"kind":kind}}),s,dict(optional=["extra score"],gaps=gap))
    assert bool(s["errors"])!=ok
