from citationscope.v89 import normalize, disposition
from citationscope.v87 import settle
import pytest

def test_move():
    raw={"source":{"id":"S2","joint":True,"beneficiary":"target"}}
    q,fields=normalize(raw)
    assert set(fields)=={"joint","beneficiary"} and q["source"]=={"id":"S2"}
    assert q["joint"] and raw["source"]["joint"]

@pytest.mark.parametrize("nested",[True, "false", 0])
def test_no_conflict_repair(nested):
    raw={"joint":False,"source":{"joint":nested}}
    assert normalize(raw)==(raw,[])

def test_background():
    step={"errors":[]}
    settle({},step,{"optional":["additional scores"],"gaps":[]})
    assert not step["errors"]
    settle({},step,{"gaps":["conflicting attribution"]})
    assert "material_gap" in step["errors"]

def test_keep_legacy():
    r=dict(stage="located_unknown",claims=[dict(kind="DATASET_REUSE")])
    assert disposition(r)["state"]=="documented_use" and r["stage"]=="located_unknown"
