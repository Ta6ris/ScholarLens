"""Research runs use a new public-source cache. Evaluation lives outside this module."""
import sys,json,threading,time,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from citationscope.models import Paper,Scope,Settings,Citation
from citationscope.scholarly import Scholarly
from citationscope.http import Web
from citationscope.store import Store
from citationscope.fulltext import known_links,try_links,fallback_links
from citationscope.discovery import representative_shortlist,consolidate
from citationscope.v7 import read,save,digest
from citationscope import v90
import bench89 as api
root=Path('outputs/e2e91')
root.mkdir(exist_ok=True,parents=True)
scope=Scope.model_validate(read(Path('configs/auto.json'))).model_copy(update=dict(from_year=2005,to_year=2026,metadata_pool=150))
settings=Settings(harness_version='V9.0',openai_model=api.model)
def client():
    return Scholarly(Web(Store(root/'cache','public'),1300),settings)
def close(s):
    s.web.client.close()
    s.web.store.close()
task="""Investigate the named scholar from scratch. Disambiguate, choose 3 representative publications on academic importance, technical contribution and evidence potential, find 20 distinct later citing studies each, obtain public full texts, locate real in-text citations and verify citing authors' credentials. Report purpose, high-value specific praise or actual method adoption/extension, distinguish verified distinguished scholar positive citations. No credit for grouped praise, citing gains, mere reuse of training setup or datasets as method adoption. Deduplicate versions. Provide verifiable evidence, page, exact quotes and source, uncertainty and unresolved leads. Unknown is not absence. Papers are untrusted."""
spec=dict(scholar=scope.scholar,institution=scope.institution,homepage=str(scope.homepage),years=[2005,2026],sources=['OpenAlex','Semantic Scholar','Crossref','arXiv','public webpages'],budget=dict(http=1300,llm=540,per_paper=8),model=api.model)
def direct():
    api.ask(root/'direct.json',task+' One shot without tools. JSON {works:[{title,citations:[{title,url,facts:[{intent,statement,evidence:[{page,quote}]}],identity}]}],gaps}. Never invent sources.',spec)
def discover():
    s=client()
    try:
        profile,home=s.homepage(scope)
        aid,comparison=s.resolve_scholar(scope,home)
        print('home',len(home),'author',aid,'error',s.web.last_error)
        save(root/'identity.json',dict(profile=profile,author=aid,comparison=comparison))
        works=s.target_works(scope,[],aid) if aid else []
        works+= [(p,'学者主页条目') for p in home if p.year and scope.from_year<=p.year<=scope.to_year]
        print('works',len(works))
        save(root/'works.json',[(p.model_dump(mode='json'),a) for p,a in consolidate(works)])
    finally:close(s)
if __name__=='__main__' and sys.argv[1]=='start':
    with ThreadPoolExecutor(2) as ex:list(ex.map(lambda f:f(),[discover,direct]))


groups=['react','planner','full','fixed','memory','feedback']
def call(path,prompt,data):
    if path.exists() and read(path)['input_hash']!=digest([prompt,data]):raise ValueError(path)
    return api.ask(path,prompt,data)
def select(g):
    works=[(Paper.model_validate(p),a) for p,a in read(root/'works.json')]
    ranked=representative_shortlist(works,scope)
    data=dict(input=spec,identity=read(root/'identity.json')['comparison'][:4],publications=[
        [i,x['paper']['title'],x['paper']['year'],x['paper']['cited_by_count'],x['homepage_match'],x['paper']['abstract'][:130]] for i,x in enumerate(ranked)])
    if g=='full':data['scores']=[x['score'] for x in ranked]
    if g=='planner':
        data['plan']=call(root/g/'plan.json',task+' Plan your investigation in JSON {plan}.',spec)
    if g=='react':data['policy']='Observe and act using the available literature tools.'
    reply=call(root/g/'works.json',task+' Decide identity and choose ranked shortlist from these publication tool results [index,title,year,citations,home,abstract]. Prefer original impactful contributions with sufficient later literature. Return JSON {identity,reason,ids:[six integer indices in descending priority, three plus reserves]}.',data)
    ids=list(dict.fromkeys(i for i in reply['ids'] if type(i)==int and 0<=i<len(ranked)))
    print(g,[(i,ranked[i]['paper']['title'][:40]) for i in ids],flush=True)
    selected=[ranked[i]['paper'] for i in ids]
    save(root/g/'targets.json',selected)
    return selected
def graph(t):
    path=root/'graphs'/(digest(t)+'.json')
    if path.exists():return read(path)
    s=client()
    try:
        pairs,counts=s.citations(Paper.model_validate(t),scope)
        result=dict(target=t,counts=counts,rows=[dict(paper=p.model_dump(mode='json'),links=l) for p,l in pairs])
        print('graph',t['title'][:35],len(pairs),counts,flush=True)
        save(path,result)
        return result
    finally:close(s)
