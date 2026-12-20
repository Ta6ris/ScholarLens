"""Read-only V9.8 evidence projection. No model, network or database writes."""
import argparse
import hashlib
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from .v7 import read, digest
from .report92 import LABELS, HIGH


def h(value):
    return escape(re.sub(r'[\x00-\x08\x0b-\x1f]', ' ', str(value or '')))


def link(url, label):
    if url and urlsplit(url).scheme in ('https', 'http'):
        return f'<a href="{h(url)}" rel="noreferrer">{h(label)} ↗</a>'
    return h(label)


def collect(root):
    records = []
    summaries = {s['id']: s for s in read(root/'summary.json')}
    seen = set()
    for row in read(root/'evidence.json'):
        code, eid = row['code'], row['evidence_id']
        s = summaries.pop(code)
        result = read(root/'results'/f'{code}.json')
        audit = read(root/'votes'/f'{code}.json')
        doc = row['document']
        preview = read(root/'previews'/f"{code.split('-')[0]}-{result['cid']}.json")
        if (eid in seen or digest(result) != audit['hash'] or digest(preview) != result['preview']
                or doc != preview['doc'] or result['citing'] != s['title']):
            raise ValueError(f'材料不匹配 {code}')
        seen.add(eid)
        facts = []
        bound = bool(doc and row['reference'] and row['excerpts'])
        for fact in result['facts']:
            key = digest(fact)[:12]
            votes = audit['votes'][key]
            ok = bound and all(votes[:3])
            facts.append(dict(id=eid+'-'+key, fact=fact, votes=votes, accepted=ok,
                              high=bool(ok and votes[3] and fact['intent'] in HIGH)))
        if sum(f['accepted'] for f in facts) != s['accepted'] or any(f['high'] for f in facts) != bool(s['grade']):
            raise ValueError(f'复核结论不匹配 {code}')
        records.append(dict(id=eid, locator=next(iter(row["excerpts"]),None), summary=s, paper=row['citing'], target=row['target'], pdf=doc,
                            reference=row['reference'], located=bound, facts=facts, trace=result['trace'],
                            credentials=result['credentials'], independence=result.get('independence')))
    if summaries or not records:
        raise ValueError('调查材料不完整')
    return records


