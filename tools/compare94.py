"""Offline paired comparison. Never used by the investigator."""
from pathlib import Path
from collections import Counter
import sys
from citationscope.v7 import read, save, digest
from citationscope.v90 import norm
from citationscope.store import Store

FIELDS = ('target','citing','initial','reference','anchors','contribution','page_count',
          'authors','target_authors','credentials','independence','focus_name')


def records(root, indices, paired_inputs=None):
    store = Store(root/'cache','live')
    events = store.events('llm')
    store.close()
    calls = {digest(e['input']):e for e in events if e['prompt'].startswith('facts_') and 'input' in e}
    summaries = {s['id']:s for s in read(root/'summary.json')}
    for index in indices:
        for n,cid in enumerate(read(root/f'rank-{index}.json')['ids'],1):
            name=f'{index}-{n:02}'
            q=read(root/f'results/{name}.json')
            audit=read(root/f'votes/{name}.json')
            if digest(q)!=audit['hash'] or q['cid']!=cid:
                raise ValueError(name)
            trace=q['trace']
            turns=[calls[read(root/f'turns/{name}/{i}.json')['input_hash']] for i in range(len(trace))]
            initial=turns[0]['input']
            base=dict(initial)
            if paired_inputs is not None:
                first=paired_inputs.setdefault(name,initial)
                length=len(first['initial'])
                hints=[dict(page=h['page'],text=h['snippet']) for h in first['unread_hits']]
                if any(x not in hints for x in initial['initial'][length:]):
                    raise ValueError('Unmatched navigation excerpt: '+name)
                base['initial']=initial['initial'][:length]
                if first['contribution_types']!=initial['contribution_types']:
                    raise ValueError('Changed contribution types')
            accepted=[f for f in q['facts'] if all(audit['votes'][digest(f)[:12]][:3])]
            def unseen(e):
                return not any(str(v['page'])==str(e['page']) and norm(e['quote']) in norm(v['text'])
                               for v in initial['initial'])
            reads=[t for t in trace if t['action']!='finish']
            votes=list(audit['votes'].values())
            if len(accepted)!=summaries[name]['accepted']:
                raise ValueError('Unbound reference')
            scores=dict(papers=1, facts=len(votes), supported=sum(v[0] for v in votes),
                intent=sum(v[1] for v in votes), attribution=sum(v[2] for v in votes),
                accepted=len(accepted), verified=int(bool(accepted)), high=int(bool(summaries[name]['grade'])),
                A=int(summaries[name]['grade']=='A'), requested=int(bool(reads)),
                new_text=int(any(t.get('new_pages') for t in trace) if paired_inputs is not None else
                             any(t['input']['initial']!=initial['initial'] for t in turns)),
                new_evidence=int(any(unseen(e) for f in accepted for e in f['evidence'])),
                corrections=int(any(t['action']=='finish' and t.get('receipt') for t in trace)),
                rounds=len(trace),tokens=sum(t['usage']['total_tokens'] for t in turns))
            if paired_inputs is not None:
                for i,t in enumerate(turns):
                    kind='first' if not i else ('repair' if trace[i-1]['action']=='finish' else 'read')
                    scores[kind+'_tokens']=scores.get(kind+'_tokens',0)+t['usage']['total_tokens']
            yield dict(id=name,title=q['citing'],preview=q['preview'],inputs=digest({k:base.get(k) for k in FIELDS}),
                       grade=summaries[name]['grade'],accepted=[f['intent'] for f in accepted],scores=scores)


def compare(source,root):
    paired=read(root/'paired.json')
    indices=paired['indices']
    shared=None
    if (source/'paired.json').exists():
        if read(source/'paired.json')!=paired:
            raise ValueError('Different frozen works')
        indices=list(range(1,len(indices)+1))
        shared={}
    rows=[]
    for old,new in zip(records(source,indices,shared),records(root,range(1,len(indices)+1),shared),strict=True):
        if old['inputs']!=new['inputs'] or old['preview']!=new['preview']:
            raise ValueError('Changed initial evidence: '+old['id'])
        rows.append(dict(old=old,new=new))
    totals={}
    for i in indices:
        subset=[r for r in rows if r['old']['id'].split('-')[0]==str(i)]
        totals[i]={}
        for k in ('old','new'):
            counts=Counter()
            for r in subset:
                counts.update(r[k]['scores'])
            totals[i][k]=dict(counts)
    save(root/'comparison.json',dict(totals=totals,rows=rows))
    print(totals)


if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
