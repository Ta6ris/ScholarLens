from citationscope.v91 import run, normalize_search

def test_search_and_memory():
    pages={'1':'No link visible yet.', '2':'Cite the target for its algorithm.'}
    q=dict(intent='adoption',statement='Method used',evidence=[dict(page=2,quote=pages['2'])])
    def ask(i,p,data):
        if not i:
            return dict(next='search literal phrase "target"',gap='action',facts=[q])
        assert data['feedback'] and not data['saved']
        return dict(next='finish',facts=[q,q])
    result=run(dict(initial=[dict(page=1,text=pages['1'])]),pages,ask,'full')
    assert result['facts']==[q] and len(result['trace'])==2
    assert normalize_search("search literal phrase 'method'")=='search method'

def test_ablation_validation_and_stop():
    pages={'1':'This study uses a resource.'}
    for arm in ('memory','fixed','feedback','full','react','planner'):
        def ask(i,p,data):
            assert ('history' in data)==(arm in ('memory','react','planner'))
            assert ('feedback' in data)==(arm in ('full','memory','fixed'))
            return dict(next='page 1',gap='missing',facts=[dict(intent='praise',statement='Unsupported')])
        result=run(dict(initial=[dict(page=1,text=pages['1'])]),pages,ask,arm)
        assert not result['facts'] and len(result['trace'])==1

