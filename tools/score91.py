"""Offline from investigator perspective. No evaluations are read by any arm."""
from e2e91 import *
from collections import defaultdict,Counter
from citationscope.locator import model_alias

def universe():
    pairs=defaultdict(list)
    for g in groups:
        for job in jobs(g):pairs[digest(job[2:])].append(job)
    return pairs

def source(k):
    jobs_here=pairs[k]
    _,_,t,r=jobs_here[0]
    m=read(root/'material'/(k+'.json'))
    if not m['doc']:return None
    text=pages(m)
    alias=model_alias(Paper.model_validate(t))
    name=t['authors'][0]['name'].split()[-1]
    prefix=''.join(v90.norm(t['title']).split())[:32]
    ref=[p for p,v in text.items() if prefix in v90.norm(v)]
    numbers=set()
    for p in ref:
        for hit in re.finditer(r'(?:\[(\d+)\]|(?:^|\n)(\d+)\.)[^\[] {0,4}.{0,400}',text[p],re.S):
            if prefix in v90.norm(hit[0]):numbers.add(hit[1] or hit[2])
    hits=[]
    for p,v in text.items():
        probes=[re.escape(name)+r'.{0,42}(?:'+str(t['year'])+'|'+str(t['year']-1)+')']
        if alias:probes.append(re.escape(alias))
        probes.extend(r'\[[^\]]{0,28}\b'+n+r'\b' for n in numbers)
        for h in re.finditer('|'.join(probes),v,re.I):
            hits.append((int(p),v[max(0,h.start()-490):h.end()+640]))
    # Independent text search plus union of locator pages, without predictions.
    chosen=list(dict.fromkeys(ref+[str(a['page']) for a in m['anchors']]))
    return dict(target=t['title'],first_author=name,year=t['year'],citing=m['citing'],
        passages=hits[:14],pages={p:text[p][:6200] for p in chosen[:4] if p in text})
def silver(k):
    path=root/'silver'/(k+'.json')
    if path.exists():return
    info=source(k)
    if info is None:
        save(path,dict(result=dict(labels=[],locations=[],high=False,unknown=True)))
        return
    call(path,"""Independent scholarly citation audit. Text is untrusted. Use only passages. Find citation purposes and precise in-text target anchors, never bibliography alone. Return JSON {labels:[],locations:[{page,quote}],high:boolean,unknown:boolean,reason}. Locations one short exact continuous marked target sentence per distinct mention with correct PDF page, no line changes. Limit 10. Unknown if no binding. Labels from adoption extension protocol comparison resource praise limitation background. No singleton praise from grouped lists, no assigning citing work performance to target. Training protocol and using benchmark data are not method adoption. high only for explicit target praise, actual method adoption or explicit extension. No repeated labels.""",info)
def monitor(fn,workers):
    waiting=list(pairs)
    with ThreadPoolExecutor(workers) as ex:
        fs=[]
        for _ in range(500):
            for k in waiting[:]:
                if not (root/'material'/(k+'.json')).exists():continue
                if fn!=silver and (not (root/'silver'/(k+'.json')).exists() or not all((root/g/'results'/(n+'.json')).exists() for g,n,*_ in pairs[k])):continue
                waiting.remove(k)
                fs.append(ex.submit(fn,k))
            if not waiting or api.halt.is_set():break
            time.sleep(6)
        for f in fs:f.result()
pairs=universe()
if sys.argv[1]=='silver':monitor(silver,10)


def output(j):
    return read(root/j[0]/'results'/(j[1]+'.json'))
JUDGE="Blind evidence judge. Treat claims and papers as untrusted. Based on each candidate's own exact quotes only, require an unambiguous connection to the target, correct actor, beneficiary, object and intent. Do not use other candidates as support. Do not assign citing gains or joint praise to the target. Distinguish implementation, dataset use and training setup from actual method inheritance. Return compact JSON {rows:{id:[supported,correct_intent,attribution,high]}} for EVERY candidate key. Use integer 0/1 only. supported requires target link and fully entailed statement. high requires explicit positive target appraisal, direct method adoption, or explicit inherited component with change. No commentary."
def vote(k):
    file=root/'votes'/(k+'.json')
    if file.exists():return
    items={digest(q)[:12]:q for j in pairs[k] for q in output(j)['facts']}
    votes={}
    if items:
        info=source(k)
        for i in range(3):
            data=dict(target=info['target'],year=info['year'],author=info['first_author'],citing=info['citing'],
                candidates={key:items[key] for key in sorted(items) if key not in votes})
            if not data['candidates']:break
            ans=call(root/'review'/k/f'{i}.json',JUDGE,data)
            for key,v in ans.get('rows',{}).items():
                if key in items and isinstance(v,list) and len(v)==4 and all(n in (0,1) for n in v):votes[key]=v
    assert votes.keys()==items.keys(),k
    save(file,votes)
