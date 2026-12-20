import pytest
from citationscope.reader94 import leads
from citationscope.v91 import run
from citationscope.v7 import read
from citationscope.v92 import Pipeline
from citationscope.cli import app
from typer.testing import CliRunner

PAGES = {'1':'We use Example-Set as a resource.', '2':'We train on Example-Set [12].'}
INFO = dict(target='Example-Set: A corpus', reference={'number':12},
            initial=[dict(page='1', text=PAGES['1'])])
FACT = dict(intent='resource', statement='We use Example-Set', role='citing',
            evidence=[dict(page=1, quote=PAGES['1'])])


def test_follow_gap_and_bind_only_visible_pages():
    def call(turn, prompt, data):
        if not turn:
            assert [h['page'] for h in data['unread_hits']] == ['2']
            return dict(facts=[FACT, dict(FACT, evidence=[dict(page=2,quote=PAGES['2'])])],
                        gap='Which split?', next='page 2')
        assert data['open_gaps'] == ['Which split?']
        assert data['feedback'] == [['1.1','quote outside read material']]
        assert data['previous_read']['new_pages'] == ['2']
        assert list(data['saved']) == ['1.0']
        return dict(open_gaps=[], coverage='Training confirmed.')
    result=run(INFO,PAGES,call,'full',adaptive94=True)
    assert result['trace'][-1]['stop']=='complete'
    assert result['facts']==[FACT]


def test_repair_preserves_bound_facts_and_requires_reason():
    def call(turn,prompt,data):
        if not turn:
            return dict(facts=[FACT,dict(FACT,evidence=[])],coverage='Checked.')
        assert data['feedback'][0]==['1.1','missing evidence']
        return dict(withdraw=['1.0'],coverage='Checked.')
    result=run(INFO,PAGES,call,'full',adaptive94=True)
    assert result['facts']==[FACT] and len(result['trace'])==2
    assert result['trace'][-1]['errors'][0][0]=='withdraw'


def test_stop_conditions_and_reasoned_withdrawal():
    def call(turn,prompt,data):
        if not turn:
            return dict(facts=[FACT],open_gaps=['Attribution?'],coverage='Ambiguous.')
        return dict(withdraw=[dict(id='1.0',reason='Third-party use only')],
                    exhausted=True,coverage='No other material.')
    result=run(INFO,PAGES,call,'full',adaptive94=True)
    assert not result['facts'] and result['trace'][-1]['stop']=='exhausted'
    assert run(INFO,PAGES,call,'full',limit=1,adaptive94=True)['trace'][0]['stop']=='budget_exhausted'
    done=run(INFO,PAGES,lambda *args:dict(coverage='Only a passing mention.',open_gaps=[]),
             'full',adaptive94=True)
    assert len(done['trace'])==1


def test_alias_and_numeric_leads_without_named_override():
    hits=leads(INFO,{'1':'Example Set appears here','2':'We follow [12].'},[])
    assert len(hits)==2


@pytest.mark.parametrize('version',['9.4','9.5'])
def test_autonomous_pipeline(monkeypatch,tmp_path,version):
    monkeypatch.setenv('OPENAI_API_KEY','offline')
    stages=[]
    for stage in ('select','screen','order','investigate_all','audit'):
        monkeypatch.setattr(Pipeline,stage,lambda self,name=stage:stages.append(name))
    monkeypatch.setattr('citationscope.report92.report',lambda root:stages.append('report'))
    config='configs/v'+version.replace('.','')+'.json'
    result=CliRunner().invoke(app,['--config',config,'--data-dir',str(tmp_path/'db'),
        '--output-dir',str(tmp_path/'out'),'--run-id','auto','run'])
    assert result.exit_code==0,result.exception
    spec=read(tmp_path/'out/auto/scope.json')
    assert spec['version']==version and spec['screen']==84
    assert not spec['scope'].get('representative_titles') and spec['scope']['pilot_works']
    assert spec['scope']['candidates_per_work']==20
    assert stages==['select','screen','order','investigate_all','audit','report']


@pytest.mark.parametrize('version',['V9.4','V9.5'])
def test_unconstrained_selection_respects_portfolio_review(monkeypatch,version):
    from types import SimpleNamespace
    from citationscope.discovery import select_representatives
    from citationscope.models import Settings, Scope, Paper
    scope=Scope(representatives=1, pilot_works=2)
    model=SimpleNamespace(settings=Settings(harness_version=version,openai_api_key='offline'))
    works=[(Paper(title=title,year=2020,cited_by_count=count),'catalog')
           for title,count in [('First framework',100),('Alternative study',5)]]
    stages=[]
    def trial(rows,*args):
        stages.append('trial')
        return rows[:1]
    def review(model,scope,scholarly,selected,eligible):
        assert selected[0]['paper']['title']=='First framework'
        stages.append('review')
        return eligible[1:2]
    monkeypatch.setattr('citationscope.pilot.trial',trial)
    monkeypatch.setattr('citationscope.portfolio.review',review)
    selected,_=select_representatives(works,scope,model,object())
    assert stages==['trial','review']
    assert selected[0].paper.title=='Alternative study'
