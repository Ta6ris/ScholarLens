from pathlib import Path
import re
import pytest
from citationscope.scholar_report import generate, link
from citationscope.v7 import read,save


def test_report_links():
    assert 'href' not in link('javascript:alert(1)','test')
    assert '&lt;' in link('https://example.org','<title>')


def test_frozen_report(tmp_path):
    root=Path('outputs/benchmark98/main')
    if not (root/'summary.json').exists():
        pytest.skip('optional frozen run unavailable')
    path=generate(root,tmp_path,focus='F5-TTS',notes='configs/kaiyu98-notes.json')
    html=path.read_text('utf8')
    ids=re.findall(' id="([^"]+)"',html)
    assert len(ids)==len(set(ids))
    assert set(re.findall('href="#([^"]+)"',html))<=set(ids)
    assert html.index('F5-TTS')<html.index('StateNet')
    assert len(read(tmp_path/'records.json')['records'])==60
    save(tmp_path/'bad.json',dict(sections=[dict(refs=['missing'])]))
    with pytest.raises(ValueError):
        generate(root,tmp_path,notes=tmp_path/'bad.json')