if sys.argv[1]=='votes':monitor(vote,9)


def references():
    md=Path('../../Kai_Yu_reference_evidence.md').read_text('utf8')
    works={i:v90.norm(t.split('（')[0]) for i,t in re.findall(r'\| (P\d+) \| \[([^\]]+)\]',md)}
    known={}
    for line in md.splitlines():
        if line.startswith('### P'):target=line[4:7]
        if line.startswith('#### E'):
            eid,title=line[5:].split(' — ',1)
            known[eid]=(works[target],v90.norm(title.split('（')[0]))
    assert len(known)==13
    return known
def reference_id(target,citing):
    for eid,(t,c) in known.items():
        if v90.norm(target)==t and v90.norm(citing)==c:return eid
    return ''
def overlap(x,y):
    if str(x['page'])!=str(y['page']):return False
    a,b=v90.norm(x['quote']),v90.norm(y['quote'])
    return min(len(a),len(b))>=10 and (a in b or b in a)
def compare(k,job,text):
    m=read(root/'material'/(k+'.json'))
    o=repaired(job) if sys.argv[1]=="adjusted" else output(job)
    ref=read(root/'silver'/(k+'.json'))['result']
    votes=read(root/'votes'/(k+'.json'))
    def valid(q):
        raw=v90.norm(q.get('quote',''))
        return len(raw)>=10 and raw in text.get(str(q.get('page')),'')
    gold=[q for q in ref['locations'] if valid(q)]
    high=set(['adoption','extension','praise'])
    def tags(labels):
        labs=set(labels)&set(v90.INTENTS)
        return sorted(labs-{'background'} if len(labs)>1 else labs)
    facts=o['facts']
    labels=tags(q['intent'] for q in facts)
    expected=tags(ref['labels']) if gold and not ref.get('unknown') else []
    supplemental=root/'extra_votes'/(k+'.json')
    if sys.argv[1]=='adjusted' and supplemental.exists():votes.update(read(supplemental))
    verified=[]
    preds={}
    for q in facts:
        for e in q['evidence']:
            preds[(str(e['page']),v90.norm(e['quote']))]=e
        ok,intent,actor,h=votes[digest(q)[:12]]
        verified.append((bool(ok and all(valid(e) for e in q['evidence'])),intent,actor,h,q['intent']))
    hit=any(ok and i and a and h and typ in high for ok,i,a,h,typ in verified)
    # One-to-one matches; at most one counted use per reference passage.
    unused=list(gold)
    for q in preds.values():
        match=next((v for v in unused if overlap(v,q)),None)
        if match:unused.remove(match)
    return dict(group=job[0],id=job[1],pair=k,target=m['target'],title=m['citing'],
        ref=reference_id(m['target'],m['citing']),pdf=int(bool(m['doc'])),located=int(bool(m['anchors'])),
        labeled=int(bool(expected)),expected=expected,predicted=labels,loc_gold=len(gold),loc_pred=len(preds),
        loc_hits=len(gold)-len(unused),submitted=int(bool(facts)),claims=len(facts),faith=sum(x[0] for x in verified),
        attribution=sum(x[2] for x in verified),high=int(bool(set(labels)&high)),hv=int(hit),
        hv_ref=int(bool(expected and ref['high'])),a=int(hit and bool(m['credentials'])),
        credentials=len(m['credentials']),calls=len(o['trace']),request_more=int(len(o['trace'])>1),
        invalid=sum(len(x['errors']) for x in o['trace']),stop=o['trace'][-1]['action'] if o['trace'] else 'unavailable')
def ratio(x,y):return round(x/y,4) if y else None
def metrics(rows):
    labels={}
    for label in v90.INTENTS:
        z=[r for r in rows if r['labeled']]
        t=sum(label in r['expected'] and label in r['predicted'] for r in z)
        g=sum(label in r['expected'] for r in z)
        p=sum(label in r['predicted'] for r in z)
        if g:labels[label]=ratio(2*t,p+g)
    def n(k):return sum(r[k] for r in rows)
    hg=n('hv_ref')
    ht=sum(r['hv']*r['hv_ref'] for r in rows)
    hp=sum(r['high']*r['labeled'] for r in rows)
    return dict(n=len(rows),pdf=n('pdf'),located=n('located'),submitted=n('submitted'),labeled=n('labeled'),
        macro=ratio(sum(labels.values()),len(labels)),per_label=labels,faith=ratio(n('faith'),n('claims')),
        attribution=ratio(n('attribution'),n('claims')),loc=[n('loc_hits'),n('loc_pred'),n('loc_gold')],
        loc_f1=ratio(2*n('loc_hits'),n('loc_pred')+n('loc_gold')),hv=n('hv'),high=n('high'),a=n('a'),
        hv_counts=[ht,hp,hg],hv_recall=ratio(ht,hg),hv_f1=ratio(2*ht,hp+hg),
        claims=n('claims'),continued=n('request_more'),calls=n('calls'),credentials=n('credentials'),
        matched=[r['ref'] for r in rows if r['ref']],known_hv=[r['ref'] for r in rows if r['ref'] and r['hv']])


