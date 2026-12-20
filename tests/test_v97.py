from citationscope.reader97 import run
from citationscope.focused89 import rank
from citationscope.models import Scope,Paper
P={'1':'Alpha Method [1] is useful.','2':'We use Alpha Method [1] in our model.'}
I=dict(target='Alpha Method',reference={'number':1},anchors=[dict(page=1,text=P['1'])])
def test_fixed():
    def ask(i,p,d):
        return dict(next='finish',facts=[])
    assert len(run(I,P,ask)['trace'])==1
    assert [s['action'] for s in run(I,P,ask,'planning')['trace']]==['page','finish']
def test_no_memory():
    def ask(i,p,d):
        if not i:return dict(next='page',query=2)
        assert 'notes' not in d and 'history' in d
        return dict(next='finish',facts=[])
    run(I,P,ask,'memory')
def test_raw():
    def ask(i,p,d):
        assert isinstance(d['visible'],list)
        return dict(next='finish',facts=[dict(intent='background',statement='Claim',evidence=[dict(page=1,quote=P['2'])])])
    assert not run(I,P,ask,'grounding')['facts']
def test_title_priority():
    records=[dict(paper=Paper(title=t,year=2021,abstract='speech synthesis').model_dump(mode='json'),attribution='') for t in ['Example speech synthesis','Other work']]
    assert rank(records,Scope(),'语音合成')[0]['match']=='title'

