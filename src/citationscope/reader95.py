"""Single investigator. The harness owns provenance, the model owns intent."""
from .reader94 import leads, withdraw
from .v90 import bind, norm, read_more
from .v91 import duplicate, normalize_search


def bibliography(passage, ref):
    text = norm(ref.get('text', ''))
    return (str(passage['page']) == str(ref.get('page')) and len(text) >= 24
            and text in norm(passage['text']))


def run(info, pages, call, limit=8, *, ablate=None):
    ref = info.get('reference') or {}
    shown = list(info['initial'])
    excerpts = [dict(page=h['page'], text=h['snippet']) for h in leads(info, pages, shown)]
    shown.extend(x for x in excerpts if not bibliography(x, ref))
    packet = dict(info, initial=shown.copy())
    saved, trace, used = {}, [], set()
    identity = ''
    repaired = False
    submitted={}
    for turn in range(limit):
        packet['remaining'] = limit-turn
        reply = call(turn, 'facts_v95', packet)
        identity = reply.get('identity') or identity
        errors, rejected = [], []
        removed = withdraw(reply.get('withdraw'), saved, errors)
        for key in removed:submitted.pop(key,None)
        for i, fact in enumerate(reply.get('facts') or []):
            key = f'{turn+1}.{i}'
            if ablate=='feedback' and isinstance(fact,dict):submitted[key]=fact
            error = bind(fact, pages, shown)
            if error:
                errors.append([key, error])
                if isinstance(fact, dict):
                    rejected.append(fact)
            elif not any(duplicate(fact, old) for old in saved.values()):
                saved[key] = fact
        action = normalize_search(str(reply.get('next') or 'finish').strip())
        if ablate=='planning':action='finish'
        step = dict(action=action, gap=reply.get('gap') or '', coverage=reply.get('coverage') or '',
                    errors=errors, withdrawn=removed, ids=list(saved), new_pages=[])
        trace.append(step)
        if turn+1 == limit:
            step['stop'] = 'budget_exhausted' if action!='finish' or errors else 'complete'
            break
        extra = []
        if action == 'finish':
            if not rejected or repaired or ablate=='feedback':
                step['stop'] = 'exhausted' if errors or step['gap'] else 'complete'
                break
            repaired = True
            step['receipt'] = 'Check the failed evidence only. Omit if unsupported.'
        else:
            if action.casefold() in used:
                step['stop'] = 'exhausted'
                break
            used.add(action.casefold())
            hits = read_more(action, pages)
            for hit in hits:
                if action.startswith('search ') and bibliography(hit, ref):
                    continue
                if not any(str(x['page'])==str(hit['page']) and norm(hit['text']) in norm(x['text']) for x in shown):
                    extra.append(hit)
                    shown.append(hit)
            step['new_pages'] = list(dict.fromkeys(x['page'] for x in extra))
            if not extra:
                step['receipt'] = 'Only seen or bibliographic hits.' if hits else 'No match. Search accepts one literal phrase.'
        failed_pages = {str(e.get('page')) for f in rejected for e in (f.get('evidence') or [])
                        if isinstance(e, dict)}
        context = [x for x in shown if str(x['page']) in failed_pages and x not in extra]
        packet = dict(target=info['target'], citing=info['citing'], reference=ref,
                      initial=extra+context, previous_read=step, rejected=rejected,
                      saved={k:dict(intent=f['intent'], statement=f['statement']) for k,f in saved.items()})
        if ablate=='memory':
            packet.pop('saved')
            packet['previous_read']={k:v for k,v in step.items() if k not in ('ids','withdrawn')}
        if ablate=='feedback':
            packet.pop('rejected')
            packet['initial']=extra
            packet['previous_read']={k:v for k,v in step.items() if k not in ('errors','withdrawn','ids')}
            packet['saved']={k:dict(intent=f.get('intent'),statement=f.get('statement')) for k,f in submitted.items()}
    return dict(facts=list(saved.values()), trace=trace, identity=identity)