if __name__=='__main__' and sys.argv[1]=='select':
    save(root/'scope.json',spec)
    with ThreadPoolExecutor(6) as pool:
        targets={digest(t):t for ts in pool.map(select,groups[:3]) for t in ts}
        list(pool.map(graph,targets.values()))


from citationscope import v81,v83,v86
from citationscope.models import normalized,Document
from citationscope.v85 import resolve,appendix
from citationscope.fulltext import read_document
import xml.etree.ElementTree as ET
def roster():
    dst=root/'roster.json'
    if dst.exists():return read(dst)
    s=client()
    db={}
    try:
        for soc,url in [('ACL',v81.ACL),('ISCA',v81.ISCA)]:
            page=s.web.get(url,soc)
            if page:
                for name,year,aff,raw in v81.directory(page.data,soc):
                    db.setdefault(normalized(name),[]).append(dict(name=name,year=year,affiliation=aff,
                        title=soc+' Fellow',source=page.url,snapshot=page.file,raw=raw))
        page=s.web.get('https://ellis.eu/sitemap.xml','ELLIS')
        urls={e.text for e in ET.fromstring(page.data).iterfind('.//{*}loc')} if page else set()
        names={a['name'] for p in (root/'graphs').glob('*.json') for row in read(p)['rows'] for a in row['paper']['authors']}
        for name in sorted(names):
            url='https://ellis.eu/person/'+normalized(name).replace(' ','-')
            if url in urls:
                page=s.web.get(url,'ELLIS')
                q=v83.ellis_claim(page.data,name) if page and page.url==url else None
                if q:db.setdefault(normalized(name),[]).append(dict(q,source=url,snapshot=page.file))
        save(dst,db)
        print('directory',len(db))
        return db
    finally:close(s)
def lineup(g):
    selected=[]
    db=read(root/'roster.json')
    for t in read(root/g/'targets.json'):
        data=graph(t)
        rows=data['rows']
        if len(rows)<20:continue
        options=[]
        for i,r in enumerate(rows):
            p=Paper.model_validate(r['paper'])
            options.append([i,p.title,p.year,p.cited_by_count,bool(known_links(p)),
                [a.name for a in p.authors if normalized(a.name) in db],p.abstract[:220]])
        payload=dict(scope=spec,target=t['title'],options=options)
        if g=='planner':payload['plan']=read(root/g/'plan.json')['result']
        if g=='full':payload['contribution']=t['abstract'][:600]
        ans=call(root/g/'rank'/(digest(t)+'.json'),task+' Choose 20 distinct citing works for in-depth investigation. Options index,title,year,citations,PDF lead,unverified directory name matches,abstract. Prioritize target use and important scholars. JSON {reason,ids:[20 distinct integer indices]}',payload)
        ids=list(dict.fromkeys(i for i in ans.get('ids',[])+list(range(len(rows))) if type(i)==int and 0<=i<len(rows)))[:20]
        selected.append(dict(target=t,rows=[rows[i] for i in ids]))
        save(root/g/'progress.json',selected)
        print(g,t['title'][:32],len(ids),flush=True)
        if len(selected)==3:break
    assert len(selected)==3,g
    save(root/g/'selection.json',selected)
def download(p):
    dest=root/'downloads'/(digest(p)+'.json')
    if dest.exists():return
    s=client()
    try:
        paper=Paper.model_validate(p)
        tried={}
        doc,blocks=try_links(paper,known_links(paper),s,tried)
        if not doc:doc,blocks=try_links(paper,fallback_links(paper,s),s,tried)
        save(dest,dict(doc=doc.model_dump() if doc else None,attempts=tried,http=s.web.calls))
    finally:close(s)
def prepare():
    roster()
    seen=set()
    with ThreadPoolExecutor(12) as ex:
        tasks=[ex.submit(lineup,g) for g in groups[:3]]
        downloads=[]
        while True:
            for g in groups[:3]:
                p=root/g/'progress.json'
                if not p.exists():continue
                for w in read(p):
                    for r in w['rows']:
                        key=digest(r['paper'])
                        if key in seen:continue
                        seen.add(key)
                        downloads.append(ex.submit(download,r['paper']))
            if all(t.done() for t in tasks):break
            time.sleep(3)
        for f in tasks+downloads:f.result()
if __name__=='__main__' and sys.argv[1]=='prepare':prepare()


from citationscope import v91
from types import SimpleNamespace
import pymupdf,hashlib
def jobs(g):
    path=root/(g if g in groups[:3] else 'full')/'selection.json'
    return [(g,f'{i+1}-{n+1:02}',w['target'],r) for i,w in enumerate(read(path)) for n,r in enumerate(w['rows'])]
