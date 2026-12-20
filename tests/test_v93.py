import pytest
from types import SimpleNamespace
from citationscope.v92 import resolve_titles
from citationscope.v91 import run
from citationscope.identity93 import marked_org,corroborate
from citationscope.models import Author

def test_named_work_matched_once():
    item=dict(key='a',paper=dict(title='Language interfaces',abstract='We release Foo-Bar, a corpus.'))
    assert list(resolve_titles(['Foo-Bar'],[item]))==['a']
    with pytest.raises(ValueError):resolve_titles(['Foo-Bar'],[item,dict(item,key='b')])
    item['paper']['abstract']='We compare against Foo-Bar.'
    with pytest.raises(ValueError):resolve_titles(['Foo-Bar'],[item])

def test_numbered_affiliation():
    front='Paper\nJane Doe ², John Doe ¹\n1 West University\n2 East University\nAbstract'
    assert marked_org(front,'Jane Doe','East University')
    assert not marked_org(front,'Jane Doe','West University')
    assert not marked_org(front,'Jane Doe','Missing University')

def test_name_alone_is_not_an_honor():
    a=Author(name='Jane Doe',affiliations=['East University'])
    page={'name':{'given-names':{'value':'Jane'},'family-name':{'value':'Doe'}},'biography':{'content':'I am at East University.'}}
    src=SimpleNamespace(url='example',file='hash')
    h=[dict(title='ISCA Fellow',year='2022',affiliation='')]
    assert not corroborate(page,src,a,h)
    page['biography']['content']+=' I am an ISCA Fellow.'
    assert corroborate(page,src,a,h)
    assert not corroborate(page,src,a,[])

def test_target_actor_and_repair():
    pages={'1':'Prior authors used SampleKit as a component.'}
    info=dict(target='SampleKit',initial=[dict(page='1',text=pages['1'])])
    fact=dict(intent='adoption',actor='original authors',role='target',object='SampleKit',beneficiary='prior',
              use='method',statement='Original authors used SampleKit.',evidence=[dict(page=1,quote=pages['1'])])
    def call(i,prompt,data):
        if i==0:return dict(facts=[fact],next='finish')
        assert data['feedback'] and not data['saved']
        return dict(facts=[dict(fact,intent='background')],next='finish',coverage='Only background')
    out=run(info,pages,call,'full',grounded=True)
    assert len(out['trace'])==2 and out['facts'][0]['intent']=='background'

def test_empty_search_can_recover_and_finish():
    pages={'1':'An application.', '2':'We extend DemoKit using a new head.'}
    info=dict(target='DemoKit',initial=[dict(page='1',text=pages['1'])])
    def call(i,prompt,data):
        assert i<3
        if i==0:return dict(next='search literal phrase',gap='need object')
        if i==1:return dict(next='page 2',gap='need object')
        assert data['initial'][-1]['text']==pages['2']
        return dict(next='finish',coverage='exhausted')
    assert len(run(info,pages,call,'full',grounded=True)['trace'])==3

