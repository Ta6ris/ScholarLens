from system97 import *
import pymupdf
from citationscope.reader97 import run
old=Path('outputs/benchmark96')
def execute(a):
    g=System(a)
    def reader(info,pages,model,location):
        def call(i,prompt,data):
            reply=model.ask('reader97',data,experiment_prompt=prompt)
            if reply is None:raise RuntimeError('model paused')
            save(g.root/'turns'/location.name/f'{i}.json',dict(response=reply,hash=digest(data)))
            return reply
        return run(info,pages,call,a)
    if a=='full':
        g.order()
        jobs=[(i,n,c) for i in range(1,4) for n,c in enumerate(g.rank(i)['ids'],1)]
        with ThreadPoolExecutor(10) as ex:list(ex.map(lambda j:g.investigate(j,reader=reader),jobs))
        return
    def one(p):
        path=g.root/'results'/p.name
        if path.exists():return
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
        with g.session() as rt:q=reader(info,pages,rt.model,p)
        assert q['trace'][0]['visible']==sorted(oldq['trace'][0]['visible'])
        save(path,dict(name=p.stem,cid=x['id'],credentials=info['credentials'],initial_hash=digest(info),**q))
    with ThreadPoolExecutor(10) as ex:list(ex.map(one,sorted(old.glob('full/results/*.json'))))
if __name__=='__main__':
    for a in sys.argv[1:]:execute(a)