def verify(root, records):
    import pymupdf
    from .v90 import norm
    for r in records:
        doc = r['pdf']
        if not doc:
            continue
        path = root/'cache'/doc['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != doc['sha256']:
            raise ValueError(r['id'])
        with pymupdf.open(path) as pdf:
            if r.get('locator') and not r['summary']['accepted']:
                loc = r['locator']
                if norm(loc['quote']) not in norm(pdf[int(loc['page'])-1].get_text()):
                    raise ValueError(r['id'])
            for f in r['facts']:
                if not f['accepted']:
                    continue
                for e in f['fact']['evidence']:
                    n = int(e['page'])
                    if not 1 <= n <= len(pdf) or not norm(e['quote']) or norm(e['quote']) not in norm(pdf[n-1].get_text()):
                        raise ValueError(f['id'])


def category(r):
    s = r['summary']
    if not r['pdf']:
        return '缺少全文，引用用途未知'
    if not r['located'] or not s['accepted']:
        return '用途待核实'
    if s['grade']:
        return '实质正向引用'
    if '资源复用' in s['intents']:
        return '涉及资源使用，单列'
    if any(k in s['intents'] for k in ('方法采用','方法扩展','明确正面评价')):
        return '未通过高价值核查'
    if '局限性讨论' in s['intents']:
        return '局限性讨论，过滤'
    if '基线比较' in s['intents'] or '配置复用' in s['intents']:
        return '比较或配置沿用，过滤'
    return '背景引用，过滤'


def cite(r):
    return f"""<a href="#{r['number']}">[{r['number']}]</a>"""


def case(r):
    s, doc = r['summary'], r['pdf'] or {}
    url = doc.get('url','').split('#')[0]
    relation = {'UNKNOWN':'独立性未知','INDEPENDENT':'系统判为独立','POSSIBLE_OVERLAP':'作者可能重合',
                'TARGET_SELF_CITATION':'目标作者自引','COAUTHOR':'存在合作关系'}.get(s['independence'],'独立性未知')
    accepted = [f for f in r['facts'] if f['accepted']]
    key = lambda f: (not f['high'], ['extension','praise','adoption','resource','limitation','comparison','protocol','background'].index(f['fact']['intent']))
    accepted.sort(key=key)
    kinds = list(dict.fromkeys(LABELS[f['fact']['intent']] for f in accepted if f['high']))
    label = category(r)
    if kinds:
        label = ' + '.join((['知名学者署名'] if r['credentials'] else [])+kinds)
    short = r.get('comment') or ('通过核查的行为包括'+'、'.join(s['intents'])+'。' if accepted else '未确认实质性正向影响。')
    out = [f"""<div class="record" id="{r['number']}"><b>{r['number']}</b>　{h(short)}<em>（{h(label)}）</em>
    <div class="paper">{link(url,s['title'])}　{h(r['paper'].get('year'))}</div>"""]
    ev = accepted[0]['fact']['evidence'] if accepted else [r['locator']] if r['locator'] else []
    if ev:
        frag = min(ev,key=lambda e:len(e.get('quote','')))
        quote = ' '.join(frag.get('quote','').split())
        page = str(frag['page'])
        prefix = '' if accepted else '仅供定位，未据此判定用途。'
        out.append(f"""<blockquote>{prefix}“{h(quote[:210])}{'…' if len(quote)>210 else ''}”　
        {link(url+'#page='+page,'PDF 第 '+page+' 页')}</blockquote>""")
    people = []
    for person in r['credentials']:
        for d in person['distinctions']:
            people.append(f"""{h(person['name'])}（第 {person['author_position']} 作者，{h('、'.join(person['affiliations']))}） ·
            {link(d.get('source'),d['title'])} {h(d.get('year') or '现行名录，获衔时间未知')}
            {'（获衔晚于发表）' if d.get('after_publication') else ''}""")
    out.append('<small>'+('；'.join(people) or '未核实知名学者头衔')+'　·　'+relation+'</small>')
    if not people:
        first = next(iter(r['paper'].get('authors',[])),{})
        out.append('<small>书目首位作者　'+h(first.get('name','未取得'))+'　'+h('、'.join(first.get('affiliations') or []))+'</small>')
    version = doc.get('source','未获得全文')
    out.append(f"""<small>所读版本　{link(url,version)}　{h(doc.get('sha256','')[:12])}　·　{h(r['id'])}</small>
    <details id="{h(r['id'])}"><summary>完整引文、作者与调查过程</summary>
    <p>{h(', '.join(a['name'] for a in r['paper'].get('authors',[])))}</p>""")
    out.append('<p>书目对应项　'+h((r['reference'] or {}).get('text','未取得'))+'</p>')
    for f in sorted(r['facts'], key=lambda x:not x['high']):
        if not f['accepted']:
            continue
        q = f['fact']
        out.append(f"""<section id="{h(f['id'])}"><b>{'高价值 · ' if f['high'] else ''}{h(LABELS[q['intent']])}</b>
        <small>{h(f['id'])}</small>{h(q['statement'])}""")
        for e in q['evidence']:
            page = str(e['page'])
            out.append('<blockquote>'+link(url+'#page='+page,'PDF 第 '+page+' 页')+'　'+h(e['quote'])+'</blockquote>')
        out.append('</section>')
    out.append('<details><summary>调查过程与核查状态</summary>')
    for i,t in enumerate(r['trace'],1):
        out.append(f"""<p>{i} · {h(t['action'])} {h(t.get('query'))}　{h(t.get('gap') or t.get('coverage'))}
        · 新增片段 {int(t.get('added',0))}　{h(t.get('errors') or '')}</p>""")
    out.append(f"""<small>提交 {s['submitted']} 条 · 通过 {s['accepted']} 条 · PDF SHA-256 {h(doc.get('sha256'))}</small>
    </details></details></div>""")
    return ''.join(out)


def generate(root, output=None, focus='', notes=None, check=False):
    root = Path(root)
    dest = Path(output or root/'scholar-report')
    spec = read(root/'scope.json')
    cfg = spec['scope']
    cov = read(root/'coverage.json')
    reps = read(root/'representatives.json')
    scholar = read(root/'scholar.json')
    records = collect(root)
    if check:
        verify(root,records)
    notes = read(Path(notes)) if notes else {}
    # Optional editorial notes must cite a verified fact. They never enter investigation.
    index = {f['id']:f for r in records for f in r['facts'] if f['accepted']}
    if set(notes.get('entries',{})) - {r['id'] for r in records}:
        raise ValueError('逐条解读与本次调查不匹配')
    for item in notes.get('sections',[]):
        if not item['refs'] or any(key not in index for key in item['refs']):
            raise ValueError('解读缺少匹配的已复核证据')
    name = cfg.get('scholar_zh') or cfg['scholar']
    groups = []
    for i,rep in enumerate(reps,1):
        rows = [r for r in records if r['summary']['id'].startswith(f'{i}-')]
        work = cov['per_work'][i-1]
        if len(rows)!=work['attempted'] or work['title']!=rep['paper']['title']:
            raise ValueError('代表作与覆盖统计不匹配')
        groups.append((i,rep,rows,work))
    groups.sort(key=lambda g:-sum(bool(r['summary']['grade']) for r in g[2]))
    if focus:
        groups.sort(key=lambda g:focus.casefold() not in g[1]['paper']['title'].casefold())
        if focus.casefold() not in groups[0][1]['paper']['title'].casefold():
            raise ValueError('找不到重点代表作')
    ordered = [r for _,_,rows,_ in groups for r in sorted(rows,key=lambda x:x['summary']['grade'] or 'Z')]
    for n,r in enumerate(ordered,1):
        r['number'] = f'E{n:02d}'
        r['comment'] = notes.get('entries',{}).get(r['id'],'')
    top = [r for r in records if r['summary']['grade']]
    title = h(name)+'学术影响力调研报告'
    out = [f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title}</title><style>{STYLE}</style><body><main id="top">
    <header>ScholarLens　 /　 V{h(spec['version'])}　 /　 {cfg['from_year']} — {cfg['to_year']}</header>
    <h1>{title}</h1><p>{h(cfg.get('institution_zh') or cfg.get('institution'))}　{link(cfg.get('homepage'),'学者主页')}　
    {link(scholar.get('author'),'作者档案')}</p>
    <div class="lead">从 {len(read(root/'publications.json')) if (root/'publications.json').exists() else '已获取的'} 条发表记录中选取 {len(reps)} 篇代表作。
    正式调查 {len(records)} 条后续引用关系，取得 {cov['distinct_pdf_hashes']} 份不同全文，定位 {cov['body_located']} 条正文引用。
    {len(top)} 条关系达到高价值标准，涉及 {cov['high_value']['distinct_papers']} 篇不同论文，
    其中 {sum(r['summary']['grade']=='A' for r in top)} 条关系另有知名学者署名核验。</div>
    <p>本文只讨论后续研究如何使用或评价目标工作。入选样本优先覆盖具体使用和评价，不能用样本比例推算全部引用的质量。</p>
    <h2>调查范围与筛选</h2><p>以机构、主页和发表记录消歧。{('按研究方向分别筛选，结合主题匹配、摘要贡献、引用信号与公开材料。' if cfg.get('directions') else '根据调查范围和选文记录确定代表作。')}
    合并同一工作的版本后，按技术使用、明确评价、证据质量与学者线索排序。表中依次为去重线索、进入排序的候选、正式调查关系和高价值关系。</p>
    <table><tr><th>代表作</th><th>线索</th><th>排序</th><th>调查</th><th>高价值</th></tr>"""]
    for i,rep,rows,w in groups:
        out.append(f"""<tr><td><a href="#w{i}">{h(w['title'])}</a></td><td>{w['pool']}</td><td>{w['ranked']}</td>
        <td>{len(rows)}</td><td>{sum(bool(r['summary']['grade']) for r in rows)}</td></tr>""")
    out.append("""</table><p>每个代表作与引用工作组合只计一次。高价值要求原文、意图、归属均通过核查，且具有方法采用、实质扩展或具体正评。
    A 类另有身份核验，B 类缺少该项确认。署名只能支持团队参与，不能视作个人背书。独立性另列。</p>""")
    for pos,(i,rep,rows,w) in enumerate(groups,1):
        paper = rep['paper']
        src = root/f'focus-{i}.json'
        choice = read(src)['rows'][0] if src.exists() else {}
        reason = choice.get('model_reason') or rep.get('reason')
        out.append(f"""<h2 id="w{i}">{'重点案例' if pos==1 else '代表作 '+str(pos)}　{h(rep.get('reason') if cfg.get('directions') else paper.get('year'))}</h2>
        <h3>{link('https://doi.org/'+paper['doi'] if paper.get('doi') else paper.get('openalex_id'),paper['title'])}</h3>
        <p>选文依据　{h(reason)}</p>""")
        counts = Counter()
        for r in rows:
            counts.update({LABELS[f['fact']['intent']] for f in r['facts'] if f['high']})
        out.append('<p>'+('高价值关系按行为分组，同一论文可跨组。'+'，'.join(f'{k} {v} 篇' for k,v in sorted(counts.items()))
                          if counts else '本次材料中未确认达到高价值标准的关系，仍可核查资源使用、比较和局限性。')+'</p>')
        high_rows = [r for r in rows if r['summary']['grade']]
        if high_rows:
            independence = Counter(r['summary']['independence'] for r in high_rows)
            labels = {'UNKNOWN':'未知','INDEPENDENT':'独立','POSSIBLE_OVERLAP':'可能重合',
                      'TARGET_SELF_CITATION':'自引','COAUTHOR':'有合作关系'}
            out.append('<p>高价值关系的独立性　'+'，'.join(f'{h(labels.get(k,k))} {n} 篇'
                       for k,n in independence.items())+'。其中 '+str(sum(bool(r['credentials']) for r in high_rows))+
                       ' 篇有核验署名。身份未知不能推定为独立引用。</p>')
        out.append(f"<p>全文定位 {w['body_located']} 条，至少有一项事实通过复核 {sum(bool(r['summary']['accepted']) for r in rows)} 条。</p>")
        out.append('<h3>引用影响摘要</h3>')
        by_id = {r['id']:r for r in rows}
        for paragraph in notes.get('abstracts',[]):
            if paragraph[0]['id'] in by_id:
                out.append('<p>'+''.join(h(x['text'])+cite(by_id[x['id']])+'。' for x in paragraph)+'</p>')
        if not any(row.get('comment') for row in rows):
            for kind in ('方法采用','方法扩展','明确正面评价','资源复用'):
                sample = next(((r,f) for r in rows for f in r['facts'] if f['accepted']
                               and (f['high'] or kind=='资源复用') and LABELS[f['fact']['intent']]==kind),None)
                if sample:
                    r,f=sample
                    out.append('<p>'+kind+'　'+h(f['fact']['statement'])+' '+cite(r)+'</p>')
        filtered = [r for r in rows if not r['summary']['grade']]
        if filtered:
            breakdown=[]
            for label in dict.fromkeys(map(category,filtered)):
                subset=[r for r in filtered if category(r)==label]
                breakdown.append(f'{label} {len(subset)} 篇'+cite(subset[0]))
            out.append('<p>另有 '+str(len(filtered))+' 篇未计入实质正向证据。按主要原因归类，'+'；'.join(breakdown)+'。各类取一条记录示例，结论限于已核查材料。</p>')
        out.append('<details><summary>逐类证据索引</summary>')
        for label in dict.fromkeys(map(category,rows)):
            out.append('<p>'+label+'　'+' '.join(cite(r) for r in rows if category(r)==label)+'</p>')
        out.append('</details>')
        for person_row in rows:
            s = person_row['summary']
            if s['credentials']:
                out.append(f"""<p>核验署名　{h('、'.join(s['credentials']))} ·
                <a href="#{h(person_row['id'])}">{h(person_row['id'])}</a>　
                {h('、'.join(s['intents']) or '引用用途待核实')}</p>""")
        for item in notes.get('sections',[]):
            if item['refs'][0].rsplit('-',1)[0] not in {r['id'] for r in rows}:
                continue
            links = []
            for key in item['refs']:
                fact = index[key]['fact']
                number=next(r['number'] for r in rows if r['id']==key.rsplit('-',1)[0])
                links.append(f"""<a href="#{h(key)}">[{number}] · {h(LABELS[fact['intent']])} · 第 {h(fact['evidence'][0]['page'])} 页</a>""")
            out.append(f"""<article><h3>{h(item['heading'])}</h3><p>{h(item['text'])}</p>{'　'.join(links)}</article>""")
        out.append('<h3>逐篇核查记录</h3><p>短引仅供定位，展开可查完整证据与逐轮记录。英文主张沿用调查记录，页码为 PDF 文件页序。版本以来源和文件哈希标识，未标注修订号时不推断版本号。</p>')
        for r in sorted(rows,key=lambda x:x['summary']['grade'] or 'Z'):
            out.append(case(r))
        out.append('<p><a href="#top">返回概览 ↑</a></p>')
    sources = sorted({r['pdf']['source'] for r in records if r['pdf']})
    out.append(f"""<h2>材料边界与复查</h2><p>全文来源包括 {h('、'.join(sources))}。配置预算为 {cfg.get('http_budget')} 次 HTTP 请求、
    {cfg.get('llm_budget')} 次模型请求。模型为 {h(spec['model'])}。下载受阻、版本差异、抽取错误和名录缺失均可能造成遗漏。
    结论来自自动复核，未进行人工金标验证或实验复现。用途待核实或身份未知均不等于没有影响。</p>
    <p><a href="records.json">下载证据表与过程记录</a>　按证据编号定位原句、PDF 哈希、署名来源、调查动作与未通过的事实。
    复核票依次对应主张支持、意图、归属与高价值判断。</p></main>
    <script>function reveal(){{let n=document.getElementById(location.hash.slice(1));if(!n)return;
    for(let x=n;x;x=x.parentElement)if(x.tagName==='DETAILS')x.open=true;n.scrollIntoView()}}
    onhashchange=reveal;reveal();</script></body></html>""")
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'records.json').write_text(json.dumps(dict(scope=spec,representatives=reps,records=records),ensure_ascii=False,indent=2),encoding='utf8')
    path=dest/'report.html'
    path.write_text(''.join(out),encoding='utf8')
    return path


STYLE = """
body{margin:0;background:white;color:#222831;font:16px/1.85 'Microsoft YaHei',sans-serif}
main{max-width:820px;margin:auto;padding:5vw;overflow-wrap:anywhere}
header,small,a,b{color:#25496b}header{letter-spacing:2px;border-bottom:2px solid;padding-bottom:16px}
h1,h2{font-family:Georgia,'SimSun',serif;line-height:1.4}h1{font-size:clamp(28px,5vw,44px)}
h2{margin-top:48px;border-top:1px solid #acbdb8;padding-top:22px}
a{text-underline-offset:4px}table{width:100%;border-collapse:collapse;background:white}
th,td{text-align:left;padding:10px;border-bottom:1px solid #d8e3df}th{white-space:nowrap}
.lead,article{margin:18px 0;text-align:justify}
article h3{margin:0}details{margin:8px 0;padding:0;color:#394857}
summary{cursor:pointer;font-size:14px;color:#365675}
.record{border-top:1px solid #d4d9de;padding:20px 0;break-inside:auto}
.record:target{border-top:2px solid #243f56}
.paper{font:italic 16px/1.5 Georgia,serif;margin:6px 0}
em{font-style:normal;font-size:14px;color:#4b5963}
p{margin:12px 0}article a{font-size:14px}a{text-decoration:none}a:hover{text-decoration:underline}
small{color:#566370}h3{margin-top:26px}small{display:block;font-size:13px;font-weight:normal}
blockquote{margin:12px 0;padding:12px 18px;border-left:2px solid #bbc6cf;font:16px/1.6 Georgia,serif}
section{border-top:1px solid #ddd;padding:15px 0}section:target{background:#fff3cc}
@media(max-width:600px){table{font-size:12px}td,th{padding:4px}details{padding:10px}}
@media print{body{background:white;font-size:11pt}main{padding:0}summary,h2,h3{break-after:avoid}article{break-inside:avoid}}
"""

if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--focus',default='')
    cli.add_argument('--notes',type=Path)
    cli.add_argument('--check',action='store_true')
    print(generate(**vars(cli.parse_args())))
