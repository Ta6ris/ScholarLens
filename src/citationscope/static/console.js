const $ = id => document.getElementById(id)
const pages = {home:['◫','调研总览'], rank:['≡','代表作筛选'], graph:['◎','影响力图谱'], evidence:['▤','证据浏览'], eco:['◇','开源与产业'], eval:['▥','实验评测'], new:['＋','发起调研']}
let baseline, liveRun, meta, data, run, page='home', currentId='', graphObserver
const esc = value => String(value ?? '—').replace(/[&<>"']/g, c => '&#'+c.charCodeAt(0)+';')
const tag = (s,dim=false) => `<span class="tag ${dim?'dim':''}">${esc(s)}</span>`
const link = (url,title) => /^https?:\/\//i.test(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(title)} ↗</a>` : ''
const opt = (value,title) => `<option value="${esc(value)}">${esc(title)}</option>`
const count = n => n == null ? '—' : n.toLocaleString()
const button = (id,title) => `<button class="link" data-id="${esc(id)}">${esc(title)}</button>`
const goto = (tab,title) => `<button class="link" data-tab="${tab}">${title} →</button>`
const entry = html => `<div class="entry">${html}</div>`
const card = html => `<section class="card">${html}</section>`
const table = (heads,rows) => `<div class="scroller"><table><thead><tr>${heads.map(h=>'<th>'+h+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
const metrics = pairs => `<div class="metrics">${pairs.map(([title,value])=>`<div class="card metric"><small>${title}</small><strong>${count(value)}</strong></div>`).join('')}</div>`
const bar = (label,n,total) => `<div class="row">${esc(label)}<b>${n} / ${total}</b></div><div class="track"><i style="width:${100*n/Math.max(1,total)}%"></i></div>`
const title = (name,sub) => `<h1>${esc(name)}</h1><p class="sub">${esc(sub)}</p>`
const workName = s => s.split(':')[0].slice(0,38)
const high = id => (data.high_value_evidence||[]).filter(x=>x.evidence_id===id)
const impact = id => high(id).length ? tag('高价值') : ''
const works = () => data.coverage.per_work
const selected = () => data.representative_ranking.filter(x=>x.selected)
const ecosystemRun = 'kaiyu-v5-top5-all-20261217'

async function api(path, body){
  const options = body ? {method:'POST',headers:{'Content-Type':'application/json','X-Scholar-Console':'local'},body:JSON.stringify(body)} : {}
  const r=await fetch('/api/'+path,{cache:'no-store',...options})
  if(!r.ok) throw new Error('请求失败 '+r.status+' '+JSON.stringify((await r.json()).detail))
  return r.json()
}
async function load(name){
  const requestedView=new URLSearchParams(location.search).get('view')
  if(page==='eco'||requestedView==='eco')$('view').innerHTML='<p role="status">正在读取生态影响结果…</p>'
  let result
  try {
    result=await api('result/'+name)
  } catch(error) {
    if(name!==$('runs').value)return
    $('view').innerHTML='<p role="alert">'+esc(error.message)+'</p><button type="button" id="retry-run">重新加载</button>'
    $('retry-run').onclick=()=>load(name)
    return
  }
  if(name!==$('runs').value)return
  baseline=null
  if(!result.frozen && name!=='kaiyu-deep-1215' && result.manifest.scope.scholar==='Kai Yu' && meta.runs.includes('kaiyu-deep-1215')){
    const previous=await api('result/kaiyu-deep-1215').catch(()=>null)
    if(name!==$('runs').value)return
    baseline=previous
  }
  data=result
  run=name
  currentId=''
  show(Object.hasOwn(pages,requestedView)?requestedView:page)
}
async function init(){
  meta=await api('runs')
  $('runs').innerHTML=meta.runs.map(name=>opt(name,name)).join('')
  $('runs').onchange=()=>{
    const url=new URL(location.href)
    url.searchParams.set('run',$('runs').value)
    url.searchParams.set('view',page)
    history.replaceState(null,'',url)
    load($('runs').value)
  }
  const requested=new URLSearchParams(location.search).get('run')
  if(meta.runs.includes(requested))$('runs').value=requested
  if(meta.runs.length) await load($('runs').value)
  else show('new')
  await live()
  setInterval(live,5000)
}
async function live(){
  const tasks=await api('live')
  if(liveRun && liveRun===run && !tasks.some(t=>t.run===run) && !document.querySelector('dialog').open){
    liveRun=null
    setTimeout(()=>{if(page==='home')load($('runs').value)},5000)
  }
  if(tasks.some(t=>t.run===run&&t.status==='外部任务'))liveRun=run
  $('live').innerHTML=tasks.map(t=>`<div class="live"><span><b>${esc(t.run)}</b> · 已核查 ${t.count} 条关系 · 全文预算 ${t.limit} 篇 · ${esc(t.stage)} · ${esc(t.status)}<br>${esc(t.task?.title||t.at)}</span>
  ${t.status==='外部任务'?'':t.status==='已结束'?'<button data-open="'+t.run+'">查看结果</button>':`<button data-control="${t.status==='运行中'?'pause':'resume'}" data-run="${t.run}">${t.status==='运行中'?'暂停':'继续'}</button>`}</div>`).join('')
}
function show(tab){
  graphObserver?.disconnect()
  page=tab
  if(run){
    const url=new URL(location.href)
    url.searchParams.set('view',page)
    url.searchParams.set('run',run)
    history.replaceState(null,'',url)
  }
  $('live').hidden=tab!=='new'
  $('section').textContent=pages[page][1]
  document.querySelector('nav').innerHTML=Object.entries(pages).filter(([k])=>k!=='new').map(([k,[icon,label]])=>`<button data-tab="${k}" class="${page===k?'active':''}"><span>${icon}</span>${label}</button>`).join('')
  if(!data&&tab!=='new')return
  ;({home,rank,graph,evidence,eco,eval:evaluation,new:launch})[page]()
  window.scrollTo(0,0)
}
function comparison(){
  if(!baseline || !data.coverage.attempted)return ''
  const old=baseline.coverage,c=data.coverage
  const diff=(x,y)=> (x>y?'+':'')+(x-y)
  const ratio=(n,d)=>d?(100*n/d).toFixed(1)+'%':'—'
  const pair=(label,k,den)=>[label,old[k],c[k],diff(c[k],old[k]),ratio(old[k],old[den]),ratio(c[k],c[den])]
  const rows=[pair('匹配全文 / 已查','pdf_obtained','attempted'),pair('定位正文 / 全文','body_located','pdf_obtained')]
  rows.push(['核实用途 / 定位',old.status.VERIFIED,c.status.VERIFIED,diff(c.status.VERIFIED,old.status.VERIFIED),ratio(old.status.VERIFIED,old.body_located),ratio(c.status.VERIFIED,c.body_located)])
  const a=old.high_value.distinct_papers,b=c.high_value.distinct_papers
  rows.push(['正向论文 / 不同 PDF',a,b,diff(b,a),ratio(a,old.distinct_pdf_hashes),ratio(b,c.distinct_pdf_hashes)])
  return card('<div class="row"><h2>与首轮调查对比</h2>'+goto('eval','查看配对实验')+'</div><p>核查关系 '+old.attempted+' → '+c.attempted+'　不同 PDF '+old.distinct_pdf_hashes+' → '+c.distinct_pdf_hashes+'</p>'+table(['指标','首轮','本轮','增减','首轮占比','本轮占比'],rows)+'<small>首轮为 kaiyu-deep-1215。样本、模型和流程同时变化，差异不能单独归因于智能体。</small>')
}
function home(){
  const c=data.coverage,s=data.manifest.scope
  const ids=[...new Set(data.high_value_evidence.map(x=>x.evidence_id))]
  $('view').innerHTML=`<div class="row"><div>${title(s.scholar_zh+'  '+s.scholar,s.institution_zh+'  ·  '+s.from_year+'–'+s.to_year+'  ·  '+data.manifest.started_at.slice(0,10))}</div>
  ${!c.attempted?tag('待核查正文',true):data.validation?.valid?tag('✓ 自动回查通过'):data.frozen?tag('V'+data.version+' · 冻结调查'):tag('尚未通过回查',true)}</div>`+
  metrics([['代表作',works().length],[data.frozen?'冻结引用关系':'候选引用关系',c.candidates],['取得全文的关系',c.pdf_obtained],['高价值引用论文',c.high_value.distinct_papers]])+
  (data.frozen?card('<div class="row"><b>固定代表作 · 各调查 20 篇</b>'+goto('rank','查看检索过程')+'</div><p>沿用 V8.6 的候选顺序与身份核验。高价值数量为自动判定。'+(data.version==='8.7'?'含 1 篇争议案例。':'StateNet 补跑，另两篇复用原调查。')+'作者独立性请逐篇查看。</p>'+table(['代表作','B 类（含 A）','A 类','非背景事实篇数','正常收尾'],works().map(w=>{const m=data.summary[w.key].current;return [esc(w.key),m.B,m.A,m.substantive,m.stops.FINISHED||0]}))+goto('graph','查看影响力图谱')+'　'+goto('eval','查看实验评测')):comparison())+
  `<div class="grid">${card('<div class="row"><h2>代表作与核查进度</h2>'+goto('rank','选文依据')+'</div>'+
  works().map(w=>entry(`<b>${esc(w.title)}</b><div class="sub">定位 ${w.body_located} 条 · 核实 ${w.status.VERIFIED||0} 条</div>`+bar('已尝试',w.attempted,w.candidates))).join(''))}
  <div>${card('<h2>从全文到结论</h2>'+bar('匹配全文',c.pdf_obtained,c.attempted)+bar('定位引用',c.body_located,c.pdf_obtained)+bar('核实用途',c.status.VERIFIED||0,c.body_located)+'<small>每项以其上一阶段为分母，按引用关系计。</small>')}
  <br>${card('<h2>引用用途</h2>'+Object.entries(c.verified_labels).map(([k,v])=>bar(k,v,c.status.VERIFIED)).join('')+'<small>同一关系可包含多个用途。</small>')}</div></div>`+
  card('<div class="row"><h2>高价值证据</h2>'+goto('evidence','全部证据')+'</div>'+ '<p class="sub">有正向证据的论文 '+c.high_value.b_papers+' 篇，其中含已核实重要引用者的论文 '+c.high_value.a_papers+' 篇。署名仅说明参与，评价归于论文作者集体。</p>'+ (ids.map(id=>{
    const e=data.evidence.find(x=>x.evidence_id===id)
    return entry(tag(workName(e.target.title))+(e.code?tag(e.code+' · '+(high(id).some(h=>h.evidence_type.startsWith('DISTINGUISHED'))?'A':'B')):'')+button(id,e.citing.title)+(e.note?tag('复核有争议',true):'')+'<p>'+esc(high(id)[0].attribution_reason)+'</p>')
  }).join('')||'本轮尚无已核实的高价值证据。'))
}
function rank(){
  if(data.frozen){
    $('view').innerHTML=title('代表作与引用检索','代表作由实验指定。下列检索与排序来自历史快照，V'+data.version+' 复用 V8.6 冻结顺序，仅重新调查正文。')+
    works().map(w=>card('<div class="row"><h2>'+esc(w.key)+'</h2>'+tag(w.start+' 至 '+w.until)+'</div>'+
      metrics([['来源记录',w.raw],['候选池',w.pool],['排序列表',w.ranked],['正文调查',w.picks.length]])+
      '<details><summary>检索来源与返回状态 · '+esc(w.query)+'</summary>'+table(['来源','状态','返回量'],w.sources.map(s=>[esc(s.source),esc(s.status),esc(s.count)]))+'</details>'+
      '<h3>冻结候选与筛选依据</h3>'+w.picks.map((p,i)=>entry(tag('#'+(i+1)+' · '+p.cid,true)+button(p.id,p.title)+(p.grade?tag(p.grade):'')+
      '<p>'+esc(p.why)+'</p><small>'+esc(p.sources.join(' · '))+'</small>')).join(''))).join('<br>')
    return
  }
  const rows=data.representative_ranking
  $('view').innerHTML=title('代表作筛选','按学术排序展示候选。试查中的技术词与作者姓名只用于排序，生态缺失项不记零分。')+
  card(`<div class="tools"><label>生态权重模拟 <input type="range" min="0" max="60" value="20" id="weight"></label><b id="percent"></b><label><input type="checkbox" id="only"> 只看入选</label></div><div id="ranking"></div>`)
  function draw(){
    $('percent').textContent=$('weight').value+' / 100 基准权重'
    const list=rows.map((r,i)=>{
      if(!r.signals)return {r,i,score:null}
      let sum=0,total=0
      for(const [k,w] of Object.entries({academic:25,ecosystem:+$('weight').value,use_signal:20,author_lead:15,contribution:10,access:10})){
        if(r.signals[k]!=null){sum+=r.signals[k]*w;total+=w}
      }
      if(r.axes){
        const basic=(sum-20*r.signals.use_signal-10*r.signals.access)/(total-30)
        return {r,i,score:.45*basic+.55*r.axes.evidence}
      }
      return {r,i,score:sum/total}
    }).filter(x=>!$('only').checked||x.r.selected)
    list.sort((a,b)=>(b.score??-1)-(a.score??-1))
    $('ranking').innerHTML='<p class="sub">模拟分仅供比较，实际入选还考虑研究方向和成熟作品。展开论文查看试调查。</p>'+table(['论文 / 取舍','学术排名','被引','试查定位','学术','证据潜力','生态','模拟分'],list.map(({r,i,score})=>[
      `<details><summary>${r.selected?tag('入选'):''}${esc(r.paper.title)}</summary><p>${esc(r.selection_reason)}</p>
      ${r.portfolio_status?'<p>'+tag(r.portfolio_status,true)+' '+esc((Array.isArray(r.evidence_gap)?r.evidence_gap:[r.evidence_gap]).join(' · '))+'</p>':''}
      ${r.probes?'<p>实际调查分 '+r.investigation+' · 生态记录 '+r.resources.length+' · 身份线索 '+r.author_leads+' · 评测隔离 '+r.held_out+' 条</p>':''}
      ${(r.probes||[]).map(p=>entry(esc(p.paper)+tag(p.located?'已定位':'未定位',!p.located)+(p.positive?tag('正向候选'):'')+(p.overlap?tag(p.overlap,true):'')+link(p.pdf?.url,'原文')+'<p>'+esc(p.quote||'')+'</p>')).join('')}</details>`,
      i+1,count(r.paper.cited_by_count),r.probes?r.probes.filter(x=>x.located).length+' / '+r.probes.length:'—',...['academic','evidence','ecosystem'].map(k=>r.axes?.[k]?.toFixed(3)??'—'),score?.toFixed(3)||'—']))
  }
  $('weight').oninput=$('only').onchange=draw
  draw()
}
function evidence(){
  $('view').innerHTML=title('证据浏览','打开关系可检查引用位置、原文、语义判定与身份依据。')+
    `<div class="tools"><input id="query" placeholder="检索论文、原文或编号"><select id="work"><option value="">全部代表作</option>${works().map(w=>opt(w.title,workName(w.title))).join('')}</select>
    <select id="type"><option value="">全部用途</option>${['高价值','待复核','未取得全文',...Object.keys(data.coverage.verified_labels)].map(t=>opt(t,t)).join('')}</select></div>`+card('<div id="list"></div>')
  function draw(){
    const t=$('type').value,w=$('work').value,q=$('query').value.toLowerCase()
    const rows=data.evidence.filter(e=>(!w||e.target.title===w)&&(!q||JSON.stringify([e.code,e.candidate,e.evidence_id,e.citing.title,e.excerpts,e.reason]).toLowerCase().includes(q))&&
      (!t||e.labels.includes(t)||(t==='高价值'&&high(e.evidence_id).length)||(t==='待复核'&&e.status==='NEEDS_REVIEW')||(t==='未取得全文'&&!e.document)))
    $('list').innerHTML='<h2>'+rows.length+' 条核查记录</h2>'+rows.map(e=>entry((e.code?tag(e.code,true)+tag(e.stop,true):'')+impact(e.evidence_id)+(e.note?tag('复核有争议',true):'')+button(e.evidence_id,e.citing.title)+'<br>'+tag(workName(e.target.title),true)+(e.labels.length?e.labels.map(l=>tag(l)).join(''):tag(e.document?'待复核':'未取得全文',true))+'<small>'+esc(e.evidence_id)+'</small>')).join('')
  }
  $('work').onchange=$('type').onchange=$('query').oninput=draw
  draw()
}
async function detail(id){
  currentId=id
  const e=data.evidence.find(x=>x.evidence_id===id)
  if(!e)return
  const people=[...(data.important_people||[]),...(data.important_teams||[])].filter(p=>p.evidence_id===id)
  const url=e.document?.url
  const pageNo=e.excerpts[0]?.page||e.reference?.page||1
  const research=data.research_traces?.findLast(r=>r.evidence_id===id)
  const claims=(data.impact_claims||[]).filter(c=>c.evidence_id===id)
  const independence=data.research_evaluation?.independence?.[id]
  $('detail').innerHTML=`<h2>${esc(e.citing.title)}</h2>${tag(e.target.title,true)}
  ${page==='graph'?'<div>'+citationLabels(e).map(label=>tag(label,true)).join('')+'</div>':''}
  <div class="dual"><div id="pdf">${link(url,'打开公开全文')}</div><div><h3>核查结果 · ${esc(id)}</h3><p>${esc(e.reason)}</p>${e.note?entry(tag('复核有争议')+esc(e.note)):''}${data.frozen?tag(e.code?e.code+' · '+e.candidate:e.candidate)+' '+tag(e.independence,true)+(e.assessment?.state==='documented_use'?tag('已有使用事实，分类器未映射'):''):''}
  <p>${tag(e.author_overlap||'作者重合情况未知',true)}</p>
  ${independence?entry(tag(independence.status,true)+' '+esc(independence.basis||independence.limitation||'')):''}
  ${research?entry('<b>调查停止</b> '+tag(research.stop,true)+'<p>'+esc(research.reason)+'</p>'+
      Object.entries(research.questions||{}).map(([q,status])=>'<p>'+esc(q)+' '+tag(status,true)+'</p>').join('')+
      '<details><summary>工具观察与复审</summary>'+research.steps.map(s=>entry(
        '<b>'+esc(s.action)+'</b> '+esc(s.arg||'')+'<p>'+esc(s.question||'')+'</p>'+
        '<pre>'+esc(JSON.stringify(s.completion_review||s.review||s.hits||s.error||s.result||s.progress||{},null,2))+'</pre>')).join('')+'</details>'):''}
  ${claims.map(c=>entry(tag(c.kind)+' '+tag(c.role,true)+' '+tag(c.attribution_scope||'原文绑定',true)+
      '<p>'+esc(c.action)+'</p><blockquote>'+esc(c.proof)+'</blockquote>'+
      (c.evidence_fragments||[]).map(f=>'<small>第 '+esc(f.page)+' 页 · '+esc(f.section||'')+'</small><blockquote>'+esc(f.text)+'</blockquote>').join(''))).join('')}
  ${high(id).filter(h=>h.evidence_type==='SUBSTANTIVE_POSITIVE_IMPACT').map(h=>entry(tag('正向证据')+'<p>目标贡献　'+esc(h.target_contribution)+'</p><p>引用方行为　'+esc(h.citing_action)+'</p><small>'+esc(h.limitations.join(' '))+'</small>')).join('')}
  ${people.map(p=>entry(esc(p.name||p.team_id)+' '+tag(p.status,true)+(p.distinctions||[]).map(d=>link(d.source,d.title)).join(' ')+link(p.source,'团队来源'))).join('')}
  ${e.excerpts.map(s=>entry(`<button data-pdf="${s.page}">第 ${s.page} 页</button> ${esc(s.section)}<blockquote>${s.anchor?esc(s.quote).replace(esc(s.anchor),'<mark>'+esc(s.anchor)+'</mark>'):esc(s.quote)}</blockquote>
  ${e.findings.filter(f=>f.span_id===s.span_id).map(f=>tag(f.label)+esc(f.reason)).join('<br>')}<details><summary>阅读上下文</summary>${esc(s.context)}</details>`)).join('')}</div></div>`
  document.querySelector('dialog').showModal()
  document.querySelector('dialog').scrollTop=0
  const path='/api/pdf/'+e.document?.sha256
  const local=e.document&&(await fetch(path,{method:'HEAD'})).ok
  if(currentId!==id)return
  function go(n){
    $('pdf').innerHTML=link(url?.split('#')[0]+'#page='+n,'公开全文 · 第 '+n+' 页')+(local?`<iframe title="论文原文" src="${path}#page=${n}"></iframe>`:'<p class="sub">本地没有此版本的 PDF 缓存，可查看归档短引。</p>')
  }
  go(pageNo)
  document.querySelectorAll('[data-pdf]').forEach(b=>b.onclick=()=>go(b.dataset.pdf))
}
const graphKinds = {
  '明确正面评价':'#2d7860',
  '方法采用':'#376da5',
  '方法扩展':'#725697',
  '其他':'#637581',
  '开源与产业资源':'#9a5c24',
  '已核验引用者':'#187a80'
}
const graphLayers = [
  ['high','高价值引用','当前作品暂无已确认的高价值引用证据。'],
  ['all','全部引用','当前作品暂无引用论文记录。'],
  ['people','引用者','当前作品暂无已核验且关联到引用证据的作者或团队。'],
  ['resources','资源','当前作品暂无关联的开源与产业资源。']
]
const citationLabels = row => [...new Set([row.kind,...(row.labels||[])].filter(Boolean))]
const graphCitationKind = kind => ['明确正面评价','方法采用','方法扩展'].includes(kind) ? kind : '其他'

function graphPapers(rows){
  const papers=[]
  for(const row of rows.values()){
    const p=row.citing
    const identifiers=['entity_key','doi','arxiv_id','openalex_id','semantic_id']
      .filter(key=>p[key]).map(key=>key+':'+p[key].trim().toLowerCase())
    const title=p.title.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim()
    const matches=papers.filter(paper=>paper.identities.some(i=>identifiers.some(id=>i.identifiers.includes(id))))
    if(!matches.length){
      const byTitle=papers.filter(paper=>(!identifiers.length||paper.identities.every(i=>!i.identifiers.length))&&
        paper.identities.some(i=>title&&i.title===title&&(!i.year||!p.year||i.year===p.year)))
      if(byTitle.length===1)matches.push(byTitle[0])
    }
    const identity={identifiers,title,year:p.year}
    const paper=matches[0]
    if(!paper){
      papers.push({name:p.title,rows:[row],identities:[identity]})
      continue
    }
    paper.rows.push(row)
    paper.identities.push(identity)
    for(const match of matches.slice(1)){
      paper.rows.push(...match.rows)
      paper.identities.push(...match.identities)
      papers.splice(papers.indexOf(match),1)
    }
  }
  return papers
}

function graph(){
  $('view').innerHTML=title('影响力图谱','选择一篇代表作，点击节点查看引用证据、引用者身份或资源来源。')+
    `<div class="graph-controls">
      <label for="target">目标作品 <select id="target">${works().map(w=>opt(w.title,workName(w.title))).join('')}</select></label>
      <div id="graph-layers" class="graph-layers" role="group" aria-label="图谱范围">
        ${graphLayers.map(([key,label])=>`<button type="button" data-layer="${key}" aria-pressed="${key==='high'}">${label}</button>`).join('')}
      </div>
    </div>
    <div id="graph-stats" class="graph-stats" aria-live="polite"></div>
    <section class="card graph-card">
      <div id="graph-legend" class="graph-legend" aria-label="颜色图例"></div>
      <div class="graph-viewport"><canvas id="map" tabindex="0" aria-label="影响力图谱，使用方向键浏览节点，按回车跳到详情链接"></canvas></div>
      <p id="graph-empty" role="status" hidden></p>
      <div id="graph-selection" class="graph-selection" aria-live="polite" hidden></div>
      <details id="graph-all" class="graph-all"><summary>查看全部引用</summary><div class="graph-list"></div></details>
    </section>`
  const canvas=$('map'),ctx=canvas.getContext('2d'),all=$('graph-all'),selection=$('graph-selection')
  let layer='high', work, papers=[], groups=[], positions=[], active=null

  function clipped(text,width){
    if(ctx.measureText(text).width<=width)return text
    const chars=Array.from(text)
    while(chars.length&&ctx.measureText(chars.join('')+'…').width>width)chars.pop()
    return chars.join('')+'…'
  }

  function draw(){
    const width=canvas.clientWidth
    if(!width)return
    const columns=width>=560?2:1
    const rowHeight=42, groupGap=35
    const contentHeight=groups.reduce((sum,group)=>sum+groupGap+rowHeight*Math.ceil(group.nodes.length/columns),0)
    const height=groups.length?Math.max(280,contentHeight+34):130
    const scale=Math.min(window.devicePixelRatio||1,2)
    canvas.style.height=height+'px'
    canvas.width=Math.round(width*scale)
    canvas.height=Math.round(height*scale)
    ctx.scale(scale,scale)
    const cx=columns===2||!groups.length?width/2:40
    const cy=Math.min(height/2,columns===2?175:125)
    const radius=Math.min(columns===2||!groups.length?39:28,width/8)
    const padding=12
    positions=[]
    let top=(height-contentHeight)/2
    for(const {kind,nodes} of groups){
      ctx.font=`600 ${graphCitationKind(kind)==='其他'?12:14}px Segoe UI, Microsoft YaHei, sans-serif`
      ctx.textAlign='left'
      ctx.fillStyle=graphKinds[kind]
      ctx.fillText(kind+' · '+nodes.length,columns===2?padding:92,top+11)
      top+=groupGap
      nodes.forEach((node,i)=>{
        const side=columns===2&&i%2===0?-1:1
        const x=columns===2?cx+side*width*.18:84
        const y=top+(Math.floor(i/columns)+.5)*rowHeight
        const labelX=x+side*14
        const labelWidth=side===-1?labelX-padding:width-labelX-padding
        positions.push({node,x,y,side,labelX,labelWidth,
          left:side===-1?padding:x-10,right:side===-1?x+10:width-padding})
      })
      top+=Math.ceil(nodes.length/columns)*rowHeight
    }
    for(const {node,x,y} of positions){
      ctx.beginPath();ctx.moveTo(cx,cy);ctx.lineTo(x,y)
      ctx.strokeStyle=graphKinds[node.kind]+(node===active?'bb':'54')
      ctx.lineWidth=node===active?2:1
      ctx.stroke()
    }
    for(const position of positions){
      const {node,x,y,side,labelX,labelWidth,left,right}=position
      const color=graphKinds[node.kind]
      const emphasized=graphCitationKind(node.kind)!=='其他'
      const labelOffset=emphasized?19:15
      position.hitBottom=y+labelOffset+2
      if(node===active){
        ctx.fillStyle=color+'18'
        ctx.beginPath();ctx.roundRect(left,y-17,right-left,19+labelOffset,7);ctx.fill()
      }
      ctx.fillStyle=color
      ctx.beginPath();ctx.arc(x,y,node===active?6:4.5,0,Math.PI*2);ctx.fill()
      ctx.textAlign=side===-1?'right':'left'
      ctx.font='600 13px Segoe UI, Microsoft YaHei, sans-serif'
      ctx.fillStyle='#162e3c'
      const name=clipped(node.name,labelWidth)
      const nameWidth=ctx.measureText(name).width
      ctx.fillText(name,labelX,y)
      ctx.font=`${emphasized?14:12}px Segoe UI, Microsoft YaHei, sans-serif`
      ctx.fillStyle=color
      const label=clipped(node.label,labelWidth)
      ctx.fillText(label,labelX,y+labelOffset)
      const textWidth=Math.max(nameWidth,ctx.measureText(label).width)
      position.hitLeft=side===-1?Math.max(left,labelX-textWidth-4):left
      position.hitRight=side===-1?right:Math.min(right,labelX+textWidth+4)
    }
    ctx.fillStyle='#142f3e'
    ctx.beginPath();ctx.arc(cx,cy,radius,0,Math.PI*2);ctx.fill()
    ctx.fillStyle='white'
    ctx.textAlign='center'
    ctx.font='600 12px Segoe UI, Microsoft YaHei, sans-serif'
    ctx.fillText(clipped(workName(work),radius*2-12),cx,cy+4)
  }

  function labels(rows){
    return [...new Set(rows.flatMap(citationLabels))].map(label=>tag(label,true)).join('')
  }

  function evidenceLinks(rows){
    return rows.map((row,i)=>button(row.evidence_id,rows.length===1?'查看证据':'查看证据 '+(i+1)+' · '+row.kind)).join(' ')
  }

  function openList(){
    const list=all.querySelector('.graph-list')
    if(!all.open||list.childElementCount)return
    list.innerHTML=papers.length?papers.map(p=>entry(
      p.rows.length===1?button(p.rows[0].evidence_id,p.name)+`<div>${labels(p.rows)}</div>`
      :`<strong>${esc(p.name)}</strong><div>${labels(p.rows)}</div><div class="graph-evidence-links">${evidenceLinks(p.rows)}</div>`)).join('')
      :'<p class="sub">当前作品暂无引用论文记录。</p>'
  }

  function selectNode(node){
    active=node
    draw()
    selection.hidden=false
    let content
    if(node.profiles){
      const institutions=[...new Set(node.profiles.flatMap(p=>[...(p.affiliations||[]),p.institution]).filter(Boolean))]
      const bases=[...new Set(node.profiles.flatMap(p=>[p.basis,p.bibliographic_link?.method,p.binding]).filter(Boolean))]
      const sources=new Map()
      for(const profile of node.profiles){
        for(const d of profile.distinctions||[])sources.set(d.title+'|'+d.source,d)
        if(profile.source)sources.set(profile.source,{title:'团队核验来源',source:profile.source})
        const bibliography=profile.bibliographic_link?.source
        if(bibliography)sources.set(bibliography,{title:'作者与论文关联来源',source:bibliography})
      }
      content=tag(node.label,true)+(institutions.length?`<p>${esc(institutions.join(' · '))}</p>`:'')+
        bases.map(basis=>`<p class="sub">${esc(basis)}</p>`).join('')+
        [...sources.values()].map(d=>link(d.source,d.title)||esc(d.title)).join(' · ')+
        `<div class="graph-evidence-links">${evidenceLinks(node.rows)}</div>`
    }else if(node.resource){
      content=tag(node.label,true)+' '+link(node.resource.url,'打开资源来源')
    }else{
      content=labels(node.rows)+(node.highCount?tag(node.highCount+' 条高价值证据'):'')+
        `<div class="graph-evidence-links">${evidenceLinks(node.rows)}</div>`
    }
    selection.innerHTML=`<h2>${esc(node.name)}</h2>${content}`
  }

  function update(){
    work=$('target').value
    const rows=new Map((data.evidence||[]).filter(e=>e.target.title===work).map(e=>[e.evidence_id,e]))
    const cases=new Map()
    for(const item of data.high_value_evidence||[]){
      if(!rows.has(item.evidence_id))continue
      if(!cases.has(item.evidence_id))cases.set(item.evidence_id,new Set())
      cases.get(item.evidence_id).add(item.case_id||JSON.stringify([
        item.evidence_type,item.span_id,item.page,item.evidence_span,item.supporting_finding_ids
      ]))
    }
    papers=graphPapers(rows)
    const people=new Map()
    for(const profile of [...(data.important_people||[]),...(data.important_teams||[])]){
      const row=rows.get(profile.evidence_id)
      if(profile.status!=='VERIFIED'||!row)continue
      const label=profile.team_id?'已核验团队':'已核验作者'
      const name=profile.name||profile.team_id
      const key=profile.team_id||profile.person_id||JSON.stringify([name,profile.identifiers,profile.affiliations])
      if(!people.has(key))people.set(key,{name,label,kind:'已核验引用者',profiles:[],evidence:new Map()})
      const person=people.get(key)
      person.profiles.push(profile)
      person.evidence.set(row.evidence_id,row)
    }
    const highCount=[...cases.values()].reduce((sum,ids)=>sum+ids.size,0)
    $('graph-stats').innerHTML=[['引用论文',papers.length],['高价值证据',highCount],['已核验引用者',people.size]]
      .map(([label,total])=>`<span>${label} <strong>${count(total)}</strong></span>`).join('')

    let nodes
    if(layer==='people'){
      nodes=[...people.values()].map(person=>({...person,rows:[...person.evidence.values()]}))
    }else if(layer==='resources'){
      nodes=(data.ecosystem||[]).filter(x=>x.target===work)
        .map(resource=>({resource,name:resource.name,label:resource.platform,kind:'开源与产业资源'}))
    }else{
      nodes=papers.flatMap(paper=>{
        const highRows=paper.rows.filter(row=>cases.has(row.evidence_id))
        if(layer==='high'&&!highRows.length)return []
        const primary=highRows.length?highRows:paper.rows
        const row=primary.find(item=>graphCitationKind(item.kind)!=='其他')||primary[0]
        const kind=graphCitationKind(row.kind)
        return [{...paper,kind,label:kind,highCount:highRows.reduce((sum,row)=>sum+cases.get(row.evidence_id).size,0)}]
      })
    }
    groups=Object.keys(graphKinds).map(kind=>({kind,nodes:nodes.filter(node=>node.kind===kind)}))
      .filter(group=>group.nodes.length)
    $('graph-legend').innerHTML=groups.map(({kind})=>
      `<span class="${graphCitationKind(kind)==='其他'?'':'graph-legend-emphasis'}"><i style="background:${graphKinds[kind]}"></i>${kind==='其他'?'背景、一般引用及其他':kind}</span>`).join('')
    $('graph-legend').hidden=!groups.length
    $('graph-empty').hidden=!!groups.length
    $('graph-empty').textContent=graphLayers.find(([key])=>key===layer)[2]
    canvas.tabIndex=groups.length?0:-1
    canvas.title=work
    canvas.style.cursor=''
    all.open=false
    all.querySelector('.graph-list').replaceChildren()
    active=null
    selection.hidden=true
    selection.replaceChildren()
    draw()
  }

  function hit(event){
    const {left,top}=canvas.getBoundingClientRect()
    const x=event.clientX-left,y=event.clientY-top
    return positions.find(p=>x>=p.hitLeft&&x<=p.hitRight&&y>p.y-17&&y<p.hitBottom)?.node
  }
  canvas.onpointermove=event=>{
    const node=hit(event)
    canvas.title=node?.name||work
    canvas.style.cursor=node?'pointer':'default'
  }
  canvas.onclick=event=>{
    const node=hit(event)
    if(node)selectNode(node)
  }
  canvas.onkeydown=event=>{
    const direction={ArrowDown:1,ArrowRight:1,ArrowUp:-1,ArrowLeft:-1}[event.key]
    if(direction){
      event.preventDefault()
      const index=positions.findIndex(p=>p.node===active)
      const position=positions[index===-1?0:Math.min(Math.max(0,index+direction),positions.length-1)]
      if(position){
        selectNode(position.node)
        const viewport=canvas.parentElement
        if(position.y<viewport.scrollTop||position.y>viewport.scrollTop+viewport.clientHeight-20)
          viewport.scrollTop=Math.max(0,position.y-viewport.clientHeight/2)
      }
    }
    if(event.key==='Enter'&&active){
      event.preventDefault()
      selection.querySelector('button,a')?.focus()
    }
  }
  $('target').onchange=update
  $('graph-layers').onclick=event=>{
    const selected=event.target.closest('button[data-layer]')
    if(!selected||selected.dataset.layer===layer)return
    layer=selected.dataset.layer
    for(const b of selected.parentElement.children)b.setAttribute('aria-pressed',b===selected)
    update()
  }
  all.ontoggle=openList
  graphObserver=new ResizeObserver(draw)
  graphObserver.observe(canvas)
  update()
}
async function eco(){
  const root=$('view'), current=run
  if(data.frozen){
    root.innerHTML=title('开源与产业','本轮仅调查论文引用，未运行生态分析。可切换至包含生态结果的运行记录。')
    return
  }
  const result=data.ecosystem_impact
  const archived=meta.runs.includes(ecosystemRun)&&run!==ecosystemRun ?
    '/?run='+encodeURIComponent(ecosystemRun)+'&view=eco' : ''
  const options={run,archived,assets:data.ecosystem,adoption:data.adoption,
    view:new URLSearchParams(location.search).get('impact')}
  if(!document.querySelector('link[href^="/ecosystem-panel.css"]')){
    const stylesheet=document.createElement('link')
    stylesheet.rel='stylesheet'
    stylesheet.href='/ecosystem-panel.css?v=shared-featured-cards'
    document.head.append(stylesheet)
  }
  root.innerHTML='<p role="status">正在加载生态影响面板…</p>'
  try {
    const {renderEcosystemPanel}=await import('/ecosystem-panel.js?v=shared-featured-cards')
    if(page==='eco'&&run===current)renderEcosystemPanel(root,result,options)
  } catch(error) {
    if(page!=='eco'||run!==current)return
    root.innerHTML='<p role="alert">生态影响面板加载失败。请刷新页面重试。</p>'
    console.error(error)
  }
}
function evaluation(){
  if(data.frozen){
    const rows=works().map(w=>{
      const {previous:a,current:b}=data.summary[w.key]
      const diff=(x,y)=>esc(x+' → '+y)
      return [esc(w.key),diff(a.B,b.B),diff(a.A,b.A),diff(a.substantive,b.substantive),diff(a.stops.FINISHED||0,b.stops.FINISHED||0),diff(a.steps,b.steps)]
    })
    $('view').innerHTML=title('实验评测','V8.6 → V'+data.version+' · 同一批 '+data.evidence.length+' 篇 PDF · deepseek-v4.1-flash-1017')+
      card(table(['代表作','B 类（含 A）','A 类','非背景事实篇数','正常收尾','决策轮数'],rows)+
      (data.version==='8.7'?'<p>原有 11 篇 B 类均保留，按论文和正向类型计保留 13 / 16 项。新增 3 篇中有 1 篇归属存疑。两版均无已确认独立的 B 类。</p>'+
      '<p>按旧收尾规则重算新轨迹，19 篇可正常结束。新规则允许 3 篇撤回主张，另有 5 篇因明确缺口转为部分完成。</p>':'<p>对照使用相同的 PDF 和冻结顺序。非背景事实包括数据复用、基线与比较；只有符合标准的方法采用、扩展或正向评价计入 B 类。</p>')+
      data.evidence.filter(e=>e.note).map(e=>entry(button(e.evidence_id,e.citing.title)+esc(e.note))).join(''))
    return
  }
  const c=data.coverage,v=data.validation,x=data.experiments
  const lab=data.research_evaluation
  $('view').innerHTML=title('实验评测','自动指标衡量覆盖和可回查性。人工语义评分待独立标注。')+
  metrics([['决策次数',c.decisions],['回查关系',v?.checked_evidence],['验证错误',v?.errors?.length],['模型响应解析',c.model_request_outcomes.parsed||0]])+
  (data.frozen?card('<div class="row"><b>固定代表作 · 各调查 20 篇</b>'+goto('rank','查看检索过程')+'</div><p>沿用 V8.6 的候选顺序与身份核验。高价值数量为自动判定。'+(data.version==='8.7'?'含 1 篇争议案例。':'StateNet 补跑，另两篇复用原调查。')+'作者独立性请逐篇查看。</p>'+table(['代表作','B 类（含 A）','A 类','非背景事实篇数','正常收尾'],works().map(w=>{const m=data.summary[w.key].current;return [esc(w.key),m.B,m.A,m.substantive,m.stops.FINISHED||0]}))+goto('graph','查看影响力图谱')+'　'+goto('eval','查看实验评测')):comparison())+ '<br>'+card('<h2>未核实原因</h2>'+Object.entries({fulltext_unavailable:'未取得全文',reference_unresolved:'参考文献未匹配',reference_only:'未找到正文',located_unknown:'引用用途存疑'}).map(([k,v])=>{
    const items=data.evidence.filter(e=>e.stage===k)
    return '<details><summary>'+v+' · '+items.length+'</summary>'+items.map(e=>entry(button(e.evidence_id,e.citing.title)+'<p>'+esc(e.reason)+'</p>')).join('')+'</details>'
  }).join(''))+'<br>'+
  card('<h2>模型请求</h2>'+Object.entries(c.model_request_outcomes).map(([k,n])=>tag(k+' · '+n)).join('')+
    '<p>定位率 '+((c.location_rate_of_pdfs||0)*100).toFixed(1)+'%　已定位关系分类核实率 '+((c.classification_rate_of_located||0)*100).toFixed(1)+'%</p>')+
  (lab?'<br>'+card('<h2>研究架构 · '+esc(lab.protocol.harness)+' / '+esc(lab.protocol.layer)+'</h2>'+
    metrics([['独立正向论文',lab.outcomes.independent_positive_works],['去重引用论文',lab.outcomes.unique_citing_works],
             ['已核实主张',lab.outcomes.verified_claims],['主动检索核实新增',lab.retrieval.new_confirmed_relations]])+
    '<details><summary>主动检索与发现路径</summary>'+Object.entries(data.active_leads||{}).map(([key,leads])=>
      '<h3>'+esc(key)+'</h3>'+leads.map(l=>entry('<b>'+esc(l.paper.title)+'</b> '+tag(l.overlaps_graph?'图谱重叠':'主动检索线索',true)+
        l.paths.map(p=>'<p>'+esc(p.source)+' · '+esc(p.query)+' '+link(p.provenance?.[0]?.url,'来源')+'</p>').join(''))).join('')).join('')+
    (data.retrieval_observations||[]).map(o=>entry(tag(o.status,true)+' '+esc(o.source)+' · '+esc(o.query))).join('')+'</details>'):'')+
  (x?x.groups.map(g=>'<br>'+card('<h2>'+esc(g.name)+'</h2><p class="sub">'+esc(g.note)+'</p>'+table(g.columns.map(esc),g.rows.map(r=>r.map(v=>/^E-[a-f0-9]{12}$/.test(v)?button(v,v):esc(v))))+experimentDetails(g))).join(''):'')
}
function experimentDetails(g){
  if(g.orders)return '<details><summary>核查顺序与原始证据</summary>'+Object.entries(g.orders).map(([k,ids])=>entry('<b>'+esc(k)+'</b><br>'+ids.map(id=>button(id,id)).join(' '))).join('')+'</details>'
  if(Array.isArray(g.details))return '<details><summary>逐条核对各组判断与复核原因</summary>'+g.details.map(d=>entry('<b>'+esc(d.id)+'</b>'+d.cells.map((cell,i)=>'<details><summary>'+esc(g.rows[i][0])+' · '+esc(cell.map(f=>f.label).join('、')||'未通过')+'</summary>'+cell.map(f=>'<blockquote>'+esc(f.quote)+'</blockquote>'+esc(f.reason)).join('')+'<p>'+esc(d.gaps[i])+'</p></details>').join(''))).join('')+'</details>'
  if(g.details)return '<details><summary>查看独立样本与模型原文</summary>'+Object.entries(g.details).map(([k,items])=>entry('<b>'+esc(k)+'</b>'+items.map(x=>'<details><summary>'+esc(x.title)+'</summary>'+tag(x.located?'已定位':'未定位',!x.located)+link(x.pdf?.url,'原文')+(x.classified||[]).map(f=>'<blockquote>'+esc(f.quote)+'</blockquote>'+tag(f.label)+esc(f.reason)).join('')+'</details>').join(''))).join('')+'</details>'
  return ''
}
function launch(){
  $('view').innerHTML=title('发起调研','启动一个独立调查。使用相同的本地响应缓存，新结果另存。')+
    card(`<form><div class="dual"><label>运行模式<select name="profile"><option value="quick">快速验证</option><option value="standard">标准调查</option><option value="deep">深度调查</option></select></label>
    <label>研究侧重<input name="focus" placeholder="可选，例如 speech"></label>
    <label>英文名<input name="scholar" required value="Kai Yu"></label><label>中文名<input name="scholar_zh" required value="俞凯"></label>
    <label>英文机构<input name="institution" required value="Shanghai Jiao Tong University"></label><label>中文机构<input name="institution_zh" required value="上海交通大学"></label>
    <label>公开学术主页<input type="url" required name="homepage" value="https://x-lance.sjtu.edu.cn/~kaiyu/"></label>
    <label>调查起始年份<input type="number" min="1800" required name="from_year" value="2005"></label>
    <label>代表作数量<input required type="number" min="1" max="6" name="representatives"></label>
    <label>正式全文预算<input required type="number" min="1" max="100" name="fulltext_limit"></label></div>
    <p id="budget"></p><p>${tag(meta.enabled?meta.model:'规则模式')} ${meta.rpm?'每分钟上限 '+meta.rpm+' 次':''} · 模型配置读取本地 .env</p>
    <button class="primary">开始调查</button> <span id="message"></span></form>`)
  const form=document.querySelector('form')
  function preset(){
    const p=meta.profiles[form.elements.profile.value]
    for(const field of ['representatives','fulltext_limit'])form.elements[field].value=p[field]
    $('budget').textContent='每篇候选 '+p.candidates_per_work+' 条 · 试查每篇 '+p.pilot_size+' 条 · 单次执行模型请求上限 '+p.llm_budget
  }
  form.elements.profile.onchange=preset;preset()
  form.onsubmit=async event=>{
    event.preventDefault()
    const submit=form.querySelector('button')
    submit.disabled=true
    try{
      const x=await api('start',Object.fromEntries(new FormData(form)))
      $('message').textContent='已启动 '+x.run
      await live()
    }catch(e){$('message').textContent=e.message;submit.disabled=false}
  }
}
$('close').onclick=()=>document.querySelector('dialog').close()
document.addEventListener('click',async event=>{
  const b=event.target.closest('button')
  if(!b)return
  const x=b.dataset
  if(x.tab){currentId='';show(x.tab)}
  if(x.id)await detail(x.id)
  if(x.control){
    try{await api('control/'+x.run+'/'+x.control,{});await live()}catch(e){alert(e.message)}
  }
  if(x.open){location.href='/?run='+encodeURIComponent(x.open)}
})
init().catch(error=>$('view').textContent=error.message)
