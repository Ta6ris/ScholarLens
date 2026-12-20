from judge97 import *
import csv,sqlite3
from citationscope.report92 import HIGH
from citationscope.reader96 import resolve
def export(name,rows):
    with (root/name).open('w',newline='',encoding='utf-8-sig') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def ratio(x,y):return round(100*x/y,2) if y else None
def records(arms):
    evaluation=root/('eval'+arms[0])
    initial={}
    for a,n,key,t,p,pdf,q,doc in cases(arms):
        folder=root/('main' if a=='full' else a)
        trace=q.get('trace',[])
        votes=read(evaluation/'votes'/(key+'.json'))['votes'] if doc else {}
        silver=read(evaluation/'silver'/(key+'.json')) if doc else dict(labels=[],raw={'findings':[]})
        labels=set(silver['labels'])
        pages=pages_of(pdf,doc) if doc else {}
        facts=q['facts']
        if a=='full':
            save(root/'main'/'votes'/(n+'.json'),dict(hash=digest(q),votes={digest(f)[:12]:votes[digest(f)[:12]] for f in facts}))
        good=[f for f in facts if validate(f,pages) and all(votes[digest(f)[:12]][:3])]
        hv={f['intent'] for f in good if f['intent'] in HIGH and votes[digest(f)[:12]][3]}
        pred={f['intent'] for f in facts}
        if arms==pairs:
            initial.setdefault(n,(key,q['initial_hash'],trace[0]['visible']))
            assert initial[n]==(key,q['initial_hash'],trace[0]['visible'])
        first=q.get('raw',[])
        notes=[f for x in trace for f in x.get('notes',[])]
        new=0
        effective=0
        if a not in ['react','planner'] and doc:
            spans=index_pages(pages)
            seen=set()
            cited={(str(e['page']),norm(e['quote'])) for f in good for e in f['evidence']}
            for j,step in enumerate(trace):
                keys=set(step['visible'])
                if j and any((spans[k]['page'],norm(spans[k]['quote'])) in cited for k in keys-seen):effective+=1
                seen.update(keys)
                if step['action']=='finish':
                    first=read(folder/'turns'/(n+'.json' if a in pairs else n)/f'{j}.json')['response'].get('facts') or []
                    if a!='grounding':first=[resolve(f,{k:spans[k] for k in seen})[0] for f in first]
                    break
            original={norm(spans[k]['quote']) for k in trace[0]['visible']}
            new=sum(any(norm(e['quote']) not in original for e in f['evidence']) for f in good)
        matches=lambda f,g:f['intent']==g['intent'] and any(str(e['page'])==str(b['page']) and (norm(e['quote']) in norm(b['quote']) or norm(b['quote']) in norm(e['quote'])) for e in f['evidence'] for b in g['evidence'])
        rawhits=sum(bool(f and validate(f,pages)) for f in first)
        yield dict(arm=a,id=n,key=key,target=t['title'],title=p['title'],url=doc['url'] if doc else '',pdf=int(bool(doc)),pred=' '.join(sorted(pred)),ref=' '.join(sorted(labels)),verified=' '.join(sorted(hv)),H=int(bool(hv)),predH=int(bool(pred&HIGH.keys())),refH=int(bool(labels&HIGH.keys())),hit=int(bool(hv&labels)),eligible=int(bool(labels)),exact=int(bool(labels) and labels==pred),tp=len(labels&pred),fp=len(pred-labels) if labels else 0,fn=len(labels-pred),raw=len(first),rawhits=rawhits,submitted=int(bool(first) and rawhits==len(first)),facts=len(facts),bound=sum(validate(f,pages) for f in facts),good=len(good),supported_papers=int(bool(good)),multi=sum(len({str(e['page']) for e in f['evidence']})>1 for f in good),notes=len(notes),kept=sum(any(matches(f,g) for g in good) for f in notes),new=new,effective=effective,reads=sum(t['action'] in ('search','page') for t in trace),turns=len(trace),credentials=int(bool(hv and q.get('credentials'))))
def summarize(rows,a):
    def n(k):return sum(z[k] for z in rows)
    db=sqlite3.connect((root/('main' if a=='full' else a)/'cache/citationscope.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    usage=[json.loads(v) for v, in db.execute("select payload from events where kind='llm'")]
    tok=sum((e.get('usage') or {}).get('total_tokens',0) for e in usage)
    http=sum('attempt' in json.loads(v) for v, in db.execute("select payload from events where kind='http'"))
    return dict(arm=a,N=len(rows),pdf=n('pdf'),verified=n('H'),predH=n('predH'),refH=n('refH'),hit=n('hit'),recall=ratio(n('hit'),n('refH')),eligible=n('eligible'),exact=n('exact'),accuracy=ratio(n('exact'),n('eligible')),f1=ratio(2*n('tp'),2*n('tp')+n('fp')+n('fn')),raw=n('raw'),rawhits=n('rawhits'),rawrate=ratio(n('rawhits'),n('raw')),submitted=n('submitted'),facts=n('facts'),bound=n('bound'),good=n('good'),faith=ratio(n('good'),n('facts')),papers=n('supported_papers'),cross=n('multi'),kept=n('kept'),notes=n('notes'),additional=n('new'),effective=n('effective'),reads=n('reads'),turns=n('turns'),tokens=tok,calls=len(usage),http=http)
if __name__=='__main__':
    allrows=[]
    for group in [systems,pairs]:
        rows=list(records(group))
        allrows+=rows
    export('pairs.csv',allrows)
    totals=[summarize([z for z in allrows if z['arm']==a],a) for a in systems+pairs]
    export('metrics.csv',totals)
    for m in totals:print(*m.values())
    history=list(csv.DictReader((root.parent/'v89-state-01/all-60.csv').open(encoding='utf-8-sig')))
    oldrows=[]
    for h in history:
        if not h['grade']:continue
        line=dict(work=h['work'],title=h['title'],grade=h['grade'])
        for a in systems+pairs:
            group=[v for v in allrows if v['arm']==a and (norm(v['target']).endswith(norm(h['work'])) or norm(h['work']).endswith(norm(v['target']))) and (norm(v['title'])==norm(h['title']) or (v['url'] and v['url']==h['url']))]
            line[a]='not selected' if not group else 'verified' if group[0]['H'] else 'rejected' if group[0]['predH'] else 'no high claim'
        oldrows.append(line)
    export('retention.csv',oldrows)
    from citationscope.report92 import report
    report(root/'main')