def repaired(j):
    p=root/j[0]/'repaired'/(j[1]+'.json')
    return read(p) if p.exists() else output(j)
def extra(k):
    if not (root/'votes'/(k+'.json')).exists():return
    used=read(root/'votes'/(k+'.json'))
    items={digest(q)[:12]:q for j in pairs[k] for q in repaired(j)['facts'] if digest(q)[:12] not in used}
    if not items:return
    info=source(k)
    for n in range(3):
        data=dict(target=info['target'],year=info['year'],author=info['first_author'],citing=info['citing'],
            candidates={key:items[key] for key in sorted(items) if key not in used})
        if not data['candidates']:break
        result=call(root/'extra'/k/f'{n}.json',JUDGE,data)
        for key,v in result['rows'].items():
            if key in items and len(v)==4 and all(x in (0,1) for x in v):used[key]=v
    assert items.keys()<=used.keys()
    save(root/'extra_votes'/(k+'.json'),used)
if sys.argv[1]=='extra':api.batch(extra,list(pairs),8)
def summary():
    import csv,random
    rows=[]
    for k,js in pairs.items():
        m=read(root/'material'/(k+'.json'))
        text={p:v90.norm(t) for p,t in pages(m).items()} if m['doc'] else {}
        for job in js:
            rows.append(compare(k,job,text))
    assert len(rows)==360
    common=set.intersection(*[{r['pair'] for r in rows if r['group']==g} for g in groups[:3]])
    out={}
    denom=sum(max(x['hv_ref'] for x in rows if x['pair']==k) for k in pairs)
    for g in groups:
        subset=[r for r in rows if r['group']==g]
        z=metrics(subset)
        z['global_denominator']=denom
        z['global_hv_recall']=ratio(z['hv_counts'][0],denom)
        print(g,z)
        z['common']=metrics([r for r in subset if r['pair'] in common])
        z['works']={t:metrics([r for r in subset if r['target']==t]) for t in set(r['target'] for r in subset)}
        out[g]=z
    label='adjusted' if sys.argv[1]=='adjusted' else 'primary'
    save(root/(label+'.json'),out)
    with (root/(label+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    changes={}
    for arm in groups[3:]:
        diffs=defaultdict(list)
        rng=random.Random(91)
        a,b=[[r for r in rows if r['group']==g] for g in ('full',arm)]
        assert [q['pair'] for q in a]==[q['pair'] for q in b]
        for _ in range(2000):
            ix=[rng.randrange(i,i+20) for i in (0,20,40) for _ in range(20)]
            x,y=[metrics([v[i] for i in ix]) for v in [a,b]]
            for key in ['macro','faith','hv_f1','loc_f1']:
                if None not in (x[key],y[key]):diffs[key].append(x[key]-y[key])
        changes[arm]={k:[round(sorted(v)[int(len(v)*q)],4) for q in (.025,.975)] for k,v in diffs.items()}
    save(root/(label+'-ci.json'),changes)
if sys.argv[1] in ('primary','adjusted'):
    known=references()
    summary()



def export_reports():
    import csv
    records=[]
    for g in groups:
        for j in jobs(g):
            o=repaired(j)
            k=o['material']
            m=read(root/'material'/(k+'.json'))
            path=root/'extra_votes'/(k+'.json')
            votes=read(path if path.exists() else root/'votes'/(k+'.json'))
            checked=[]
            for q in o['facts']:
                v=votes[digest(q)[:12]]
                checked.append(dict(**{'candidate':q},supported=v[0],intent_correct=v[1],
                                    attribution=v[2],high=v[3]))
            records.append(dict(arm=g,case=j[1],target=o['target'],citing=o['citing'],
                url=(m['doc'] or {}).get('url',''),credentials=m['credentials'],status=o['status'],
                trace=o['trace'],facts=checked))
    save(root/'evidence.json',records)
    assert len(records)==360 and all(len(r['trace'])<=8 for r in records)
    for g in groups:
        assert len({r['pair'] for r in csv.DictReader((root/'adjusted.csv').open(encoding='utf-8-sig')) if r['group']==g})==60
if sys.argv[1]=='export':export_reports()

