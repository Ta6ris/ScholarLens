from score95 import *
def ratio(a,b):
    return round(100*a/b,2) if b else None
def export(file,rows):
    with (root/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def summarize():
    results=records()
    assert set(results)==set(universe())
    rows=[]
    silver={}
    for k,group in sorted(results.items()):
        data,pages=source(k)
        x=read(path('previews',k))
        ref=read(path('silver',k))
        assert ref['hash']==digest(data)
        gold=silver[k]=set(ref['labels'])
        votes=read(path('audit',k))['votes']
        bound=bool(x.get('reference') and x.get('spans') and x.get('doc'))
        for a,q in group.items():
            facts=q['facts']
            predicted={f['intent'] for f in facts}
            accepted=[f for f in facts if bound and check(f,pages) and all(votes[digest(f)[:12]][:3])]
            positive={f['intent'] for f in accepted if f['intent'] in HIGH and votes[digest(f)[:12]][3]}
            raw={digest(f):f for p in (root/a/'turns'/q['name']).glob('*.json') for f in read(p)['response'].get('facts') or []}
            trace=q['trace']
            rows.append(dict(arm=a,target=k[0],id=k[1],rank=q['name'],title=q['citing'],common=int(len(group)==len(arms)),
                silver=' '.join(sorted(gold)),prediction=' '.join(sorted(predicted)),verified_high=' '.join(sorted(positive)),
                gold_h=int(bool(gold&HIGH.keys())),pred_h=int(bool(predicted&HIGH.keys())),valid_h=int(bool(positive)),A=int(bool(positive and q['credentials'])),
                match=int(bool(positive&gold)),eligible=int(bool(gold)),exact=int(bool(gold) and predicted==gold),
                tp=len(gold&predicted),fp=len(predicted-gold) if gold else 0,fn=len(gold-predicted),
                raw=len(raw),raw_ok=sum(check(f,pages) for f in raw.values()),facts=len(facts),page_ok=sum(check(f,pages) for f in facts),
                faithful=len(accepted),rounds=len(trace),reads=sum(t['action']!='finish' for t in trace),
                errors=sum(len(t['errors']) for t in trace),bound=int(bound),independence=q.get('independence',{}).get('status')))
    export('pairs.csv',rows)
    metrics=[]
    for part in ['all','common',1,2,3]:
        pool=[k for k,g in results.items() if part=='all' or part==k[0] or (part=='common' and len(g)==len(arms))]
        H=sum(bool(silver[k]&HIGH.keys()) for k in pool)
        for a in arms:
            sub=[q for q in rows if q['arm']==a and (q['target'],q['id']) in pool]
            def n(key):return sum(x[key] for x in sub)
            metrics.append(dict(scope=part,arm=a,N=len(sub),union=len(pool),H=H,selected_H=n('gold_h'),high_predictions=n('pred_h'),
                verified=n('valid_h'),A=n('A'),correct_H=n('match'),H_recall=ratio(n('match'),H),H_precision=ratio(n('valid_h'),n('pred_h')),
                eligible=n('eligible'),exact=n('exact'),accuracy=ratio(n('exact'),n('eligible')),
                micro_F1=ratio(2*n('tp'),2*n('tp')+n('fp')+n('fn')),raw=n('raw'),raw_ok=n('raw_ok'),raw_rate=ratio(n('raw_ok'),n('raw')),
                facts=n('facts'),page_ok=n('page_ok'),page_rate=ratio(n('page_ok'),n('facts')),faithful=n('faithful'),faith_rate=ratio(n('faithful'),n('facts')),
                rounds=n('rounds'),reads=n('reads'),errors=n('errors')))
    export('metrics.csv',metrics)
    save(root/'metrics.json',metrics)
    print('silver',len(silver),sum(bool(g) for g in silver.values()),Counter(t for g in silver.values() for t in g))
    for m in metrics[:7]:print(*m.values())
if __name__=='__main__':summarize()
