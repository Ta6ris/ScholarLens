from __future__ import annotations

from html import escape
from urllib.parse import urldefrag, urlsplit

from .models import Citation, Evidence, EvidenceType, HighValueEvidence, Kind, Representative


STYLE = """
body{margin:0;background:#f6f8fa;color:#14283a;font:1rem/1.6 system-ui,sans-serif}
main{max-width:62rem;margin:auto;background:#fff;padding:clamp(1.25rem,5vw,3rem)}
h1,h2,h3{text-wrap:balance;line-height:1.24}
h1{font-size:2.5rem;margin:.7rem 0 1rem}
h2{font-size:1.75rem;margin:2.5rem 0 1rem}
h3{font-size:1.25rem;margin:1rem 0 .55rem}
p{max-width:72ch}
a{color:#175374;text-underline-offset:.18em}
:focus-visible{outline:3px solid #17687e;outline-offset:3px}
.filters{display:flex;flex-wrap:wrap;gap:1rem;margin:1.2rem 0 .35rem}
.filters label{display:grid;gap:.25rem;min-width:0;flex:1 1 13rem;font-weight:600}
.filters select,.filters input{font:inherit;min-width:0;padding:.55rem;color:#14283a;background:#fff;border:1px solid #859ca9;border-radius:.25rem}
.network{margin:0;padding:0;list-style:none}
.network>li{margin:0 0 1.2rem}
.network ul{margin:.5rem 0 0 .6rem;padding:0 0 0 1rem;list-style:none;border-left:1px solid #91a8b3}
.network ul li{position:relative;padding:.2rem 0 .2rem .25rem}
.network ul li::before{content:"";position:absolute;top:1rem;left:-1rem;width:.85rem;border-top:1px solid #91a8b3}
.state{display:inline-block;color:#365971;font-size:.875rem;margin-inline-start:.35rem}
details{padding:.65rem .75rem;border:1px solid #cbd7df;margin:.5rem 0;border-radius:.35rem}
details:target{border-color:#17687e;background:#f1f7f8}
summary{cursor:pointer;font-weight:620;overflow-wrap:anywhere}
.excerpt{margin:1rem 0;padding:.75rem 1rem;background:#f1f6f9;overflow-wrap:anywhere}
.excerpt blockquote{max-width:72ch;margin:.6rem 0}
.excerpt p{margin:.35rem 0}
[hidden]{display:none!important}
@media(max-width:36rem){h1{font-size:2.125rem}.state{margin-inline-start:0}}
"""

FILTER = """
const filters = document.querySelector('#filters');
const resultCount = document.querySelector('#result-count');
const cards = [...document.querySelectorAll('.evidence')];
const branches = [...document.querySelectorAll('.branch')];
const edges = [...document.querySelectorAll('.edge')];
filters.hidden = false;
function applyFilters() {
  const selectedWork = filters.elements.work.value;
  const purpose = filters.elements.purpose.value;
  const impact = filters.elements.impact.value;
  const query = filters.elements.search.value.trim().toLowerCase();
  const visible = new Set();
  for (const card of cards) {
    card.hidden = Boolean(
      (selectedWork && card.dataset.work !== selectedWork) ||
      (purpose && !card.dataset.purposes.split(' ').includes(purpose)) ||
      (impact && !card.dataset.impact.split(' ').includes(impact)) ||
      (query && !card.querySelector('summary').textContent.toLowerCase().includes(query))
    );
    if (!card.hidden) visible.add(card.id);
  }
  for (const edge of edges) edge.hidden = !visible.has(edge.dataset.target);
  for (const branch of branches) branch.hidden = !branch.querySelector('.edge:not([hidden])');
  resultCount.textContent = visible.size ? `显示 ${visible.size} 条引用关系` : '没有符合筛选条件的引用关系。';
}
function openEvidence() {
  const match = /^#(E-[a-f0-9]{12})$/.exec(location.hash);
  const card = match && document.getElementById(match[1]);
  if (!card) return;
  if (card.hidden) {
    filters.reset();
    applyFilters();
  }
  card.open = true;
  card.scrollIntoView({block: 'start'});
  card.querySelector('summary').focus({preventScroll: true});
}
filters.addEventListener('submit', event => event.preventDefault());
filters.addEventListener('input', applyFilters);
document.querySelector('.network').addEventListener('click', event => {
  const link = event.target.closest('a');
  if (link && location.hash === link.hash) openEvidence();
});
window.addEventListener('hashchange', openEvidence);
applyFilters();
openEvidence();
"""


def pdf_link(url: str, page: int) -> str:
    base = urldefrag(url).url
    if urlsplit(base).scheme not in {"http", "https"}:
        return ""
    return f'<a href="{escape(base, quote=True)}#page={page}">公开 PDF 第 {page} 页</a>'


