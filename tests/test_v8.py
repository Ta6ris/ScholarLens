from types import SimpleNamespace as NS
from citationscope import v8
from citationscope.models import Paper


def item(i,priority=1):
    return dict(id=str(i),sort=[i],role_hint=False,spans=[{"text":"real"}],tier=1)


def test_invalid_span_cannot_promote():
    rows=[item(1),item(2)]
    reply=dict(items=[dict(id="1",priority=3,span=7,route="method"),
                      dict(id="2",priority=2,span=1,route="method")])
    result=v8.rank(rows.copy(),[(rows,reply)])
    assert result[0]["id"]=="2"
    assert result[1]["lead"]["why"]=="fallback"


def test_nested_pool_and_soft_quota():
    rows=[item(i) for i in range(25)]
    reply=dict(items=[dict(id=str(i),priority=3 if i<21 else 1,span=1,
                    route="method" if i<10 else "survey") for i in range(25)])
    result=v8.rank(rows.copy(),[(rows,reply)])
    assert result[4]["id"]=="10"
    assert len({x["id"] for x in result})==25
    assert all(x["lead"]["priority"]==3 for x in result[:20])
    assert all(x not in result[:10] for x in result[10:])


def test_year_scope_and_dedup():
    rows=[dict(id=str(i),paper=Paper(title=f"Method {i}",year=year).model_dump(),sources=["graph"])
          for i,year in enumerate([2010,2021,2023])]
    d=dict(target=Paper(title="Sample Model",year=2019).model_dump(),pool=rows)
    shortlist=v8.shortlist(d,dict(years=[2020,2022],screen=20),NS())
    assert [x["id"] for x in shortlist]==["1"]


def test_close_is_advice_only():
    st=dict(steps=[dict(new=[])],records={"A":dict(kind="BACKGROUND_MENTION")})
    packet=dict(remaining=2,available=["finish","anchor:1"])
    v8.focus(packet,st)
    assert "clean finish" in packet["investigation"]["closing"]
    assert packet["available"]==["finish","anchor:1"]
    assert "next" not in packet and "stop" not in st
