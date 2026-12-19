from types import SimpleNamespace as NS
import pytest
from citationscope import v84, v66
from citationscope.models import Paper
from citationscope.v7 import read,save

edge=NS(target=Paper(title="AlphaNet: Methods"))


@pytest.mark.parametrize("text,valid",[
    ("We evaluate our model on AlphaNet [1] and Beta [2].",True),
    ("We test our system on Beta [2] and AlphaNet [1].",True),
    ("We do not test our system on Beta [2] and AlphaNet [1].",False),
    ("We test our system on Beta [1] and AlphaNet [2].",False),
    ("They evaluate our system on AlphaNet [1] and Beta [2].",False),
    ("AlphaNet [1] and Beta [2] excel.",False)])
def test_shared(text,valid):
    f=NS(kind="ACTUAL_USE",joint=True,clause=text,evidence=["S1"])
    r=dict(text=text,location="body",grouped=True,anchor="[1]")
    assert v84.shared_use(f,r,edge)==valid
    f.kind="POSITIVE_EVALUATION"
    assert not v84.shared_use(f,r,edge)


def test_training():
    q="We retrained it on the Sample [8] corpus."
    text="AlphaNet [2] is a learning-based conversational agent for mobile devices."
    a=dict(text=text,evidence_id="a",anchor="[2]",location="body",document_id="d",paragraph_id=4)
    b=dict(a,text=text+" "+q,context_of="a",same_block=True,page=1,evidence_id="b")
    idx=NS(digest="d",bound={"a":True})
    outcome=dict(id="S2",quote=q)
    v=dict(S1=a,S2=b)
    assert v66.bind_outcome("S1",outcome,v,idx,dataset=True)["quote"]==q
    with pytest.raises(ValueError):
        v66.bind_outcome("S1",outcome,v,idx)
    f=NS(kind="BASELINE_RETRAINING",joint=False,evidence=["S1","S2"])
    assert v84.adjacent_use(f,dict(a,following=q),edge,"current_actor_required")
    assert not v84.adjacent_use(f,dict(a,following=q,grouped=True),edge,"current_actor_required")
    bad=dict(a,text="AlphaNet [2] is a model based on AnotherModel.",following=q)
    assert not v84.adjacent_use(f,bad,edge,"current_actor_required")
    b["paragraph_id"]=5
    with pytest.raises(ValueError):
        v66.bind_outcome("S1",outcome,v,idx,dataset=True)


def test_receipt_once():
    st=dict(records={})
    m=NS(calls=2,budget=5)
    step=dict(proposals=[dict(kind="ACTUAL_USE")],reviews=[["missing"]])
    assert not v84.review_close(st,step,1,m)
    assert v84.review_close(st,step,3,m)
    assert not v84.review_close(st,step,2,m)
    assert not v84.review_close(dict(records={}),dict(step,reviews=[[]]),4,m)


def test_one_pass(tmp_path,monkeypatch):
    calls=[]
    def ask(prompt,request):
        calls.append(prompt)
        return dict(ids=["2","1"],reasons=["x","y"],contributions=["dataset: shared resource"])
    close=NS(close=lambda:None)
    rt=NS(web=NS(client=close),store=close,ledger=NS(),
          model=NS(ask=ask,settings=NS(model_copy=lambda **kw:None)))
    monkeypatch.setattr(v84.core,"Runtime",lambda:rt)
    monkeypatch.setattr(v84.core,"ROOT",tmp_path)
    t=dict(doi="d",key="X",title="Study",abstract="Research")
    rows=[dict(id=str(i),spans=[{}]) for i in range(3)]
    monkeypatch.setattr(v84.v82,"candidates",lambda *args:(dict(target=t),rows))
    monkeypatch.setattr(v84,"card",lambda rt,d,x,db:dict(id=x["id"]))
    _,result=v84.order(t,dict(inputs=".",screen=3,investigate=2),{})
    assert result["selected"]==["2","1"] and calls==["v84_order"]
    assert not (tmp_path/"relations").exists()
