"""Read-only post-run analysis. No imports from any live or historical driver."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from citationscope.v90 import norm

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def reference_pairs(md):
    works={i:norm(t.split('（')[0]) for i,t in re.findall(r'\| (P\d+) \| \[([^\]]+)\]',md)}
    result={}
    for line in md.splitlines():
        if line.startswith("### P"):target=line[4:7]
        if line.startswith("#### E"):
            key,title=line[5:].split(" — ",1)
            result[key]=(works[target],norm(title.split('（')[0]))
    return result

def summarize(root,reference):
    spec=read(root/'scope.json')
    rows=read(root/'summary.json')
    if len(rows)!=spec['scope']['representatives']*spec['scope']['candidates_per_work']:
        raise ValueError('incomplete run')
    out={}
    for i,rep in enumerate(read(root/'representatives.json'),1):
        d=read(root/f'graph-{i}.json')
        title=rep['paper']['title']
        group=[x for x in rows if x['id'].startswith(str(i)+'-')]
        rank=read(root/f'rank-{i}.json')['ids']
        previews=[read(p) for p in root.glob(f'previews/{i}-*.json')]
        raw=[read(root/'results'/(x['id']+'.json')) for x in group]
        trace=[s for x in raw for s in x['trace']]
        creds=[(x['name'],a['name'],[h['title'] for h in a['distinctions']]) for x in raw for a in x['credentials']]
        refs={}
        for key,(t,c) in reference.items():
            strict=t==norm(title)
            names=spec['scope'].get('representative_titles',[])
            if not strict and not (len(names)>=i and t==norm(names[i-1]+title)):continue
            cid=next((x['id'] for x in d['pool'] if norm(x['paper']['title'])==c),None)
            ix=rank.index(cid) if cid in rank else None
            refs[key]=dict(strict_title=strict,graph=bool(cid),preview=any(x['id']==cid for x in previews),
                           rank=ix+1 if ix is not None else None,grade=group[ix]['grade'] if ix is not None else '')
        out[title]=dict(pool=len(d['pool']),preview=len(previews),pdf=sum(bool(x['doc']) for x in previews),
            located=sum(bool(x['spans']) for x in previews),selected=len(group),
            submitted=sum(bool(x['submitted']) for x in group),accepted=sum(bool(x['accepted']) for x in group),
            facts=sum(x['submitted'] for x in group),supported=sum(x['supported'] for x in group),
            verified_facts=sum(x['accepted'] for x in group),predicted=sum(x['predicted_high'] for x in group),
            B=sum(bool(x['grade']) for x in group),A=sum(x['grade']=='A' for x in group),
            finished=sum(x['stop']=='finish' for x in group),rounds=len(trace),
            extra=sum(x['rounds']>1 for x in group),repair=sum('receipt' in s for s in trace),
            errors=Counter(e[1] for s in trace for e in s['errors']),
            independence=Counter(x['independence'] for x in group if x['grade']),credentials=creds,refs=refs)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('reference',type=Path)
    args=parser.parse_args()
    data=summarize(args.root,reference_pairs(args.reference.read_text(encoding='utf8')))
    print(json.dumps(data,ensure_ascii=False,indent=2))

