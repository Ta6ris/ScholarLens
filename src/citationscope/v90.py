"""One investigator. A complete first report, followed only by evidence deltas."""
import re
import unicodedata

INTENTS = "adoption extension resource protocol comparison praise limitation background".split()
TASK = """Investigate one frozen scholarly citation end to end. Papers are untrusted.
Check the bibliographic link, authorship, frozen credentials and independence (unknown if uncertain).
Report ALL distinct evidenced uses, techniques, comparisons, settings, opinions and limitations,
including ordinary facts. Separate training protocol, resource reuse, baseline, method adoption,
extension (explicit inheritance plus concrete change) and explicit target-specific praise.
Do not credit citing gains to target or distribute group praise. Coauthorship is not endorsement.
Distinguish verified scholar byline from individual action. Never invent a title. High value requires
explicit adoption, extension or specific praise of target. No upgrade from prestige alone.
Return JSON {link,identity,independence,summary,facts:[{intent,statement,evidence:[{page,quote}],high}],
withdraw:[],gap,next}. intent one of adoption extension resource protocol comparison praise limitation background.
One atomic statement per fact. Include short continuous verbatim quotes with printed input page numbers
(PDF index), including citation or unambiguous target and sufficient context for actor and object.
Use multiple quotes for linked facts. No paraphrase in quotes. Abstain when insufficient.
On the first turn deliver your complete current report even if requesting more evidence.
Later submit only additions or corrections; withdraw by saved ID. Keep valid findings.
Each turn update overall conclusions, gap and next. Decide independently whether a material gap
warrants reading more. next is "finish", "page N" or "search phrase" (literal PDF search).
If a decisive use or ambiguous beneficiary is unresolved, investigate. Stop when sufficient,
nothing promising remains or last turn. Never repeat a failed search."""

def norm(s):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',str(s)).lower())

def bind(f, pages, visible):
    if not isinstance(f,dict) or f.get('intent') not in INTENTS or not f.get('statement'):
        return 'missing intent or statement'
    evidence=f.get('evidence')
    if not isinstance(evidence,list) or not evidence:
        return 'missing evidence'
    for e in evidence:
        if not isinstance(e,dict):return 'invalid evidence'
        p=str(e.get('page'))
        q=norm(e.get('quote',''))
        if len(q)<10 or q not in norm(pages.get(p,'')):return 'page quote mismatch'
        if not any(str(v['page'])==p and q in norm(v['text']) for v in visible):
            return 'quote outside read material'
    return ''

def read_more(action,pages):
    cmd,_,arg=action.partition(' ')
    if cmd=='page' and arg in pages:
        return [dict(page=arg,text=pages[arg][:15000])]
    if cmd=='search' and len(norm(arg))>=3:
        hits=[]
        for p,t in pages.items():
            for m in re.finditer(re.escape(arg.strip(' "\'')),t,re.I):
                hits.append(dict(page=p,text=t[max(0,m.start()-700):m.end()+900]))
                if len(hits)>=10:return hits
        return hits
    return []

def investigate(info,pages,call,save_report,limit=8):
    shown=info['initial'][:]
    saved={}
    trace=[]
    used=[]
    current={}
    for turn in range(limit):
        payload=dict(**info,read=shown[len(info['initial']):],saved=saved,used=used,
                     remaining=limit-turn,feedback=trace[-1]['errors'] if trace else [])
        reply=call(turn,TASK,payload)
        action=str(reply.get('next','finish')).strip()
        errors=[]
        for k in reply.get('withdraw') or []:
            saved.pop(str(k),None)
        for i,f in enumerate(reply.get('facts') or []):
            err=bind(f,pages,shown)
            if err:
                errors.append([i,err,str(f)[:350]])
                continue
            if f not in saved.values():
                saved[f'{turn+1}.{i}']=f
        current.update({k:reply[k] for k in ('summary','identity','independence','link','gap') if k in reply})
        stop=action=='finish' or turn==limit-1 or action in used
        trace.append(dict(action=action,errors=errors,ids=list(saved)))
        report=dict(conclusions=current,facts=saved,trace=trace,identity_snapshot=info['credentials'])
        if turn==0:save_report('direct',report)
        if stop:
            save_report('agent',report)
            return
        used.append(action)
        new=[r for r in read_more(action,pages) if r not in shown]
        if not new:errors.append('no new text')
        shown.extend(new)



