from types import SimpleNamespace as NS
from citationscope import v72
from citationscope.models import Paper


def test_context_cannot_cross_block_or_ambiguous_anchor():
    s=NS(block=1,page=1,quote="We describe DocNet [4].")
    b=NS(reference=False,page=1,number=1,text=s.quote+" We use DocNet for classification. More details.")
    assert v72.adjacent(s,[b])=="We use DocNet for classification."
    b.number=2
    assert not v72.adjacent(s,[b])
    b.number=1
    b.text+=s.quote
    assert not v72.adjacent(s,[b])


def test_action_needs_exact_actor_object_and_purpose():
    edge=NS(target=Paper(title="DocNet: A retrieval model"))
    f=NS(kind="ACTUAL_USE",joint=False,evidence=["S1","S2"])
    def check(action,**kwargs):
        row=dict(anchor="[7]",location="body",text="DocNet [7] is a retrieval model.",following=action,**kwargs)
        return v72.linked(f,row,edge,"current_actor_required")
    assert check("We use DocNet for retrieval.")
    assert not check("We use DocNet for retrieval.",grouped=True)
    for s in ["We use AnotherNet for retrieval.","We use DocNet.","We use DocNet-V2 for retrieval.",
              "We use DocNet for retrieval [4].","We may use DocNet for retrieval.",
              "They use DocNet for retrieval.","We use DocNet for retrieval but not for scoring."]:
        assert not check(s)


def test_fresh_choice_does_not_drop_prior_candidates():
    ids=list("abcdefghi")
    table={k:dict(spans=[k]) for k in ids}
    b=dict(actions=[dict(shown=ids[:6])])
    order=v72.revisit(ids,table,b)
    assert order[:6]==list("abcghi")
    assert sorted(order)==ids


def test_selection_exposes_outcomes_without_forcing_action():
    packet=dict(cards=[{}],count=2)
    v72.advise(packet,[dict(paper={"abstract":"snippet"})],[dict(id="a",B=True)],False)
    assert packet["strict_hits"]==["a"]
    assert packet["cards"][0]["citing_abstract"]=="snippet"
    assert "op" not in packet


def test_bound_joint_record_preserves_both_ids_and_rejects_mismatch():
    from citationscope.v67 import review
    anchor="DocNet [7] is a document retrieval model."
    quote="We use DocNet for multilingual retrieval."
    idx=NS(bound={"a":NS(quote=anchor,anchor="[7]")},digest="pdf")
    edge=NS(evidence_id="e",target=Paper(title="DocNet: A retrieval model"),paper=Paper(title="A study"))
    row=dict(evidence_id="a",text=anchor,anchor="[7]",page=1,document_id="pdf",location="body",paragraph_id=1)
    ctx=dict(row,evidence_id="b",text=anchor+" "+quote,context_of="a",same_block=True)
    raw=dict(kind="ACTUAL_USE",statement="The study uses DocNet for retrieval.",
             source=dict(id="S1"),outcome=dict(id="S2",quote=quote))
    def attempt(context,version="V7.2"):
        state=dict(version=version,records={},rejected=[])
        errors,detail=review(raw,state,{"S1":row,"S2":context},idx,NS(text="DocNet"),edge)
        return errors,list(state["records"].values())
    errors,accepted=attempt(ctx)
    assert not errors
    assert accepted[0]["supporting_evidence_ids"]==["a","b"]
    assert accepted[0]["roles"]["fields"]["action"]["quote"]==quote
    assert attempt(ctx,"V6.7")[0]
    for change in [dict(document_id="other"),dict(paragraph_id=3),dict(context_of="other"),
                   dict(same_block=False),dict(text=anchor+" Another sentence. "+quote)]:
        assert attempt(dict(ctx,**change))[0]

