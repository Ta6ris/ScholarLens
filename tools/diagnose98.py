from report98 import *
import sqlite3
rows=list(csv.DictReader((out/'details.csv').open(encoding='utf-8-sig')))
h=list(csv.DictReader((out/'retention.csv').open(encoding='utf-8-sig')))
budget=[]
for a in ['react','planner','98direct','98full','98paired','98planning','98observation','98grounding']+(['98memory'] if 'memory' in newpairs else []):
    folder=(out/a[2:] if a.startswith('98') else root/a) if a!='98full' else out/'main'
    db=sqlite3.connect((folder/'cache/citationscope.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    usage=[json.loads(v) for v, in db.execute("select payload from events where kind='llm'")]
    tokens=sum((v.get('usage') or {}).get('total_tokens',0) for v in usage)
    http=sum('attempt' in json.loads(v) for v, in db.execute("select payload from events where kind='http'"))
    budget.append(dict(group=a,requests=len(usage),tokens=tokens,http=http))
    assert len(usage)<=540 and http<=4000 and tokens<=8000000
export('usage.csv',budget)
print(budget)
for a in ['full','98full','paired','98paired','98planning','98observation','98grounding']+(['98memory'] if 'memory' in newpairs else []):
    print(a,collections.Counter(z[a] for z in h))
for a in ['98full','98paired']:
    for b in (['full'] if a=='98full' else ['paired','98planning','98observation','98grounding']+(['98memory'] if 'memory' in newpairs else [])):
        A={v['key']:v for v in rows if v['arm']==a}
        B={v['key']:v for v in rows if v['arm']==b}
        joint=A.keys()&B.keys()
        print(a,b,len(joint),[(x,sum(int(d[k][x]) for k in joint)) for d in (A,B) for x in ('H','hit','strict','facts','faith')])
        if a=='98paired':
            print(collections.Counter((A[k]['H'],B[k]['H']) for k in joint))
print([(v['id'],v['title'][:26],v['hv']) for v in rows if v['arm']=='98full' and v['H']=='1'])
print([(v['title'][:26],v['full'],v['98full']) for v in h])

