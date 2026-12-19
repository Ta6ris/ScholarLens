from types import SimpleNamespace as NS
import hashlib
import pytest
from citationscope import v81
from citationscope.models import Author,Paper
from citationscope.v61 import Fact


def test_society_encodings():
    html="""<h2>2024 Fellows</h2><ul><li>Jane Example<ul><li>Example College</li>
    <li>For contributions</li></ul></li></ul><h2>2018 Fellows</h2>
    <p>Sam Example (West College)</p><ul><li>For work on speech</li></ul>"""
    rows=list(v81.directory(html,"ACL"))
    assert [x[:3] for x in rows]==[("Jane Example","2024","Example College"),("Sam Example","2018","West College")]
    assert list(v81.directory("<table><tr><td>Smith</td><td>Julia</td><td></td><td></td><td></td><td>2019</td></tr></table>","ISCA"))[0][:2]==("Julia Smith","2019")


@pytest.mark.parametrize("aff,id_,front,good",[
    ("East College","A1","Jane Test East College",True),
    ("East College","A1","Jane Test West College",False),
    ("West College","A1","Jane Test East College",False),
    ("East College","","Jane Test East College",False),
    ("East College","A1","Ann Test East College",False)])
def test_identity_chain(tmp_path,monkeypatch,aff,id_,front,good):
    a=Author(name="Jane Test",affiliations=[aff],openalex_id=id_)
    snap=hashlib.sha256(b"snapshot").hexdigest()
    (tmp_path/snap).write_bytes(b"snapshot")
    db={"jane test":[dict(name=a.name,title="Fellow",affiliation="East College",year="2023",
                      source="https://example.org",raw="Jane Test East College",snapshot=snap)]}
    monkeypatch.setattr(v81,"registry",lambda rt:db)
    monkeypatch.setattr(v81.core,"read_document",lambda *args:[NS(page=1,text=front)])
    edge=NS(evidence_id="e",paper=Paper(title="Synthetic test",authors=[a],year=2020))
    people=v81.profiles(NS(store=NS(directory=tmp_path)),edge,NS(sha256="x"))
    assert bool(people)==good
    if good:
        assert people[0]["distinctions"][0]["after_publication"]
        (tmp_path/snap).write_bytes(b"wrong")
        assert not v81.profiles(NS(store=NS(directory=tmp_path)),edge,NS(sha256="x"))


def test_comparative_beneficiary():
    fact=Fact(kind="POSITIVE_EVALUATION",beneficiary="target",statement="Target is more reliable.",
              advantage="more reliable",evidence=["S1"])
    def check(text,group=False):
        return v81.semantic(fact,dict(text=text,anchor="[8]",location="body",grouped=group),None,"advantage_unresolved")
    assert check("The system [8] is more reliable.") is None
    assert check("The system [8] is not more reliable.")
    assert check("The system [8] is more reliable.",True)
    assert check("Unlike [8], our system is more reliable.")
    assert check("The system [8] could be more reliable.")


def test_unread_hint_not_a_submission():
    idx=NS(bound={"s":NS(marker_grouped=False,location="body",quote="A strong result [1].")})
    p={"investigation":{"review":""},"remaining":3,"submit_ids":["S1"]}
    v81.before_finish(p,idx,{"anchor:7":("anchor","s")})
    assert p["strongest_unread"][0]["action"]=="anchor:7"
    assert p["submit_ids"]==["S1"] and "next" not in p

