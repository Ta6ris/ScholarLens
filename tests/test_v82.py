from types import SimpleNamespace as NS
import pytest
from citationscope import v82
from citationscope.models import Paper
from citationscope.v61 import Fact


def test_global_selection_is_closed():
    assert v82.validated({"ids":["x","y"]},{"x","y"},2)
    for ids in [["x","x"],["x","z"],["x"],[[],[]],None]:
        assert not v82.validated({"ids":ids},{"x","y"},2)


def check(text,mod="",grouped=False,marker="AlphaNet",kind="METHOD_ADOPTION"):
    f=Fact(kind=kind,evidence=["S1"],statement="Beta extends the target.",modification=mod)
    row=dict(text=text,grouped=grouped,anchor=marker,location="body")
    edge=NS(target=Paper(title="AlphaNet: A method"),paper=Paper(title="BetaNet: A new model"))
    return v82.inheritance(f,row,edge,"inheritance_missing")


def test_explicit_named_method():
    assert check("Our proposed model is based on AlphaNet [2].") is None
    assert check("Built on AlphaNet with a new adapter, BetaNet maps codes.",
                 "with a new adapter",kind="METHOD_EXTENSION")
    assert check("Built on AlphaNet with an adapted input encoder, BetaNet maps codes.",
                 "an adapted input encoder",kind="METHOD_EXTENSION") is None
    assert check("Our model is based on AlphaNet [2].",marker="[2]") is None
    assert check("Our model is based on AlphaNet [2].",grouped=True)


@pytest.mark.parametrize("text",["We compare our model based on AlphaNet.",
    "Our method is not based on AlphaNet.", "Our method is based on AlphaNet-v2.",
    "Our system could be based on AlphaNet.","Built on AlphaNet, AnotherNet maps codes.",
    "Our model is based on something else, unlike AlphaNet."])
def test_no_implicit_inheritance(text):
    assert check(text)


def test_visible_anchors_first():
    idx=NS(digest="doc",bound={"a":1,"b":1},fragments={
        i:dict(text=text,section="",evidence_id=i,location="body",grouped=False)
        for i,text in [("a","Context"),("b","AlphaNet achieves superior performance.")]})
    rows=v82.screen(idx,[dict(span_id="a",version="doc",text="Context")],Paper(title="AlphaNet: A method"))
    assert [r["evidence_id"] for r in rows]==["a","b"]