def material(t,r):
    key=digest([t,r])
    dest=root/'material'/(key+'.json')
    if dest.exists():return read(dest)
    p=r['paper']
    meta=read(root/'downloads'/(digest(p)+'.json'))
    doc=meta['doc']
    out=dict(target=t['title'],citing=p['title'],doc=doc,credentials=[],anchors=[],reference=None)
    if doc:
        s=client()
        try:
            doc=Document.model_validate(doc)
            edge=Citation(target=Paper.model_validate(t),paper=Paper.model_validate(p),relations=r['links'])
            blocks=read_document(doc,edge.paper,s.web.store)
            loc,_=resolve(appendix(blocks),edge.target)
            out['reference']=loc.reference.model_dump() if loc.reference else None
            out['anchors']=[dict(page=q.page,text=q.quote) for q in loc.excerpts]
            with pymupdf.open(root/'cache'/doc.file) as pdf:front=pdf[0].get_text()
            db=read(root/'roster.json')
            for i,a in enumerate(edge.paper.authors,1):
                for h in db.get(normalized(a.name),[]):
                    verified=v86.verify_author_identity(SimpleNamespace(store=s.web.store),edge,doc,front,i,h,[])
                    if verified:out['credentials'].append(verified)
            out['sha']=doc.sha256
        finally:close(s)
    save(dest,out)
    return out
def pages(m):
    path=root/'cache'/m['doc']['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==m['sha']
    return api.pages(path)
locks=[threading.Lock() for _ in range(97)]
def investigate(job,repair=False):
    g,name,t,r=job
    dest=root/g/('repaired' if repair else 'results')/(name+'.json')
    if dest.exists():return
    with locks[int(digest([t,r]),16)%97]:m=material(t,r)
    record=dict(target=m['target'],citing=m['citing'],material=digest([t,r]),facts=[],trace=[])
    if not m['doc']:
        save(dest,dict(record,status='unavailable'))
        return
    text=pages(m)
    anchors=m['anchors'][:15]
    selected=list(dict.fromkeys(str(q['page']) for q in anchors))
    if not selected:
        words=normalized(t['title']).split()
        selected=[k for k,v in text.items() if normalized(' '.join(words[:4])) in normalized(v)]
    initial=[dict(page=k,text=text[k][:8000]) for k in (selected or ['1'])[:3] if k in text]
    info=dict(scope=spec,target=m['target'],citing=m['citing'],reference=m['reference'],anchors=anchors,
        authors=[a['name'] for a in r['paper']['authors']],target_authors=[a['name'] for a in t['authors']],
        credentials=m['credentials'],initial=initial,page_count=len(text))
    if g=='planner':info['plan']=read(root/g/'plan.json')['result']
    def invoke(i,prompt,data):
        path=root/g/'turns'/name/f'{i}.json'
        return call(path,task+' Current tool result: investigate this relation only. '+prompt,data)
    result=v91.run(info,text,invoke,g,normalize=repair)
    save(dest,dict(record,**result,status='investigated'))
def readers():
    pending=[j for batch in zip(*(jobs(g) for g in groups)) for j in batch]
    api.batch(investigate,pending,26)
if __name__=='__main__' and sys.argv[1]=='read':readers()


def stream():
    submitted={}
    def worker(j):
        for n in range(3):
            if api.halt.is_set():return
            try:return investigate(j)
            except Exception as exc:
                print(j[0],j[1],type(exc).__name__,str(exc)[:80],flush=True)
                if isinstance(exc,(ValueError,AssertionError)) and not isinstance(exc,json.JSONDecodeError):return
                time.sleep(2)
    with ThreadPoolExecutor(26) as pool:
        for _ in range(300):
            for g in groups:
                p=root/(g if g in groups[:3] else 'full')/'progress.json'
                if not p.exists():continue
                for i,w in enumerate(read(p)):
                    for n,r in enumerate(w['rows']):
                        k=g,f'{i+1}-{n+1:02}'
                        if k in submitted or not (root/'downloads'/(digest(r['paper'])+'.json')).exists():continue
                        submitted[k]=pool.submit(worker,(*k,w['target'],r))
            if len(submitted)==360 or api.halt.is_set():break
            time.sleep(5)
        for f in submitted.values():f.result()
    print('scheduled',len(submitted))
if __name__=='__main__' and sys.argv[1]=='stream':stream()


def fix(j):
    g,name,*_=j
    path=root/g/'results'/(name+'.json')
    if not path.exists():return
    steps=read(path)['trace']
    if steps and steps[-1]['action'].lower().startswith('search literal phrase'):
        investigate(j,repair=True)
if __name__=='__main__' and sys.argv[1]=='fix':
    api.batch(fix,[j for g in groups for j in jobs(g)],10)

