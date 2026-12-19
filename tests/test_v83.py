from types import SimpleNamespace as NS
import pytest
from citationscope import v83
from citationscope.models import Paper


def test_official_profile():
    doc='<meta name="description" content="Ann Example, Fellow at University West."><body>Ann Example Fellow University West</body>'
    assert v83.ellis_claim(doc,"Ann Example")["affiliation"]=="University West"
    assert not v83.ellis_claim(doc,"Other Person")
    assert not v83.ellis_claim(doc.replace("Fellow","Scholar"),"Ann Example")
    assert not v83.ellis_claim(doc.split("<body>")[0],"Ann Example")


def test_numbered():
    page="Ann Example1, Jo Doe2\n1Dept, University West\n2University East"
    assert v83.numbered_byline(page,"ann example","university west")
    assert not v83.numbered_byline(page,"ann example","university east")
    assert not v83.numbered_byline(page+"\nAnn Example2","ann example","university west")


@pytest.mark.parametrize("text,action,ok",[
    ("AlphaNet [1] is a language model.","We retrain it on the sample corpus.",True),
    ("AlphaNet [1] is a language model.","We use it as a baseline.",True),
    ("AlphaNet [1] is a model with Beta.","We retrain it on the sample corpus.",False),
    ("AlphaNet [1] is a language model.","We might train it on the sample corpus.",False),
    ("AlphaNet [1] is a language model.","We train Beta on the sample corpus.",False),
    ("AlphaNet [1] is a language model.","We train it on the sample corpus [8].",False)])
def test_linked(text,action,ok):
    fact=NS(kind="ACTUAL_USE" if "use" in action else "BASELINE_RETRAINING",joint=False,evidence=["a","b"])
    row=dict(anchor="[1]",text=text,following=action,location="body")
    edge=NS(target=Paper(title="AlphaNet: Language modelling"))
    assert v83.linked_behavior(fact,row,edge,"current_actor_required")==ok
    assert not v83.linked_behavior(fact,dict(row,grouped=True),edge,"current_actor_required")
    fact.kind="METHOD_ADOPTION"
    assert not v83.linked_behavior(fact,row,edge,"current_actor_required")


def test_reopen_only_by_choice():
    step=dict(repair=dict(next="anchor:2",question="check result"),errors=["missing"],question="done")
    paths={"anchor:2":("anchor","x")}
    st=dict(alternatives=[dict(action="anchor:2")])
    assert not v83.reconsider(step,st,{})
    assert not v83.reconsider(dict(step,errors=[]),st,paths)
    assert not v83.reconsider(dict(step,repair=dict(next="finish")),st,paths)
    assert v83.reconsider(step,st,paths)["op"]=="read"


def test_single_global_order(tmp_path,monkeypatch):
    from citationscope import v7,v82
    monkeypatch.setattr(v7,"ROOT",tmp_path)
    calls=[]
    def ask(prompt,request):
        calls.append(request["count"])
        return {"ids":["x3","x1"]}
    dummy=NS(close=lambda:None)
    rt=NS(model=NS(settings=NS(model_copy=lambda **kw:None),ask=ask),
          ledger=NS(),web=NS(client=dummy),store=dummy)
    monkeypatch.setattr(v7,"Runtime",lambda:rt)
    t=dict(key="work",doi="doi",title="A study")
    v7.save(tmp_path/"work-snapshot.json",dict(target=t))
    pool=[dict(id="x"+str(i),paper=t,institution_hint=False,
               spans=[dict(text="example",grouped=False,location="body")]) for i in range(4)]
    v7.save(tmp_path/"work-shortlist.json",pool)
    (tmp_path/"screen").mkdir()
    for x in pool:
        v7.save(tmp_path/"screen"/("work-"+x["id"]+".json"),x)
    _,result=v82.order((t,dict(version="8.3",investigate=2,screen=4)))
    assert calls==[2] and result["selected"]==["x3","x1"]