def render_explorer(representatives: list[Representative], edges: list[Citation],
                    evidence: dict[str, Evidence], run_id: str, cases: list[HighValueEvidence] | None = None) -> str:
    works, branches, cards = [], [], []
    by_relation = {}
    for case in cases or []:
        by_relation.setdefault(case.evidence_id, {})[case.evidence_type] = case.case_id
    for index, representative in enumerate(representatives):
        title = escape(representative.paper.title)
        works.append(f'<option value="{index}">{title}</option>')
        leaves = []
        for edge in [row for row in edges if row.target.key == representative.paper.key]:
            key = edge.evidence_id
            item = evidence.get(key)
            labels = "、".join(item.labels) if item and item.labels else "用途未定" if item else "未尝试"
            heading = escape(edge.paper.title)
            leaves.append(f'<li class="edge" data-target="{key}"><a href="#{key}">{heading}</a> '
                          f'<span class="state">{escape(labels)}</span></li>')
            purposes = " ".join(label.function for label in item.labels) if item and item.labels else Kind.UNKNOWN.function
            info = []
            impact = by_relation.get(key, {})
            for kind, label in ((EvidenceType.DISTINGUISHED, "A 类身份与原文证据"),
                                (EvidenceType.SUBSTANTIVE, "B 类正向原文证据")):
                if kind in impact:
                    info.append(f'<p><a href="report.html#{impact[kind]}">{label}</a></p>')
            if item:
                info.append(f"<p>{escape(item.status.value)} · {escape(item.reason)}"
                            f" 分类来源 {escape(item.classifier or '尚未分类')}。</p>")
                by_span = {}
                for finding in item.findings:
                    by_span.setdefault(finding.span_id, []).append(finding)
                for span in item.excerpts:
                    findings = "".join(f"<p><strong>{escape(finding.label.value)}</strong> · {escape(finding.reason)}</p>"
                                       f"<blockquote>{escape(finding.quote)}</blockquote>"
                                       for finding in by_span.get(span.span_id, []))
                    section = span.table_caption or span.section
                    kind = "表格" if span.location == "table" or span.table_comparison else "正文"
                    url = pdf_link(item.document.url, span.page) if item.document else ""
                    info.append(f'<div class="excerpt"><p>{kind} · 第 {span.page} 页 · {escape(section)}</p>'
                                f"<p>引用锚点 {escape(span.anchor)} · {url}</p>"
                                + (findings or f"<blockquote>{escape(span.quote)}</blockquote>")
                                + f"<p>上下文</p><p>{escape(span.context)}</p></div>")
                if not item.excerpts and item.reference and item.document:
                    info.append(f"<p>已匹配参考条目。{pdf_link(item.document.url, item.reference.page)}</p>"
                                f"<blockquote>{escape(item.reference.text)}</blockquote>")
                info.append(f'<p><a href="report.html#{key}">查看调研报告中的记录</a></p>')
            else:
                info.append("<p>该关系进入冻结候选，尚未尝试全文核查。</p>")
            cards.append(f'<details class="evidence" id="{key}" data-work="{index}" data-purposes="{purposes}" '
                         f'data-impact="{" ".join(impact)}">'
                         f"<summary>{heading} <span class='state'>{key} · {escape(labels)}</span></summary>"
                         + "".join(info) + "</details>")
        if leaves:
            branches.append(f'<li class="branch"><h3>{title}</h3><ul>' + "".join(leaves) + "</ul></li>")
    kinds = "".join(f'<option value="{kind.function}">{escape(kind.value)}</option>' for kind in Kind)
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>引用关系与证据探索 · CitationScope</title><style>' + STYLE + '</style></head><body><main>'
        '<nav aria-label="调研页面"><a href="report.html">返回完整调研报告</a></nav>'
        '<h1>引用关系与证据探索</h1>'
        f'<p>运行 <strong>{escape(run_id)}</strong> · {len(representatives)} 篇代表作 · {len(edges)} 条后续引用关系</p>'
        '<form class="filters" id="filters" hidden>'
        '<label>代表作<select name="work"><option value="">全部代表作</option>' + "".join(works) + '</select></label>'
        '<label>引用用途<select name="purpose"><option value="">全部用途</option>' + kinds + '</select></label>'
        '<label>高价值证据<select name="impact"><option value="">全部关系</option>'
        '<option value="DISTINGUISHED_CITER_POSITIVE">A 类 · 重要引用者</option>'
        '<option value="SUBSTANTIVE_POSITIVE_IMPACT">B 类 · 实质性正向影响</option></select></label>'
        '<label>搜索论文或证据编号<input name="search" type="search"></label></form>'
        '<p id="result-count" role="status"></p><h2>引用关系网络</h2>'
        '<ul class="network" aria-label="代表作和后续引用关系">' + "".join(branches) + '</ul>'
        + ('' if branches else '<p>当前运行没有后续引用候选。</p>')
        + '<h2>证据明细</h2>' + "".join(cards)
        + '</main><script>' + FILTER + '</script></body></html>\n'
    )
