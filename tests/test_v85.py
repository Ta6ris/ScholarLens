from types import SimpleNamespace as NS
from dataclasses import replace
import pytest
from citationscope import v85
from citationscope.fulltext import Block
from citationscope.locator import Entry
from citationscope.models import Paper


def test_reference_identity():
    t=Paper(title="AlphaNet: A Comprehensive Study of Sound",year=2020,authors=[dict(name='John Smith')])
    a=Entry(None,"smith","2020a","John Smith. 2020a. "+t.title+". Venue, pages 1–10.",2)
    b=replace(a,year="2020b",text=a.text.replace("2020a","2020b"))
    assert len(v85.duplicate_refs([a,b],t))==2
    assert not v85.duplicate_refs([a,replace(b,text=b.text+" Another study.")],t)
    assert not v85.duplicate_refs([a,replace(b,number=3)],t)
    assert not v85.duplicate_refs([a,replace(b,year="2020a")],t)


def test_appendix():
    rows=[Block(1,i,"References",s,True,(0,0,1,1)) for i,s in enumerate(
            ["citation","citation","citation","A Training Details","We train a model."])]
    assert [x.reference for x in v85.appendix(rows)]==[True]*3+[False]*2
    assert rows[-1].reference


def test_org():
    person=NS(name="John Smith",affiliations=["Example University"])
    assert v85.byline_org(person,dict(name=person.name,affiliation="University of Example"))
    assert not v85.byline_org(person,dict(name="Other",affiliation="University of Example"))
    assert not v85.byline_org(person,dict(name=person.name,affiliation="University of Example City"))


@pytest.mark.parametrize("s,valid",[
    ("AlphaNet [2] was adopted as the backbone for our model.",True),
    ("AlphaNet [2] might be adopted as the backbone for our model.",False),
    ("AlphaNet [2] is not adopted as the backbone for our model.",False),
    ("BetaNet [2] was adopted as the backbone for our model.",False),
    ("AlphaNet [2] is used as the baseline for our experiments.",False)])
def test_passive(s,valid):
    f=NS(kind="METHOD_ADOPTION",joint=False,clause=s)
    row=dict(text=s,anchor="[2]",location="body",grouped=False)
    edge=NS(target=Paper(title="AlphaNet: Learning"))
    assert (v85.explicit_action(f,row,edge,"current_actor_required") is None)==valid
    assert v85.explicit_action(f,dict(row,grouped=True),edge,"current_actor_required")
    assert v85.explicit_action(f,row,edge,"negated_or_hypothetical")
