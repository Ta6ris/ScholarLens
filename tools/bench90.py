"""Frozen-pair runner. Read no historical decisions during investigation."""
import bench89 as b
import sys, time, json
from citationscope import v90
from pathlib import Path
from bench89 import read,save,digest

root=Path('outputs/bench90')
def prepare(j):
    name,src,d,x,pdf=j
    pages=b.pages(pdf)
    edge=b.edge_for(d,x)
    person=read(src/'identity.json')[edge.evidence_id]
    assert person['pdf']==x['doc']['sha256']
    people=[dict(name=q['name'],status=q['status'],distinctions=[{k:r.get(k) for k in ('title','source','year','raw')} for r in q.get('distinctions',[])]) for q in person['people']]
    indices=list(dict.fromkeys([str(s['page']) for s in x['spans']]+[p for p,t in pages.items() if v90.norm(d['key']) in v90.norm(t)]))
    initial=[dict(page=p,text=pages[p][:9000]) for p in indices[:5] if p in pages]
    info=dict(target=edge.target.title,citing=edge.paper.title,abstract=edge.target.abstract[:1400],
        target_authors=[a.name for a in edge.target.authors],citing_authors=[a.name for a in edge.paper.authors],
        credentials=people,anchors=[dict(page=s['page'],text=s['text']) for s in x['spans']],
        initial=initial,page_count=len(pages))
    return info,pages

def run(j):
    name=j[0]
    if (root/'agent'/f'{name}.json').exists():return
    info,pages=prepare(j)
    def call(n,prompt,data):
        path=root/'turns'/name/f'{n}.json'
        if path.exists():assert read(path)['input_hash']==digest([prompt,data])
        return b.ask(path,prompt,data)
    def report(arm,obj):
        path=root/arm/f'{name}.json'
        if path.exists():assert read(path)==obj
        else:save(path,obj)
    v90.investigate(info,pages,call,report)
if __name__=='__main__' and sys.argv[1]=='run':
    jobs=b.inputs()
    b.batch(run,[j for group in zip(jobs[:20],jobs[20:40],jobs[40:]) for j in group],20)



def rows_for(j):
    rows={}
    for arm in ('direct','agent'):
        r=read(root/arm/(j[0]+'.json'))
        rows[arm]=[dict(intent=f['intent'],statement=f['statement'],quotes=[(q['page'],q['quote']) for q in f['evidence']]) for f in r['facts'].values()]
    return rows

def reference(j):
    old=read(b.root/'blind'/(j[0]+'.json'))
    text={k:b.norm(v) for k,v in b.pages(j[-1]).items()}
    clusters={}
    for k,v in old['votes'].items():
        q=old['items'][k]
        if v[0]==v[1]==1 and b.traced(q,text):
            clusters.setdefault((v[2],str(v[3])),[]).append((v,q))
    return clusters,text

def judge(j):
    path=root/'blind'/(j[0]+'.json')
    if path.exists():return
    clusters,_=reference(j)
    items={digest(q)[:10]:q for qs in rows_for(j).values() for q in qs}
    data=b.source(j)
    del data['pages']
    data['prior_clusters']=[[i,c,v[0][1]['statement']] for (i,c),v in clusters.items()]
    rubric=b.rubric+' Match prior cluster ID exactly when equivalent in intent and content, otherwise create new ID. Judge from own quotes only. Prior clusters are not evidence. Return only new candidate IDs.'
    votes={}
    for n in range(3):
        data['candidates']={k:items[k] for k in sorted(items) if k not in votes}
        if not data['candidates']:break
        out=b.ask(root/'audit'/j[0]/f'{n}.json',rubric,data)
        for k,v in out.get('rows',{}).items():
            if k in items and isinstance(v,list) and len(v)==7 and v[2] in v90.INTENTS:
                votes[k]=v
    assert votes.keys()==items.keys(),j[0]
    save(path,dict(votes=votes,items=items))

def watch():
    pending=b.inputs()
    with b.ThreadPoolExecutor(9) as pool:
        fs=[]
        for _ in range(240):
            for j in pending[:]:
                if (root/'agent'/(j[0]+'.json')).exists():
                    fs.append(pool.submit(judge,j))
                    pending.remove(j)
            if not pending or b.halt.is_set():break
            time.sleep(10)
        for f in fs:f.result()
if __name__=='__main__' and sys.argv[1]=='watch':watch()


