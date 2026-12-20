from judge98 import *
from citationscope.report92 import HIGH
import csv,sqlite3
def export(path,rows):
    with (out/path).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def rate(x,y):return round(100*x/y,2) if y else None
def results(new):
    folder=out/'assessment'
    cache={}
    first={}
    for a,n,k,t,p,pdf,q,doc in corpus(new):
        if k not in cache:
            if doc:
                labels=read(folder/'silver'/(k+'.json'))
                cache[k]=set(labels['labels']),read(folder/'votes'/(k+'.json')),pages_of(pdf,doc)
            else:cache[k]=set(),{},{}
        gold,votes,pages=cache[k]
        trace=q.get('trace',[])
        if a.startswith('98') and a not in ('98full','98direct'):
            first.setdefault(n,(k,q['initial_hash']))
            assert first[n]==(k,q['initial_hash'])
        facts=q['facts']
        scores=[votes[digest(f)[:16]] for f in facts]
        exact=[validate(f,pages) for f in facts]
        strict=[ok and all(v[:3]) for ok,v in zip(exact,scores)]
        hv={f['intent'] for f,ok,v in zip(facts,strict,scores) if ok and v[3] and f['intent'] in HIGH}
        pred={f['intent'] for f in facts}
        added=0
        productive=0
        if a.startswith('98') and a!='98direct' and doc:
            spans=index_pages(pages)
            matched=set()
            for f,ok in zip(facts,strict):
                if not ok:continue
                hits=[j for j,z in enumerate(trace) if any(str(e['page'])==spans[i]['page'] and norm(e['quote']) in norm(spans[i]['quote']) for i in z['visible'] for e in f['evidence'])]
                extra=any(not any(str(e['page'])==spans[i]['page'] and norm(e['quote']) in norm(spans[i]['quote']) for i in trace[0]['visible']) for e in f['evidence'])
                if extra:added+=1
                if hits and min(hits)>0:matched.add(min(hits))
            productive=len(matched)
        raw_n=raw_ok=0
        if a.startswith('98') and doc:
            if a=='98direct':
                raw=q.get('raw',[])
                raw_n=len(raw)
                raw_ok=sum(isinstance(f,dict) and validate(f,pages) for f in raw)
            else:
                from citationscope.reader96 import resolve
                home=out/('main' if a=='98full' else a[2:])
                for j,step in enumerate(trace):
                    if step['action'] in ('page','search') and j+1<len(trace):continue
                    path=home/'turns'/(n if a=='98full' else n+'.json')/f'{j}.json'
                    raw=read(path)['response'].get('facts') or []
                    raw_n=len(raw)
                    shown={key:spans[key] for key in step['visible']}
                    if a=='98grounding':
                        raw_ok=sum(isinstance(f,dict) and validate(f,pages) for f in raw)
                    else:
                        raw_ok=sum(resolve(f,shown)[0] is not None for f in raw)
                    break
        if a=='98full':
            save(out/'main'/'votes'/(n+'.json'),dict(hash=digest(q),votes={digest(f)[:12]:[v[0],v[2],v[1],v[3]] for v,f in zip(scores,facts)}))
        yielding=dict(arm=a,id=n,target=t['title'],title=p['title'],url=doc['url'] if doc else '',key=k,pdf=int(bool(doc)),pred=' '.join(sorted(pred)),ref=' '.join(sorted(gold)),hv=' '.join(sorted(hv)),H=int(bool(hv)),A=int(bool(hv and q.get('credentials'))),predH=int(bool(pred&HIGH.keys())),refH=int(bool(gold&HIGH.keys())),hit=int(bool(hv&gold)),eligible=int(bool(gold)),exact=int(bool(gold) and gold==pred),tp=len(gold&pred),fp=len(pred-gold) if gold else 0,fn=len(gold-pred),facts=len(facts),bound=sum(exact),support=sum(ok and v[0] for ok,v in zip(exact,scores)),attr=sum(ok and v[1] for ok,v in zip(exact,scores)),faith=sum(ok and all(v[:2]) for ok,v in zip(exact,scores)),strict=sum(strict),new=added,productive=productive,reads=sum(z['action'] in ('page','search') for z in trace),rounds=len(trace),submitted=raw_n,failed=raw_n-raw_ok)
        yield yielding
def summary(rows):
    def n(key):return sum(r[key] for r in rows)
    return dict(arm=rows[0]['arm'],N=len(rows),pdf=n('pdf'),H=n('H'),A=n('A'),predH=n('predH'),hit=n('hit'),refH=n('refH'),eligible=n('eligible'),exact=n('exact'),accuracy=rate(n('exact'),n('eligible')),F1=rate(2*n('tp'),2*n('tp')+n('fp')+n('fn')),facts=n('facts'),bound=n('bound'),support=n('support'),attr=n('attr'),faith=n('faith'),faith_rate=rate(n('faith'),n('facts')),strict=n('strict'),strict_rate=rate(n('strict'),n('facts')),new=n('new'),productive=n('productive'),reads=n('reads'),rounds=n('rounds'),submitted=n('submitted'),failed=n('failed'))
def same(x,y):
    return norm(x).endswith(norm(y)) or norm(y).endswith(norm(x))
def history(rows,arms,suffix):
    ret=[]
    for h in csv.DictReader((root.parent/'v89-state-01/all-60.csv').open(encoding='utf-8-sig')):
        if not h['grade']:continue
        entry=dict(target=h['work'],title=h['title'],grade=h['grade'])
        for a in arms:
            m=[v for v in rows if v['arm']==a and same(v['target'],h['work']) and (norm(v['title'])==norm(h['title']) or v['url']==h['url'])]
            entry[a]='absent' if not m else 'verified' if m[0]['H'] else 'rejected' if m[0]['predH'] else 'no high claim'
        ret.append(entry)
    export('retention'+suffix+'.csv',ret)
if __name__=='__main__':
    new='new' in sys.argv
    suffix='' if new else '_97'
    rows=list(results(new))
    arms=list(dict.fromkeys(r['arm'] for r in rows))
    export('details'+suffix+'.csv',rows)
    totals=[summary([r for r in rows if r['arm']==a]) for a in arms]
    export('metrics'+suffix+'.csv',totals)
    export('works'+suffix+'.csv',[dict(direction=i,**summary([r for r in rows if r['arm']==a and r['id'][0]==i])) for a in arms for i in '123'])
    history(rows,arms,suffix)
    if new:
        from citationscope.report92 import report
        report(out/'main')
        assert (out/'metrics.csv').read_bytes().startswith((out/'metrics_97.csv').read_bytes())
    for row in totals:print(*row.values())

