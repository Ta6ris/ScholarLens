import hashlib
from types import SimpleNamespace as NS
import pytest
from citationscope import v86
from citationscope.models import Paper

@pytest.mark.parametrize("front,rule",[
    ("Alex Example5, Second Person6\n4East, 5West University, 6North","affiliation marker 5"),
    ("Alex Example1,2\n1East\n2West University","affiliation marker 2"),
    ("Alex Example‡\n‡West University","affiliation marker ‡"),
    ("Alex Example\nLab\nWest University\nACM Reference Format:\nAlex Example","local byline"),
    ("Alex Example2\n1West University\n2Other Institute",""),
    ("Alex Example1, Alex Example2\n1West University",""),
    ("Other Person\nAbstract\nAlex Example1\n1West University",""),
    ("Alex Example\nABC","")])
def test_byline(front,rule):
    assert v86.byline(front,"Alex Example","West University")==rule


def test_identifiers(tmp_path):
    proof=b"evidence"
    filename=hashlib.sha256(proof).hexdigest()
    (tmp_path/filename).write_bytes(proof)
    rt=NS(store=NS(directory=tmp_path))
    edge=NS(paper=Paper(title="Example publication",arxiv_id="1234.56789",
        authors=[dict(name="Alex Example")]),evidence_id="e")
    q=dict(affiliation="West University",snapshot=filename,title="IEEE Fellow",year="")
    link=dict(work=edge.paper.title,author="Alex Example",position=1,affiliation="West University",
              arxiv="1234.56789",identifier="https://dblp.org/pid/00/123.html")
    def check(links):
        return v86.verify_author_identity(rt,edge,NS(sha256="pdf"),"Alex Example1\n1West University",1,q,links)
    assert check([link])
    assert not check([])
    assert not check([dict(link,arxiv="1234.56780")])
    assert not check([dict(link,position=2)])
    assert not check([dict(link,affiliation="Another School")])
    assert not check([link,link])
    (tmp_path/filename).write_bytes(b"altered")
    assert not check([link])


def test_official_year_conflict():
    h=dict(title="ISCA Fellow",year="2020",name="Alex Example",affiliation="West University")
    author=NS(name=h["name"])
    result=v86.lookup_distinction(author,{"alex example":[dict(h,year="2021",affiliation="")]},[h])
    assert len(result)==1 and not result[0]["affiliation"]
