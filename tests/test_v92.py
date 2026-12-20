from pathlib import Path
from types import SimpleNamespace
from citationscope import v81,v92,v86
from citationscope.v7 import read,save
from citationscope.models import Scope, Settings,Author
from citationscope.live_identity import profile_claims
from citationscope.cli import app
from typer.testing import CliRunner

def test_live_uses_entire_pipeline(monkeypatch,tmp_path):
    seen=[]
    monkeypatch.setenv("OPENAI_API_KEY","offline-dummy")
    monkeypatch.setenv("OPENAI_MODEL","offline")
    monkeypatch.delenv("HARNESS_VERSION",raising=False)
    for name in ("select","screen","order","investigate_all","audit"):
        monkeypatch.setattr(v92.Pipeline,name,lambda self,n=name:seen.append(n))
    monkeypatch.setattr('citationscope.report92.report',lambda root:seen.append('report'))
    result=CliRunner().invoke(app,['--config','configs/v92.json','--data-dir',str(tmp_path/'db'),
        '--output-dir',str(tmp_path/'out'),'--run-id','demo','run'])
    assert result.exit_code==0,result.exception
    assert seen==['select','screen','order','investigate_all','audit','report']
    spec=read(tmp_path/'out/demo/scope.json')
    assert spec['model']==v92.MODEL and spec['screen']==84
    assert spec['scope']['representatives']==3 and spec['scope']['candidates_per_work']==20

def test_heading_and_profile():
    html='<div class="mw-heading"><h2>2023 Fellows</h2></div><ul><li>Jane Smith<ul><li>A University</li></ul></li></ul><div><h2>Other</h2></div>'
    assert [q[:3] for q in v81.directory(html,'ACL')]==[('Jane Smith','2023','A University')]
    a=Author(name='Jane Smith',affiliations=['Example University'])
    page=SimpleNamespace(url='https://example.edu/bio',file='file',data=b'<p>Jane Smith is an IEEE Fellow at Example University.</p>')
    assert profile_claims(page,a,a.affiliations)[0]['title']=='IEEE Fellow'
    page.data=b'<p>Jane Smith works with another IEEE Fellow at Example University.</p>'
    assert not profile_claims(page,a,a.affiliations)

def test_duplicate_order_only_fills_missing(tmp_path):
    p=v92.Pipeline.__new__(v92.Pipeline)
    p.root=tmp_path
    p.scope=Scope(candidates_per_work=2)
    save(tmp_path/'graph-1.json',dict(pool=[{}, {}, {}],target=dict(title='demo',abstract='')))
    for k in 'abc':save(tmp_path/f'previews/1-{k}.json',dict(card=dict(id=k)))
    calls=[]
    def ask(name,data):
        calls.append(data)
        if len(calls)==1:return dict(contributions=['method'],ids=['b','b'],reasons=['first','repeat'])
        assert data['count']==1 and {x['id'] for x in data['cards']}=={'a','c'}
        return dict(ids=['a'],reasons=['next'])
    from contextlib import nullcontext
    p.session=lambda:nullcontext(SimpleNamespace(model=SimpleNamespace(ask=ask)))
    assert p.rank(1)['ids']==['b','a']
    assert p.rank(1)['reasons']==['first','next'] and len(calls)==2

