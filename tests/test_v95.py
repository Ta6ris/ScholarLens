from citationscope.reader95 import run
from citationscope.v7 import read
from citationscope.models import Settings

PAGES={'1':'A study of behavior.', '2':'We train using Example-Set [3].',
       '3':'A. Smith. Example-Set: A full dataset for testing.'}
INFO=dict(target='Example-Set: A full dataset for testing',citing='New work',
          reference=dict(number=3,page=3,text=PAGES['3']),initial=[dict(page='1',text=PAGES['1'])])


def fact(page):
    return dict(intent='resource',statement='We train on Example-Set',
                evidence=[dict(page=page,quote=PAGES['2'])])


def test_visible_excerpt_is_citable_without_extra_fields():
    def ask(i,prompt,data):
        assert i==0 and [x['page'] for x in data['initial']]==['1','2']
        return dict(facts=[fact(2)],next='finish')
    assert run(INFO,PAGES,ask)['facts']==[fact(2)]


def test_local_repair_and_compact_context():
    def ask(i,prompt,data):
        if not i:
            return dict(facts=[fact(2),fact(1)])
        assert data['rejected']==[fact(1)]
        assert data['initial']==INFO['initial']
        assert 'evidence' not in data['saved']['1.0']
        return dict(next='finish')
    result=run(INFO,PAGES,ask)
    assert result['facts']==[fact(2)]
    assert len(result['trace'])==2


def test_reads_and_previous_evidence():
    def ask(i,prompt,data):
        if not i:
            return dict(next='page 4',gap='Which split?')
        assert [x['page'] for x in data['initial']]==['4']
        assert data['previous_read']['gap']=='Which split?'
        return dict(facts=[fact(2)])
    assert run(INFO,{**PAGES,'4':'Training split only.'},ask)['facts']==[fact(2)]


def test_no_binding_unseen_text():
    result=run(INFO,{**PAGES,'4':'Previously hidden detail.'},lambda *args:dict(facts=[
        dict(intent='background',statement='Detail',evidence=[dict(page=4,quote='Previously hidden detail.')])]))
    assert not result['facts']
    assert result['trace'][0]['errors'][0][1]=='quote outside read material'


def test_no_constraints_on_portfolio():
    from pathlib import Path
    cfg=read(Path('configs/v95.json'))
    assert not cfg.get('representative_titles') and cfg['pilot_works'] and cfg['candidates_per_work']==20
    assert Settings(harness_version=cfg['harness_version']).mechanism('progress')

def test_disable_planning_keeps_repairs():
    def call(i,prompt,data):
        if not i:return dict(next='page 4',facts=[fact(1)])
        assert data['rejected']==[fact(1)] and not data['previous_read']['new_pages']
        return dict(next='finish',facts=[fact(2)])
    assert run(INFO,{**PAGES,'4':'More data'},call,ablate='planning')['facts']==[fact(2)]


def test_disable_memory_keeps_validation():
    def call(i,prompt,data):
        if not i:return dict(next='finish',facts=[fact(2),fact(1)])
        assert 'saved' not in data and 'ids' not in data['previous_read']
        assert data['rejected']==[fact(1)]
        return dict(next='finish')
    assert run(INFO,PAGES,call,ablate='memory')['facts']==[fact(2)]


def test_disable_feedback_preserves_gate():
    result=run(INFO,PAGES,lambda *_:dict(next='finish',facts=[fact(1),fact(2)]),ablate='feedback')
    assert result['facts']==[fact(2)] and len(result['trace'])==1
