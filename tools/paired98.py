from system98 import *
import pymupdf
from citationscope.reader98 import run
old=Path('outputs/benchmark96')
def execute(a, replay=False):
    g=System(a)
    def reader(info,pages,model,location):
        def call(i,prompt,data):
            if a=='memory':
                assert not {'history','accepted','rejected'} & data.keys()
                assert not i or 'partially_read' not in data
                assert not data.get('repair') or set(data['repair'])=={'errors'}
            if replay:
                record=read(g.root/'turns'/location.name/f'{i}.json')
                assert record['hash']==digest(data), (location.name,i)
                return record['response']
            reply=model.ask('reader98',data,experiment_prompt=prompt)
            if reply is None:raise RuntimeError('model paused')
            save(g.root/'turns'/location.name/f'{i}.json',dict(response=reply,hash=digest(data)))
            return reply
        return run(info,pages,call,a)
    def one(p):
        path=g.root/'results'/p.name
        if path.exists() and not replay:return
        i=int(p.name[0])
        oldq=read(p)
        x=read(old/'previews'/f"{i}-{oldq['cid']}.json")
        assert digest(x)==oldq['preview']
        t=read(old/f'graph-{i}.json')['target']
        pdf=old/'cache'/x['doc']['file']
        assert hashlib.sha256(pdf.read_bytes()).hexdigest()==x['doc']['sha256']
        with pymupdf.open(pdf) as doc:pages={str(j+1):page.get_text() for j,page in enumerate(doc)}
        info=dict(target=t['title'],citing=x['paper']['title'],reference=x['reference'],contribution=t['abstract'][:1400],anchors=x['anchors'][:15],page_count=len(pages),
            authors=[b['name'] for b in x['paper']['authors']],target_authors=[b['name'] for b in t['authors']],credentials=oldq['credentials'],independence=oldq['independence'],focus_name=read(Path('configs/benchmark96.json'))['representative_titles'][i-1])
        if replay:
            assert path.exists(), path
            ref=read(root/'paired/results'/p.name)
            recorded=read(path)
            assert recorded['initial_hash']==digest(info)==ref['initial_hash']
            assert recorded['trace'][0]['visible']==ref['trace'][0]['visible']
            q=reader(info,pages,None,p)
            assert q['trace']==recorded['trace'] and q['facts']==recorded['facts']
            return
        with g.session() as rt:q=reader(info,pages,rt.model,p)
        assert q['trace']
        save(path,dict(name=p.stem,cid=x['id'],credentials=info['credentials'],initial_hash=digest(info),**q))
    with ThreadPoolExecutor(10) as ex:list(ex.map(one,sorted(old.glob('full/results/*.json'))))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('arms',nargs='+',choices=['paired','observation','planning','grounding','memory'])
    parser.add_argument('--replay',action='store_true')
    args=parser.parse_args()
    for a in args.arms:
        execute(a,args.replay)