def score(j):
    clusters,text=reference(j)
    old=read(root/'blind'/(j[0]+'.json'))
    sub=lambda xs:{x for x in xs if x[0]!='background'}
    hv={key for key,v in clusters.items() if key[0] in b.high and any(pair[0][5]==1 for pair in v)}
    core={key for key,v in clusters.items() if any(pair[0][4]==1 for pair in v)}
    expanded={key for key,v in clusters.items() if any(pair[0][6]==1 for pair in v)}
    real={i for i,c in clusters}
    if len(real)>1:real.discard('background')
    for a,qs in rows_for(j).items():
        match=set()
        trace=faith=attr=0
        for q in qs:
            k=digest(q)[:10]
            assert digest(old['items'][k])==digest(q)
            s,t,intent,c,*_=old['votes'][k]
            ok=b.traced(q,text)
            trace+=ok
            faith+=int(ok and s==1)
            attr+=int(t==1)
            if ok and s==1 and t==1 and intent==q['intent']:match.add((intent,str(c)))
        pred={q['intent'] for q in qs}
        if len(pred)>1:pred.discard('background')
        ph=bool(pred&b.high)
        facts=read(root/a/(j[0]+'.json'))['facts']
        flags=[q for q in facts.values() if q.get('high') is True]
        yield dict(name=j[0],arm=a,n=len(qs),trace=trace,faith=faith,attr=attr,
            tp=len(sub(match&clusters.keys())),pred=sum(q['intent']!='background' for q in qs),gold=len(sub(clusters)),
            hp=int(ph),hg=int(bool(hv)),ht=int(bool(match&hv)),
            ep=len(sub(match&expanded)),eg=len(sub(expanded)),
            complete=int(bool(real) and real==pred and sub(core)<=match and (not ph or bool(match&hv)) and bool(match&clusters.keys())),
            exact=int(real==pred and bool(real)),unknown=int(not real),flagged=len(flags),
            predicted=sorted(pred),expected=sorted(real),novel=len(sub(match-clusters.keys())),
            types=len(pred-{'background'}),target=len(real-{'background'}),
            hits=len({i for i,c in sub(match)}&real),matched=sorted(sub(match&clusters.keys())))
def report():
    import random,csv
    paired=[r for j in b.inputs() for r in score(j)]
    for r in paired:
        prior=next(x for x in history if x['name']==r['name'])
        assert all(r[k]==prior[k] for k in ('gold','hg','expected','eg'))
    save(root/'paired.json',paired)
    with (root/'paired.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(paired[0]))
        w.writeheader()
        w.writerows(paired)
    def measure(rows):
        m=b.metrics(rows)
        t=lambda k:sum(r[k] for r in rows)
        m.update(coarse=b.ratio(2*t('hits'),t('types')+t('target')),novel=t('novel'),claims=t('n'))
        return m
    result={}
    for arm in ['direct','agent']:
        rows=[r for r in paired if r['arm']==arm]
        result[arm]=measure(rows)
        result[arm]['work']={w:measure([r for r in rows if r['name'].startswith(w)]) for w in ['F5-TTS','META-GUI','StateNet']}
        files=list((root/'turns').glob('*/'+('0' if arm=='direct' else '*')+'.json'))
        result[arm].update(calls=len(files),tokens=sum(read(p)['usage']['total_tokens'] for p in files))
    rng=random.Random(90)
    diffs={k:[] for k in ('macro','hv','faith','coarse')}
    for _ in range(2000):
        sample=[2*rng.randrange(x,x+20) for x in (0,20,40) for _ in range(20)]
        a,c=[measure([paired[i+offset] for i in sample]) for offset in (0,1)]
        for k in diffs:diffs[k].append(c[k]-a[k])
    result['ci']={k:[round(sorted(v)[i],4) for i in (50,1949)] for k,v in diffs.items()}
    result['retained']={k:sum(x[k] and y[k] for x,y in zip(paired[::2],paired[1::2])) for k in ['ht','exact']}
    result['historical']=read(b.root/'metrics.json')
    save(root/'metrics.json',result)
if __name__=='__main__' and sys.argv[1]=='report':
    history=read(b.root/'paired.json')
    report()


def changes():
    from collections import Counter
    counts=Counter()
    details=[]
    for j in b.inputs():
        name=j[0]
        pair=rows_for(j)
        clusters,text=reference(j)
        votes=read(root/'blind'/(name+'.json'))['votes']
        end=read(root/'agent'/(name+'.json'))
        first=read(root/'direct'/(name+'.json'))
        first_step=dict(end['trace'][0])
        first_step['errors']=[e for e in first_step['errors'] if e!='no new text']
        assert first['trace']==[first_step]
        counts['continued']+=len(end['trace'])>1
        counts['budget']+=len(end['trace'])==8
        accepted=set()
        for arm,qs in pair.items():
            for q in qs:
                s,t,i,c,*_=votes[digest(q)[:10]]
                k=(i,str(c))
                ok=s==t==1 and b.traced(q,text)
                if arm=='direct':
                    if ok:accepted.add(k)
                    if q not in pair['agent']:counts['withdrawn']+=1
                    continue
                if q in pair['direct']:continue
                result=('unsupported' if not ok else 'wrong_intent' if i!=q['intent'] else
                    'duplicate' if k in accepted else 'background' if i=='background' else
                    'matched' if k in clusters else 'outside')
                if ok:accepted.add(k)
                counts[result]+=1
                details.append(dict(name=name,result=result,statement=q['statement']))
    save(root/'changes.json',dict(counts=dict(counts),details=details))
    print(counts)
if __name__=='__main__' and sys.argv[1]=='changes':changes()

if __name__=='__main__' and sys.argv[1]=='resume':
    pending=[j for j in b.inputs() if not (root/'agent'/(j[0]+'.json')).exists()]
    if pending:
        run(pending[0])
        b.batch(run,pending[1:],8)

