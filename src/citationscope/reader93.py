"""Small, version-specific decisions shared by the single reader and the harness."""
from .v90 import norm

HIGH={'adoption':'method','extension':'modification','praise':'appraisal'}

def attribution(f):
    intent=f['intent']
    if intent not in HIGH:return ''
    if f.get('role')!='citing':
        return 'Only the citing authors can receive this label. Check actor or use background.'
    if f.get('use')!=HIGH[intent]:
        return 'Object mismatch. Separate method, baseline, configuration, fine-tuning and resource.'
    if any(not isinstance(f.get(k),str) or not norm(f[k]) for k in ('object','actor','beneficiary')):
        return 'Specify actor, object and beneficiary or withdraw this attribution.'
    return ''

def same_support(f,g):
    def keys(q):return {(str(e['page']),norm(e['quote'])) for e in q['evidence']}
    return f['intent']==g['intent'] and keys(f)==keys(g) and f.get('role')==g.get('role')

def opportunities(info,pages,visible):
    from .v71 import alias
    from .models import Paper
    key=alias(Paper(title=info['target'],abstract=info.get('contribution','')))
    terms={norm(k) for k in (key,info.get('focus_name','')) if len(norm(k))>=4}
    displayed={str(x['page']) for x in visible if len(x['text'])>=900}
    return [p for p,text in pages.items() if p not in displayed and
            any(t in norm(text) for t in terms)][:12]

def receipt(reply,errors,saved,unread):
    if any(err!='duplicate' for _,err in errors):
        return "Some facts were rejected. Correct the evidence or explicitly leave unsupported claims out."
    if not saved and not reply.get('coverage'):
        return "No accepted fact. Report a supported background mention if present or explain the missing evidence."
    if unread and not str(reply.get('coverage') or '').strip():
        return "Check the unread name hits. Choose a useful read or explain why they cannot affect your conclusion."
    return ''

