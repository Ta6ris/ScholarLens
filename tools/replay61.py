"""No model: freeze the actual per-turn packet, not the terminal evidence window."""
from collections import Counter
from citationscope.v6_pair import ROOT as OLD, research_runtime, sha, read, Citation, Document, Block, Path, v6
from citationscope.v6_audit import save,write_csv

ROOT=Path('outputs/v61-ds1017-01')


def replay(baseline=False):
    ROOT.mkdir(exist_ok=True)
    out=[]
    searches=[]
    levels=['original'] if baseline else ['original','protocol','binding','behavior']
    for sample in read(OLD/'manifest.json')['samples']:
        i=sample['id']
        snap=read(OLD/'inputs'/(i+'.json'))
        assert v6.digest(snap)==sample['input']
        edge=Citation.model_validate(snap['edge'])
        blocks=[Block(**x) for x in snap['blocks']]
        loc=research_runtime.find_location(blocks,edge)
        idx=v6.DocumentIndex(Document.model_validate(snap['document']),blocks,loc)
        base=OLD/'V6'/i
        rec=read(base/'result.json')['record']
        trace=read(base/'trace.json')
        assert len(trace)==len(rec['steps'])
        states={k:dict(records={},revisions=[],rejected=[]) for k in levels}
        for n,(step,event) in enumerate(zip(rec['steps'],trace),1):
            assert event['input']['version']==idx.digest==sample['pdf']
            visible={k:rec['evidence_map'][k] for k in event['input']['visible']}
            assert list(visible)==step['visible'] and all(event['input']['visible'][k]['text']==r['text'] for k,r in visible.items())
            if step['executed'] and step['where'].startswith('search_document:'):
                searches.append([i,n,step['where'][16:]])
            for f,raw in enumerate(event['output']['facts']):
                assert raw==step['proposals'][f]
                row=dict(id=i,step=n,item=f+1,kind=raw.get('kind'),raw=raw,visible=list(visible),
                         archived=step['reviews'][f],before=step['before'])
                for k,state in states.items():
                    if k=='original':
                        errors=v6.admit(raw,state,visible,idx,loc.reference,edge)
                    else:
                        from citationscope.v61 import accept
                        errors,detail=accept(raw,state,visible,idx,loc.reference,edge,k)
                        row[k+'_detail']=detail
                    row[k]=errors
                    row[k+'_single']='duplicate_fact' not in errors and not errors or errors==['duplicate_fact']
                    row[k+'_retained']=len(state['records'])
                out.append(row)
    stats=dict(source=sha(b''.join(p.read_bytes() for p in sorted(Path('src/citationscope').glob('*.py')))),
               proposals=len(out),mismatch=sum(r['original']!=r['archived'] for r in out),searches=searches,
               errors={k:Counter((r[k] or ['accepted'])[0] for r in out) for k in levels})
    print(stats)
    name='baseline' if baseline else 'replay_diff'
    save(ROOT/(name+'.json'),stats)
    write_csv(ROOT/(name+'.csv'),out)


if __name__=='__main__':
    import sys
    replay('--baseline' in sys.argv)
