"""A single investigator with bounded observations and explicit evidence notes."""
from .reader96 import material,resolve,TASK
from .v90 import norm,bind
from .v91 import duplicate

def run(info,pages,call,arm='full'):
    spans,initial,hints=material(info,pages)
    fixed=arm=='planning'
    plain=arm=='grounding'
    memory=arm!='memory'
    task=TASK.split('Choose ONE')[0]+"""
Return JSON {next:"finish",facts:[{intent,statement,ids:["P2S1"]}],identity,gap} for the complete report. Cite only visible exact IDs. Include enough context for target, actor and action, linking adjacent passages and pages when needed. Check the report against earlier findings. Repair only rejected items when requested.
Alternatively inspect a concrete gap with JSON {next:"page",query:2,gap,notes:[{intent,statement,ids:[]}]} or next="search" with query copied as a real short literal string from the paper. Record supported interim findings in notes. Do not repeat reads. Finish when sufficient, exhausted or last round."""
    if plain:task=task.replace('ids:["P2S1"]','evidence:[{page,quote}]').replace('ids:[]','evidence:[{page,quote}]').replace('Cite only visible exact IDs','Provide exact continuous verbatim quotes and PDF page numbers')
    base={k:v for k,v in info.items() if k not in ('anchors','initial','contribution_types')}
    base.update(anchor_pages=list(dict.fromkeys(str(x['page']) for x in info['anchors'])),other_mentions=hints)
    schedule=list(dict.fromkeys(base['anchor_pages']+[str(h['page']) for h in hints]))
    schedule=[p for p in schedule if any(v['page']==p and k not in initial for k,v in spans.items())][:2]
    seen=set(initial)
    current=seen.copy()
    notes=[]
    past=[]
    trace=[]
    saved=[]
    repair=None
    def fmt(ks):
        return [v for k,v in spans.items() if k in ks] if plain else {k:v for k,v in spans.items() if k in ks}
    for i in range(8):
        data=dict(base,visible=fmt(current),remaining=8-i)
        if past:
            if memory:data.update(notes=notes,reads=[(t['action'],t['query'],t['added']) for t in trace])
            else:data.update(history=past)
        if repair:data['repair']=repair
        prompt=task
        if fixed:prompt+=(' Fixed schedule: record notes only. No action choice.' if i<len(schedule) else ' Fixed schedule: give final report now.')
        q=call(i,prompt,data)
        action=q.get('next','finish')
        term=str(q.get('query','')).strip()
        if fixed:action,term=('page',schedule[i]) if i<len(schedule) else ('finish','')
        if i==7 or repair:action='finish'
        step=dict(action=action,query=term,gap=q.get('gap'),visible=sorted(current),errors=[],added=0,notes=[])
        trace.append(step)
        def decode(f):
            if not plain:return resolve(f,{k:spans[k] for k in seen})
            err=bind(f,pages,[dict(page=spans[k]['page'],text=spans[k]['quote']) for k in seen])
            return (None,err) if err else (f,None)
        if action=='finish':
            raw=q.get('facts')
            if not isinstance(raw,list):
                step['errors'].append('missing facts')
                raw=[]
            for f in raw:
                fact,err=decode(f)
                if err:step['errors'].append([f,err])
                elif not any(duplicate(fact,v) for v in saved):saved.append(fact)
            if step['errors'] and not repair and i<7:
                repair=dict(errors=step['errors'],accepted=[x['statement'] for x in saved])
                continue
            step['stop']='incomplete' if step['errors'] else 'complete'
            break
        for f in q.get('notes') or []:
            fact,err=decode(f)
            if not err:
                step['notes'].append(fact)
                if memory and f not in notes:notes.append(f)
        past.append(dict(observation=fmt(current),reply=q))
        if action=='page':new=[k for k,v in spans.items() if v['page']==term and k not in seen][:45]
        elif action=='search' and len(norm(term))>=3:new=[k for k,v in spans.items() if norm(term) in norm(v['quote']) and k not in seen][:16]
        else:new=[]
        current=set(new)
        step['added']=len(new)
        seen.update(new)
        if memory:
            # Rehydrate retained evidence rather than passing the chain of old responses.
            for f in notes:
                if plain:
                    for e in f['evidence']:
                        current.update(k for k in seen if spans[k]['page']==str(e['page']) and norm(e['quote']) in norm(spans[k]['quote']))
                else:current.update(f['ids'])
            current.update(initial)
    return dict(facts=saved,trace=trace,identity=q.get('identity',''))

