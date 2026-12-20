"""Evidence leads and local corrections for the single investigator."""
import re
from .v71 import alias
from .models import Paper
from .v90 import norm


def leads(info, pages, visible):
    target = Paper(title=info['target'], abstract=info.get('contribution', ''))
    ref = info.get('reference') or {}
    terms = {info.get('focus_name', ''), alias(target), target.title.split(':')[0]}
    patterns = [r'[\W_]*'.join(map(re.escape, re.findall(r'\w+', t)))
                for t in sorted(terms) if 3 <= len(norm(t)) <= 100]
    if ref.get('number'):
        patterns.append(re.escape('[' + str(ref['number']) + ']'))
    if not patterns:
        return []
    pattern = re.compile('|'.join(patterns), re.I)
    hits = []
    for page, text in pages.items():
        shown = [norm(x['text']) for x in visible if str(x['page']) == page]
        for match in pattern.finditer(text):
            snippet = text[max(0, match.start()-90):match.end()+150]
            if any(norm(snippet) in s for s in shown):
                continue
            hits.append(dict(page=page, snippet=snippet))
            break
        if len(hits) >= 8:
            break
    return hits


def update_gaps(previous, reply, gap):
    items = reply.get('open_gaps')
    if not isinstance(items, list):
        items = previous
    return list(dict.fromkeys(s.strip() for s in [*items, gap] if isinstance(s, str) and s.strip()))


def withdraw(requests, saved, errors):
    removed = {}
    for req in requests or []:
        key = str(req.get('id')) if isinstance(req, dict) else ''
        reason = req.get('reason') if isinstance(req, dict) else None
        if key not in saved or not isinstance(reason, str) or not reason.strip():
            errors.append(['withdraw', 'Give an existing saved ID and a concrete reason. Fact retained.'])
            continue
        removed[key] = reason
        del saved[key]
    return removed


def receipt(reply, errors, saved, gaps, hits):
    if any(err != 'duplicate' for _, err in errors):
        return 'Fix only rejected items in feedback or omit unsupported claims. Keep saved facts.'
    if not str(reply.get('coverage') or '').strip() and (hits or not saved):
        return 'Explain remaining leads or inspect a promising passage before closing.'
    if gaps and not (reply.get('exhausted') and reply.get('coverage')):
        return 'Resolve material gaps, read a useful passage or explain why evidence is exhausted.'
    return ''
