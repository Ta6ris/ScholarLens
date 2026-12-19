from types import SimpleNamespace as NS
from citationscope.v71 import alias, rebound, order
from citationscope.fulltext import Block
from citationscope.models import Author,Paper
from citationscope.locator import Location


def target():
    return Paper(title="Learning from sparse document representations",year=2020,
                 abstract="We introduce DocNet, a document classifier.",authors=[Author(name="Jane Smith")])


def test_alias_and_order():
    t=target()
    assert alias(t)=="DocNet"
    pool=[dict(id=str(i),sources=["arxiv search lead"],paper=Paper(title=text).model_dump()) for i,text in
          enumerate(["DocNet for music","Extending DocNet for sparse document representations"])]
    data=dict(target=t.model_dump(),pool=pool)
    assert order(data)[0]["id"]=="1"
    assert order(data)==order(data)


def test_repair_missing_heading():
    t=target()
    loc=Location([],None,"reference_not_found")
    store=NS(get=lambda k:[])
    def attempt(author,duplicate=""):
        blocks=[Block(1,1,"Methods","We use the classifier [5] to process the training corpus.",False,(0,0,1,1)),
                Block(2,2,"","4. Doe J (2021) An article.\n5. "+author+" J (2020) "+t.title+".\n6. Rose K (2021) Other work."+duplicate,False,(0,0,1,1))]
        return rebound(store,blocks,t,loc)
    assert attempt("Smith").reference.number==5
    assert attempt("Other") is loc
    assert attempt("Smith","\n5. Smith J (2020) Another paper.") is loc
    assert rebound(store,[],t,Location([],None,"reference_ambiguous")).reason=="reference_ambiguous"
