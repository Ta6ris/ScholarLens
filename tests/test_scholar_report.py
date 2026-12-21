from pathlib import Path
import re
import pytest
from citationscope.scholar_report import generate, link
from citationscope.citation_graph import read, save


def test_report_links():
    assert "href" not in link("javascript:alert(1)", "test")
    assert "&lt;" in link("https://example.org", "<title>")


def test_frozen_report(tmp_path):
    root = Path("results/demo")
    if not (root / "records.json").exists():
        pytest.skip("optional frozen run unavailable")
    path = generate(root, tmp_path, focus="F5-TTS", notes="configs/report-notes.json")
    html = path.read_text("utf8")
    ids = re.findall(' id="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    assert set(re.findall('href="#([^"]+)"', html)) <= set(ids)
    assert html.index("F5-TTS") < html.index("StateNet")
    assert "未核实知名学者头衔" not in html and "独立性未知" not in html
    assert html.count("影响摘要　") == 3
    assert html.count('class="archive"') == 3
    assert "直接检索代表作" in html and "对话系统方向" in html
    assert "META-GUI：资源复用（7 篇）" in html
    if (root.parent / "ecosystem_impact.json").exists():
        assert "10 个衍生模型" in html and "2 个公开推理接口" in html
        assert "教室" in html and "车载" in html
    records = read(tmp_path / "records.json")["records"]
    assert len(records) == 60
    assert sum(r["report_high"] for r in records) == 23
    assert sum(bool(r["summary"]["grade"]) for r in records) == 21
    assert {r["number"] for r in records if r["report_high"] and not r["summary"]["grade"]} == {"E41", "E45"}
    assert "高价值 · 知名学者引用 · 局限性讨论" in html
    assert "A 类" not in html and "本组有 0 篇" not in html
    save(tmp_path / "bad.json", dict(sections=[dict(refs=["missing"])]))
    with pytest.raises(ValueError):
        generate(root, tmp_path, notes=tmp_path / "bad.json")
