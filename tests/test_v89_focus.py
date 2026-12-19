from pathlib import Path
import pytest
from citationscope.v8 import read
from citationscope.models import Scope


def test_directional_selection(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("tools").resolve()))
    from choose_v89 import rank
    records = read(Path("configs/kaiyu-publications/representative_ranking.json"))
    scope = Scope(**dict(read(Path("configs/kaiyu-v67-main.json")), from_year=2015, to_year=2026))
    for focus, doi in [("代表作", "2025.acl-long.313"), ("语音合成", "2025.acl-long.313"),
                       ("对话系统", "d18-1299"), ("多模态交互", "2022.emnlp-main.449")]:
        rows = rank(records[::-1], scope, focus)
        assert rows[0]["paper"]["doi"] == "10.18653/v1/" + doi
        assert sum("Conversational Agents on Mobile GUI" in r["paper"]["title"] for r in rows) == 1
    with pytest.raises(ValueError):
        rank(records, scope, "无匹配方向")
