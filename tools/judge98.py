"""Blinded source annotation and separate claim adjudication. Never imported by readers."""
import judge97 as prev
from judge97 import *
from citationscope.intents98 import RUBRIC
from citationscope.v92 import Pipeline
out=Path('outputs/benchmark98')
newpairs=['paired','observation','planning','grounding']
def corpus(new=False):
    yield from prev.cases(systems)
    yield from prev.cases(pairs)
    if new:
        original=prev.root,prev.pairs
        try:
            prev.root,prev.pairs=out,newpairs
            prev.systems=['full','react','planner','direct']
            for a in ['full','direct']+newpairs:
                for row in prev.cases([a]):
                    yield ('98'+a,*row[1:])
        finally:prev.root,prev.pairs=original;prev.systems=systems
silver=RUBRIC+"""
Independently reconstruct the COMPLETE set of distinct citation intents from PDF passages. Include both ordinary and high-value intents, look for author-year and numeric references. Identify actual current work vs reported third-party. No evidence from bibliography alone. Return JSON {findings:[{intent,page,quote}]}. For each supported label supply a short exact continuous original substring (15-180 characters) and physical PDF page. Empty findings if no reliable link."""
audit=RUBRIC+"""
Blind audit. Evaluate each claim using ONLY its own quotes. Never infer from another claim. Require target link by name or corresponding reference. Return JSON {rows:{id:[entailment,attribution,intent_ok,high]}} using integer 0/1 for every supplied id. entailment: all stated content supported by quote, independent of label. attribution: actor, object, beneficiary assigned correctly. intent_ok: label matches the supported action per rubric, including ordinary background and comparison. high: explicit specific target praise, actual method adoption or concrete inheritance and modification only. For a correct background example return [1,1,1,0]."""
def prepare(t,pages):
    d=source(t,pages)
    # Search all pages independently of any investigator's predictions.
    name=t['authors'][0]['name'].split()[-1]
    pat=re.escape(name)+r'.{0,60}(?:'+str(t['year'])+'|'+str(t['year']-1)+')'
    cues=[pat]+[re.escape(s).replace('-',r'[-\s]*') for s in [alias(Paper.model_validate(t)),t['title'].split(':')[0]] if s and len(s)>2]
    windows=[]
    for p,v in pages.items():
        for match in re.finditer('|'.join(cues),v,re.I|re.S):
            windows.append((p,max(0,match.start()-680),match.end()+950))
    for p,v in d.pop('passages'):
        start=pages[p].find(v)
        if start>=0:windows.append((p,start,start+len(v)))
    merged=[]
    for p,i,j in sorted(windows,key=lambda a:(int(a[0]),a[1])):
        if merged and merged[-1][0]==p and merged[-1][2]>=i:merged[-1][2]=max(merged[-1][2],j)
        else:merged.append([p,i,j])
    d['passages']=[[p,pages[p][i:j]] for p,i,j in merged]
    return d
def evaluate(new=False):
    groups=collections.defaultdict(list)
    for row in corpus(new):
        if row[-1]:groups[row[2]].append(row)
    print(len(groups),'unique PDFs by target',flush=True)
    folder=out/'assessment'
    lock=folder/'protocol.json'
    protocol=dict(silver=silver,audit=audit,model=MODEL,source=digest(Path(__file__).read_text(encoding='utf-8-sig').split('def evaluate')[0]))
    if lock.exists():
        # Only the list of systems expanded after the historical pass.
        original=Path(__file__).read_text(encoding='utf-8-sig').split('def evaluate')[0]
        original=original.replace("            prev.systems=['full','react','planner','direct']\n","").replace("['full','direct']+newpairs","['full']+newpairs").replace(';prev.systems=systems','')
        assert read(lock) in (protocol,dict(protocol,source=digest(original)))
        if new:save(folder/'expanded_protocol.json',protocol)
    else:save(lock,protocol)
    g=Pipeline(folder,Scope.model_validate(dict(cfg,llm_budget=4500)),Settings(harness_version='V9.7',openai_model=MODEL))
    g.settings=g.settings.model_copy(update=dict(openai_requests_per_minute=96))
    def one(k):
        a,n,_,t,p,pdf,q,doc=groups[k][0]
        labels=folder/'silver'/(k+'.json')
        path=folder/'votes'/(k+'.json')
        items={digest(f)[:16]:f for row in groups[k] for f in row[6]['facts']}
        votes=read(path) if path.exists() else {}
        if labels.exists() and items.keys()<=votes.keys():return
        pages=pages_of(pdf,doc)
        d=prepare(t,pages)
        d['citing']=p['title']
        with g.session() as rt:
            def ask(prompt,data):
                response=rt.model.ask('blind98',data,experiment_prompt=prompt)
                if response is None:raise RuntimeError('model paused '+k)
                return response
            if not labels.exists():
                chunks=[[]]
                for pg,v in d['passages']:
                    for pos in range(0,len(v),28000):
                        if sum(len(z[1]) for z in chunks[-1])+len(v[pos:pos+29000])>38000:chunks.append([])
                        chunks[-1].append([pg,v[pos:pos+29000]])
                findings=[]
                for chunk in chunks:
                    if chunk:findings.extend(ask(silver,dict(d,passages=chunk))['findings'])
                good=[f for f in findings if valid(f,pages) and f.get('intent') in INTENTS]
                save(labels,dict(raw=findings,valid=good,labels=sorted({f['intent'] for f in good}),source=digest(d)))
            for attempt in range(3):
                keys=sorted(items.keys()-votes.keys())
                for j in range(0,len(keys),10):
                    batch={key:items[key] for key in keys[j:j+10]}
                    data={h:d[h] for h in ('target','year','author','references','citing')}
                    ans=ask(audit,dict(data,claims=batch,attempt=attempt))
                    for key,v in ans.get('rows',{}).items():
                        if key in batch and isinstance(v,list) and len(v)==4 and all(b in (0,1) for b in v):votes[key]=v
                    import time
                    for delay in range(6):
                        try:
                            save(path,votes)
                            break
                        except PermissionError:
                            if delay==5:raise
                            time.sleep(.15*(delay+1))
            if not items.keys()<=votes.keys():raise RuntimeError(k)
            if not path.exists():save(path,votes)
    with ThreadPoolExecutor(14) as pool:list(pool.map(one,sorted(groups)))
# Register the additional arm only after collection is complete.
# The original blind rubric and source extraction stay locked.
if len(list((out/'memory/results').glob('*.json')))==60:
    newpairs.append('memory')
if __name__=='__main__':evaluate('new' in sys.argv)