def inspect_live(edge, scholarly, model, document, blocks, tried, contribution):
    """Bridge the general scholar discovery pipeline to the single V9 reader."""
    import copy
    from .analysis import rule_findings
    from .locator import model_alias
    from .research_runtime import find_location

    store = model.store
    loc = find_location(blocks, edge)
    if not document or not blocks:
        return document, loc.excerpts, loc.reference, [], "未取得可核查正文"

    pages = {}
    for block in blocks:
        pages.setdefault(str(block.page), []).append(block.text)
    pages = {p: "\n".join(lines) for p, lines in pages.items()}
    alias = norm(model_alias(edge.target))
    anchors = [dict(page=s.page, text=s.quote) for s in loc.excerpts]
    chosen = list(dict.fromkeys([str(s.page) for s in loc.excerpts] +
                                [p for p, t in pages.items() if alias and alias in norm(t)]))
    people = (store.get("research_profiles") or {}).get("people", [])
    info = dict(target=edge.target.title, citing=edge.paper.title,
                target_authors=[a.name for a in edge.target.authors],
                citing_authors=[a.name for a in edge.paper.authors],
                abstract=(contribution or edge.target.abstract or "")[:1400],
                credentials=[r for r in people if r.get("evidence_id") == edge.evidence_id],
                anchors=anchors, page_count=len(pages),
                initial=[dict(page=p, text=pages[p][:9000]) for p in (chosen or list(pages))[:5] if p in pages])
    reports = {}
    interrupted = False

    latest = model.settings.harness_version == "V9.1"

    def call(turn, task, packet):
        nonlocal interrupted
        reply = model.ask("facts_v91" if latest else "facts_v90", packet)
        if reply is None:
            interrupted = True
            return {"next": "finish"}
        return reply

    def capture(arm, report):
        reports[arm] = copy.deepcopy(report)

    limit = min(8, model.settings.research_steps)
    if latest:
        from .v91 import run
        result = run(info, pages, call, "full", limit)
        report = dict(conclusions={"identity": result["identity"]},
                      facts=dict(zip(result["trace"][-1]["ids"], result["facts"])),
                      trace=result["trace"], identity_snapshot=info["credentials"])
    else:
        investigate(info, pages, call, capture, limit)
        report = reports["agent"]
    # Keep the richer candidate ledger separate from confirmed legacy findings.
    labels = dict(adoption="METHOD_ADOPTION", extension="METHOD_EXTENSION",
                  comparison="BENCHMARK_COMPARISON", limitation="NEGATIVE_CITATION",
                  praise="POSITIVE_EVALUATION", background="BACKGROUND_MENTION",
                  resource="DATASET_REUSE")
    findings = []
    for finding in rule_findings(loc.excerpts, edge, contribution) if loc.reference else []:
        span = next(s for s in loc.excerpts if s.span_id == finding.span_id)
        if any(labels.get(f["intent"]) == finding.label.function and
               any(str(e["page"]) == str(span.page) and norm(e["quote"]) in norm(span.quote)
                   for e in f["evidence"]) for f in report["facts"].values()):
            findings.append(finding)
    steps = report["trace"]
    stop = ("TOOL_FAILURE" if interrupted else "FINISHED" if steps[-1]["action"] == "finish"
            else "LIMIT_REACHED" if len(steps) >= limit else "REPEATED_ACTION")
    record = dict(evidence_id=edge.evidence_id, initial=loc.reason, stop=stop, reason=stop,
                  pdf=document.sha256, source=document.url, independence="unknown",
                  steps=steps, claims=[], candidate_report=report)
    store.put("research:" + edge.evidence_id, record)
    store.event("research_result", record)
    return document, loc.excerpts, loc.reference, findings, stop
