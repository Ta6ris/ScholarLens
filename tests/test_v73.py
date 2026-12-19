from types import SimpleNamespace as NS
from citationscope import v73


def span(i,text,grouped=False):
    return NS(span_id=str(i),location="body",marker_grouped=grouped,section="Methods",
              page=i,quote=text)


def test_distinct_facets_and_grouped():
    items=[span(1,"We use A."),span(2,"We use A."),span(3,"We train A."),
           span(4,"A has superior accuracy."),span(5,"We extend A."),span(0,"A and B are best.",True)]
    assert [s.page for s in v73.diverse(items)]==[4,5,1,3,0]


def test_index_is_navigable_but_not_a_source():
    idx=NS(bound={"ref":span(8,"a"*400+"end")})
    packet={"submit_ids":["S1"],"declined":[["ACTUAL_USE","S1","current_actor_required"]]}
    v73.guide(packet,{"anchor:2":("anchor","ref"),"finish":("finish","")},idx)
    assert list(packet["unseen"])==["anchor:2"]
    assert packet["unseen"]["anchor:2"]["tail"].endswith("end")
    assert packet["submit_ids"]==["S1"]
    assert packet["open_issues"][0]["issue"]=="current_actor_required"


def test_advice_does_not_select():
    packet=dict(cards=[{}],count=2,available={"next_page":"preview"})
    v73.advise(packet,[dict(paper={})],[],False)
    assert "op" not in packet and packet["available"]=={"next_page":"preview"}
