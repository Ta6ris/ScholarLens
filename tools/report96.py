from score96 import *
def ratio(a,b):
    return round(100*a/b,2) if b else None
def export(file,rows):
    with (root/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def summarize():
    results=records()
    assert set(results)<=set(universe())
    rows=[]
    lock=read(root/'silver.lock.json')
    silver={}
    for k in universe():
        p=path('silver',k)
        assert digest(read(p))==lock[p.stem]
        silver[k]=set(read(p)['labels'])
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
            from citationscope.reader96 import index_pages,resolve
            with pymupdf.open(root/'cache'/x['doc']['file']) as pdf:
                spans=index_pages({str(j+1):page.get_text() for j,page in enumerate(pdf)})
            raw={}
            for j,t in enumerate(q['trace']):
                visible={i:spans[i] for i in t['visible']}
                for f in read(root/a/'turns'/q['name']/f'{j}.json')['response'].get('facts') or []:
                    raw[digest(f)]=resolve(f,visible)[0]
            first={norm(spans[i]['quote']) for i in q['trace'][0]['visible']}
            new=[f for f in accepted if any(norm(e['quote']) not in first for e in f['evidence'])]
            assert all(check(f,pages) for f in facts)
            trace=q['trace']
            rows.append(dict(arm=a,target=k[0],id=k[1],rank=q['name'],title=q['citing'],common=int(len(group)==len(arms)),
                silver=' '.join(sorted(gold)),prediction=' '.join(sorted(predicted)),verified_high=' '.join(sorted(positive)),
                gold_h=int(bool(gold&HIGH.keys())),pred_h=int(bool(predicted&HIGH.keys())),valid_h=int(bool(positive)),A=int(bool(positive and q['credentials'])),
                match=int(bool(positive&gold)),eligible=int(bool(gold)),exact=int(bool(gold) and predicted==gold),
                tp=len(gold&predicted),fp=len(predicted-gold) if gold else 0,fn=len(gold-predicted),
                added_evidence=len(new),expanded=int(any(t.get("added") for t in trace)),raw=len(raw),raw_ok=sum(check(f,pages) for f in raw.values()),facts=len(facts),page_ok=sum(check(f,pages) for f in facts),
                faithful=len(accepted),rounds=len(trace),reads=sum(t['action'].startswith(('search ','page ','fixed')) for t in trace),
                errors=sum(len(t['errors']) for t in trace),bound=int(bound),independence=q.get('independence',{}).get('status')))
    export('pairs.csv',rows)
    metrics=[]
    for part in ['all','common',1,2,3]:
        pool=[k for k in silver if part=='all' or part==k[0] or (part=='common' and len(results.get(k,{}))==len(arms))]
        H=sum(bool(silver[k]&HIGH.keys()) for k in pool)
        for a in arms:
            sub=[q for q in rows if q['arm']==a and (q['target'],q['id']) in pool]
            def n(key):return sum(x[key] for x in sub)
            metrics.append(dict(scope=part,arm=a,N=len(sub),union=len(pool),H=H,selected_H=n('gold_h'),high_predictions=n('pred_h'),
                verified=n('valid_h'),A=n('A'),correct_H=n('match'),H_recall=ratio(n('match'),H),H_precision=ratio(n('valid_h'),n('pred_h')),
                eligible=n('eligible'),exact=n('exact'),accuracy=ratio(n('exact'),n('eligible')),
                micro_F1=ratio(2*n('tp'),2*n('tp')+n('fp')+n('fn')),raw=n('raw'),raw_ok=n('raw_ok'),raw_rate=ratio(n('raw_ok'),n('raw')),
                facts=n('facts'),page_ok=n('page_ok'),page_rate=ratio(n('page_ok'),n('facts')),faithful=n('faithful'),faith_rate=ratio(n('faithful'),n('facts')),
                added=n('added_evidence'),expanded=n('expanded'),rounds=n('rounds'),reads=n('reads'),errors=n('errors')))
    export('metrics.csv',metrics)
    save(root/'metrics.json',metrics)
    print('silver',len(silver),sum(bool(g) for g in silver.values()),Counter(t for g in silver.values() for t in g))
    for m in metrics[:7]:print(*m.values())
if __name__=='__main__':summarize()
