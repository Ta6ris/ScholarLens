"""Single reader with optional structured memory, feedback and adaptive reads."""
from .v90 import bind,norm,read_more
from difflib import SequenceMatcher

FORMAT="""Return JSON {facts:[{intent,statement,evidence:[{page,quote}],actor,object,beneficiary}],gap,next,identity}.
intent = adoption,extension,resource,protocol,comparison,praise,limitation,background.
Report all distinct target uses. Give the strongest support per purpose. Each fact needs continuous
verbatim PDF quote(s), including a target anchor and enough context to establish attribution.
Do not convert benchmark or configuration use to method adoption. Only assign benefits to the
actual beneficiary. No promotion from shared praise, author name or team prestige.
If only background, say so once. If insufficient abstain. Identify authors from verified records only.
Each turn deliver a usable report. Ask only to resolve one decisive gap via next='search literal phrase'
or 'page N', else 'finish'. Explain the missing fact in gap. Last turn must finish."""
GUIDE=""" Explicitly link actor, action and object to the cited contribution. Ignore unrelated details
of the citing work. Do not extrapolate from lists. An extension requires inherited component AND change.
Do not continue to collect more details of established uses. Stop if the remaining gap is optional."""
def duplicate(q,old):
    if q['intent']!=old['intent']:return False
    def tokens(x):return set(str(x).lower().split())
    a,b=tokens(q['statement']),tokens(old['statement'])
    if len(a&b)/max(1,len(a|b))>=.8:return True
    if norm(q.get('object',''))!=norm(old.get('object','')):return False
    return SequenceMatcher(None,norm(q['statement']),norm(old['statement'])).ratio()>.85

def normalize_search(action):
    import re
    m=re.fullmatch(r"search\s+(?:literal phrase\s*:?\s*)?(.+)",action,re.I)
    return "search "+m[1].strip().strip(chr(34)+chr(39)+"“”‘’") if m else action

def run(info,pages,call,arm,limit=8,*,normalize=True,grounded=False,adaptive94=False):
    if adaptive94:
        from . import reader94
        grounded=True
        gaps=[]
    generic=arm in ('react','planner')
    memory=not generic and arm!='memory'
    feedback=not generic and arm!='feedback'
    adaptive=arm!='fixed'
    prompt=FORMAT+('' if generic else GUIDE)
    prompt+=(' Later send deltas only. Use withdraw:[IDs] to correct prior facts.' if memory
             else ' Output the complete report including earlier findings each turn.')
    if not adaptive:prompt+=' The reading schedule is fixed. No need to plan actions.'
    visible=list(info['initial'])
    saved={}
    history=[]
    trace=[]
    seen=set()
    errors=[]
    if grounded:
        from . import reader93
    repaired=False
    for i in range(limit):
        data=dict(info,initial=visible,remaining=limit-i)
        if grounded:
            if adaptive94:
                data['unread_hits']=reader94.leads(info,pages,visible)
                data['open_gaps']=gaps
            else:data['unread_name_pages']=reader93.opportunities(info,pages,visible)
            if trace:data['previous_read']=dict(action=trace[-1]['action'],gap=trace[-1]['gap'])
            if adaptive94 and trace:
                data['previous_read']['new_pages']=trace[-1].get('new_pages',[])
        if memory:data['saved']=saved.copy()
        else:data['history']=history
        if feedback:data['feedback']=errors
        reply=call(i,prompt,data)
        history.append(reply)
        errors=[]
        if not memory:saved={}
        if adaptive94:
            removed=reader94.withdraw(reply.get('withdraw'),saved,errors)
        else:
            for k in reply.get('withdraw') or []:saved.pop(str(k),None)
        for n,q in enumerate(reply.get('facts') or []):
            err=bind(q,pages,visible)
            if grounded and not err:
                err=reader93.attribution(q)
                if not err and any(reader93.same_support(q,v) for v in saved.values()):err='duplicate'
            if not err and any(duplicate(q,v) for v in saved.values()):err='duplicate'
            if err:
                errors.append([f'{i+1}.{n}' if adaptive94 else n,err])
                if arm!='feedback' or not isinstance(q,dict) or not q.get('intent') or not q.get('statement'):continue
            saved[f'{i+1}.{n}']=q
        act=str(reply.get('next','finish')).strip()
        if normalize:act=normalize_search(act)
        gap=str(reply.get('gap') or '').strip()
        if not adaptive:
            act='page '+str(int(visible[0]['page'])+1) if i==0 else 'finish'
        trace.append(dict(action=act,gap=gap,errors=errors.copy(),ids=list(saved)))
        if grounded:
            trace[-1]['coverage']=reply.get('coverage','')
            if adaptive94:
                gaps=reader94.update_gaps(gaps,reply,gap)
                trace[-1].update(open_gaps=gaps,withdrawn=removed,unread=[h['page'] for h in data['unread_hits']])
            if i+1>=limit:break
            if act=='finish':
                why=(reader94.receipt(reply,errors,saved,gaps,data['unread_hits']) if adaptive94
                     else reader93.receipt(reply,errors,saved,data['unread_name_pages']))
                if why and not repaired:
                    repaired=True
                    trace[-1]['receipt']=why
                    errors.append(['finish',why])
                    continue
                break
            if norm(act) in seen:break
        elif i+1>=limit or act=='finish' or norm(act) in seen or (adaptive and not generic and not gap):break
        seen.add(norm(act))
        extra=[x for x in read_more(act,pages) if not any(str(x['page'])==str(y['page']) and norm(x['text']) in norm(y['text']) for y in visible)]
        if adaptive94:trace[-1]['new_pages']=list(dict.fromkeys(x['page'] for x in extra))
        if not extra:
            if grounded and not repaired:
                repaired=True
                why='No new passage for '+act+'. Use a different literal query, page number or finish.'
                trace[-1]['receipt']=why
                errors.append(['read',why])
                continue
            break
        visible.extend(extra)
    if adaptive94:
        last=trace[-1]
        unresolved=gaps or any(e!='duplicate' for _,e in last['errors'])
        if len(trace)>=limit and (act!='finish' or unresolved):
            last['stop']='budget_exhausted'
        elif act!='finish' or unresolved or reply.get('exhausted') or not reply.get('coverage'):
            last['stop']='exhausted'
        else:last['stop']='complete'
    final=[]
    for q in saved.values():
        if not bind(q,pages,visible) and not any(duplicate(q,v) for v in final):
            final.append(q)
    return dict(facts=final,trace=trace,identity=history[-1].get('identity'))

