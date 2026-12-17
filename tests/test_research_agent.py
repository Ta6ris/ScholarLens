from types import SimpleNamespace
from citationscope.binding import recover
from citationscope.fulltext import Block
from citationscope.inquiry import expand, portfolio, people_leads
from citationscope.models import Author, Paper, Citation, Scope, Excerpt, Settings
from citationscope.research import grounded, investigate
from citationscope.store import Store


def block(i,text,ref=False):
    return Block(1,i,"References" if ref else "Methods",text,ref,(0,0,1,1))


target = Paper(title="Alpha-GUI: A Benchmark for Mobile Interaction",year=2021,authors=[Author(name="Alice Wang")])
sentence = "We use Alpha-GUI (Wang et al., 2021a) for evaluation."


def test_recover_duplicate_and_conflict():
    rows = [block(1,sentence)] + [block(i,"Alice Wang. 2021"+year+". "+target.title+".",True)
                                 for i,year in [(2,"a"),(3,"b")]]
    assert recover(rows,target,"compare").excerpts
    rows[2].text = rows[2].text.replace("Alice","Jane")
    assert not recover(rows,target,"compare").reference


def test_no_heading():
    rows = [block(1,sentence),block(2,"Alice Wang. 2021a. Alpha-GUI: A Bench-\nmark for Mobile Interaction.")]
    assert recover(rows,target,"reparse").excerpts
    rows[1].text = "We used Alpha-GUI."
    assert not recover(rows,target,"reparse").reference


def sample():
    return dict(span="s",kind="DATASET_REUSE",actor="current",object="dataset",role="evaluation",
                reason="Explicit use",action="evaluate",contribution="dataset",proof=sentence,alternative="not background")


def test_claim_checks():
    span = Excerpt(quote=sentence,context=sentence,page=1,section="Methods",anchor="Alpha-GUI")
    c = sample()
    assert grounded(c,span,5)
    for change in [dict(actor="other"),dict(proof="A fabricated result"),dict(alternative=""),
                   dict(kind="POSITIVE_EVALUATION"),dict(kind="BENCHMARK_COMPARISON",role="retraining")]:
        assert not grounded({**c,**change},span,5)
    assert not grounded(c,span.model_copy(update={"marker_grouped":True}),5)


class Model:
    def __init__(self,path,fn):
        self.store = Store(path,"test")
        self.settings = Settings(_env_file=None,research_level=5)
        self.ask = fn


def test_review_return_and_recovery(tmp_path):
    calls = []
    def ask(prompt,data):
        calls.append(prompt)
        if prompt=="research_review":
            if calls.count(prompt)==1:
                return {"reviews":[dict(index=0,verdict="investigate",issue="Who used it?")]}
            return {"reviews":[dict(index=0,verdict="accept",proof=sentence)]}
        if not data["passages"]:
            return {"action":"reparse"}
        if data["feedback"] and not any(x["action"]=="page" for x in data["observations"]):
            return {"action":"page","arg":"1"}
        return {"action":"submit","claims":[{**sample(),"span":data["passages"][0]["id"]}]}
    model = Model(tmp_path,ask)
    edge = Citation(target=target,paper=Paper(title="New Work"),relations=["test"])
    blocks = [block(1,sentence),block(2,"Alice Wang. 2021a. "+target.title+".")]
    doc = SimpleNamespace(sha256="sha",url="url")
    _,_,_,findings,_ = investigate(edge,None,model,doc,blocks,{},"")
    assert findings and calls.count("research_review")==2
    assert model.store.get("research:"+edge.evidence_id)["stop"]=="VERIFIED"
    model.store.close()


def test_inquiry_limits(tmp_path):
    model = Model(tmp_path,lambda *a:dict(choices=[dict(key="invented",reason="x")],
                                          people=[dict(id="unknown",tool="official")]))
    assert portfolio(model,[],1,"")==[]
    assert people_leads(model,{},1)=={}
    model.store.close()


def test_search_does_not_confirm_citation(tmp_path):
    replies = iter([dict(action="search",query="new method",source="semantic"),
                    dict(action="select",indices=[0,0,-1,99])])
    model = Model(tmp_path,lambda *a:next(replies))
    scholar = SimpleNamespace(s2=lambda *a,**kw:{"data":[{"title":"Later method","year":2024}]},
                              eligible_citing=lambda *a:True)
    cohort = expand(model,scholar,Scope(),target,dict(sample=[],pool=[],source_counts={}))
    assert len(cohort["sample"])==1
    assert cohort["sample"][0]["relations"]==["research_search_unverified"]
    model.store.close()


def test_reviewer_may_quote_exact_training_context_only():
    from citationscope.research import reviewed
    support = "We train it on additional data."
    c = dict(sample(),kind="BENCHMARK_COMPARISON",role="retraining",support=support)
    s = Excerpt(quote=sentence,context=sentence+" "+support,page=1,section="Methods",anchor="Alpha-GUI")
    model = SimpleNamespace(ask=lambda *a:dict(reviews=[dict(index=0,verdict="accept",proof=support)]))
    state = dict(target="a",citing="b",observations=[],strict=True)
    assert reviewed(model,state,[c],{"s":s})[0]==[c]
    assert not reviewed(model,state,[c],{"s":s.model_copy(update={"context":sentence})})[0]


def test_review_requires_correct_beneficiary():
    from citationscope.research import reviewed
    c = dict(sample(),kind="POSITIVE_EVALUATION",role="discussion",attribute="efficiency",beneficiary="target")
    s = Excerpt(quote=sentence,context=sentence,page=1,section="Methods",anchor="Alpha-GUI")
    model = SimpleNamespace(ask=lambda *a:dict(reviews=[dict(index=0,verdict="accept",proof=sentence,beneficiary="other")]))
    assert not reviewed(model,dict(target="a",citing="b",observations=[],strict=True),[c],{"s":s})[0]


def test_reference_sample_is_only_post_run(tmp_path):
    from citationscope.reference_eval import evaluate
    for stem in ["evidence","representatives"]:
        (tmp_path/(stem+".json")).write_text("[]")
    out = evaluate(tmp_path)
    assert len(out["cases"])==13 and not any(out["counts"].values())


def test_research_stop_review(tmp_path):
    def ask(prompt,state):
        if prompt=="stop_review":
            return dict(verdict="investigate",span=state["passages"][0]["id"],issue="check use")
        if prompt=="research_review":
            return {"reviews":[dict(index=0,verdict="accept",proof=sentence)]}
        if not state["passages"]:
            return dict(action="reparse")
        if not state["feedback"]:
            return dict(action="stop",reason="not sufficient")
        return dict(action="submit",claims=[dict(sample(),span=state["passages"][0]["id"])])
    model = Model(tmp_path,ask)
    edge = Citation(target=target,paper=Paper(title="New Work"),relations=["test"])
    doc = SimpleNamespace(sha256="sha",url="url")
    blocks = [block(1,sentence),block(2,"Alice Wang. 2021a. "+target.title+".")]
    investigate(edge,None,model,doc,blocks,{},"")
    result = model.store.get("research:"+edge.evidence_id)
    assert result["stop"]=="VERIFIED" and result["steps"][-1]["action"]=="stop_review"
    model.store.close()

