from citationscope.reader96 import run,index_pages,resolve
from citationscope.v90 import bind
P={'1':'Related work describes ExampleNet [4].','2':'We extend ExampleNet [4] with a routing layer.','3':'We compare the models on held-out data.'}
I=dict(target='ExampleNet: a method',focus_name='ExampleNet',citing='Other',reference={'number':4},anchors=[dict(page=1,text=P['1'])],initial=[dict(page=2,text=P['2'])],contribution_types=['forbidden'])
def fact(*ids):
    return dict(intent='extension',statement='They add routing.',ids=list(ids))
def test_binding():
    spans=index_pages(P)
    assert resolve(fact('P2S1'),{'P1S1':spans['P1S1']})[1]
    x,err=resolve(fact('P1S1','P2S1'),spans)
    assert not err and not bind(x,P,[dict(page=p,text=t) for p,t in P.items()])
def test_progress():
    def ask(i,p,d):
        assert 'contribution_types' not in d and 'initial' not in d
        if i==0:
            assert 'P2S1' not in d['visible']
            return dict(next='page 2',gap='How used?')
        assert d['investigation'][0]['new_pages']==['2']
        return dict(next='finish',facts=[fact('P2S1')])
    assert len(run(I,P,ask)['facts'])==1
def test_repairs():
    def ask(i,p,d):
        if not i:return dict(facts=[fact('P1S1'),fact('P9S1')])
        assert d['repair']['accepted']==['They add routing.']
        return dict(next='finish',facts=[])
    q=run(I,P,ask)
    assert len(q['trace'])==2 and len(q['facts'])==1
    assert run(I,P,ask,arm='feedback')['trace'][0]['stop']=='incomplete'
def test_search():
    def ask(i,p,d):
        if not i:return dict(next='search',query='routing')
        assert 'history' in d and 'P2S1' in d['visible']
        return dict(next='finish',facts=[])
    run(I,P,ask,arm='memory')

