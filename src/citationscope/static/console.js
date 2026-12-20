const $ = id => document.getElementById(id)
const pages = {
  home:['调研总览','M3 3h7v8H3zM14 3h7v5h-7zM3 15h7v6H3zM14 12h7v9h-7z'],
  rank:['代表作筛选','M3 5h18l-7 8v6l-4 2v-8z'],
  evidence:['证据浏览','M13 20H5V3h10l4 4v5M9 8h5M9 12h3M20 17a4 4 0 1 1-8 0 4 4 0 1 1 8 0M19 20l3 3'],
  graph:['影响力图谱','M14 5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M7 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M10 7l-4 8M13 7l5 8M7 18h10'],
  eco:['开源与产业','M3 21V9h7v12M10 21V3h11v18M1 21h22M14 7h3M14 11h3M14 15h3'],
  replay:['调查回放','M3 11a9 9 0 1 1 2 7M3 5v6h6M10 8l6 4-6 4z'],
  eval:['实验评测','M3 3v18h18M8 16v-4M13 16V6M18 16V9'],
  new:['发起调研','M12 5v14M5 12h14']
}
const navGroups=[['调研工作台',['home','rank','evidence']],['影响力分析',['graph','eco']],['智能体',['replay','eval']]]
const navIcon=key=>`<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${pages[key][1]}"/></svg>`
const menu=$('menu'),rail=$('rail')
function toggleMenu(open){
  rail.classList.toggle('expanded',open)
  menu.setAttribute('aria-expanded',String(open))
}
menu.onclick=()=>toggleMenu(!rail.classList.contains('expanded'))
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&rail.classList.contains('expanded')){toggleMenu(false);menu.focus()}
})
document.addEventListener('click',event=>{if(!rail.contains(event.target))toggleMenu(false)})
$('navigation').innerHTML=navGroups.map(([group,keys])=>`<div class="nav-group" role="group" aria-label="${group}">
  <div class="group-label">${group}</div>${keys.map(key=>`<button data-tab="${key}">${navIcon(key)}${pages[key][0]}</button>`).join('')}</div>`).join('')
rail.querySelector('.create').innerHTML=navIcon('new')+pages.new[0]
function updateNavigation(tab){
  const opened=rail.classList.contains('expanded')
  toggleMenu(false)
  if(opened)menu.focus()
  const group=navGroups.find(([,keys])=>keys.includes(tab))
  $('category').textContent=group?.[0]||'调研工作台'
  $('section').textContent=pages[tab][0]
  document.title=pages[tab][0]+' · ScholarLens'
  rail.querySelectorAll('[data-tab]').forEach(b=>{
    if(b.dataset.tab===tab)b.setAttribute('aria-current','page')
    else b.removeAttribute('aria-current')
  })
}
let baseline, liveRun, launchedRun, meta, data, run, page='home', currentId=''
const esc = value => displayName(value ?? '—').replace(/[&<>"']/g, c => '&#'+c.charCodeAt(0)+';')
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
const displayName = s => String(s).replace(/^Towards Multi-modal Conversational Agents on Mobile GUI$/i,'META-GUI').replace(/Towards Universal Dialogue State Track(?:ing)?/gi,'StateNet')
const workName = s => displayName(s).split(':')[0].slice(0,38)
const high = id => (data.high_value_evidence||[]).filter(x=>x.evidence_id===id)
const impact = id => high(id).length ? tag('高价值') : ''
const workOrder = w => ({'F5-TTS':0,StateNet:1,'META-GUI':2})[workName(w.title)]??3
const works = () => [...data.coverage.per_work].sort((a,b)=>workOrder(a)-workOrder(b))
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
  focusWork=0;focusEvidence=''
  const requestedBoard=new URLSearchParams(location.search).get('board')
  graphMode=result.frozen&&['flow','people'].includes(requestedBoard)?requestedBoard:'papers'
  data=result
  run=name
  currentId=''
  show(Object.hasOwn(pages,requestedView)?requestedView:page)
}
async function init(){
  meta=await api('runs')
  const active=new URLSearchParams(location.search).get('run')
  meta.runs=meta.runs.filter(name=>['v98-full','v89-full'].includes(name)||
    (name===active&&sessionStorage.getItem('created:'+name)))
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
  const msg=$('message'),task=tasks.find(t=>t.run===launchedRun)
  if(msg&&launchedRun){
    msg.innerHTML=esc(launchedRun)+' · '+(task?esc(task.status)+' · 已核查 '+task.count+' 条':'请刷新运行记录')+
      (task&&['运行中','已暂停或失败'].includes(task.status)?` <button type="button" data-run="${esc(task.run)}" data-control="${task.status==='运行中'?'pause':'resume'}">${task.status==='运行中'?'暂停':'继续'}</button>`:'')+
      (task?.status==='已结束'?` <button type="button" data-open="${esc(task.run)}">查看结果</button>`:'')
  }
  if(liveRun && liveRun===run && !tasks.some(t=>t.run===run) && !document.querySelector('dialog').open){
    liveRun=null
    setTimeout(()=>{if(page==='home')load($('runs').value)},5000)
  }
  if(tasks.some(t=>t.run===run&&t.status==='外部任务'))liveRun=run
}
function show(tab){

  clearInterval(timer)
  page=tab
  if(run){
    const url=new URL(location.href)
    url.searchParams.set('view',page)
    if(page==='graph')url.searchParams.set('board',graphMode)
    else url.searchParams.delete('board')
    url.searchParams.set('run',run)
    history.replaceState(null,'',url)
  }
  $('live').hidden=true
  updateNavigation(page)
  if(!data&&tab!=='new')return
  ;({home,rank,graph,evidence,replay,eco,eval:evaluation,new:launch})[page]()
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
const palette = {'高价值正面评价':'#007964','普通正面评价':'#208690','待核验学者线索':'#b17419','背景引用':'#839bae','明确正面评价':'#098570','方法采用':'#3974c8','方法扩展':'#895fc4','基线比较':'#d68b37','数据集复用':'#bf5e84','知名学者引用':'#a36017'}
const paint = label => palette[label]||'#687c92'
const chip = label => `<span class="chip" style="--tone:${paint(label)}">${esc(label==='明确正面评价'?'正面评价':label)}</span>`
const scholars = e => (data.important_people||[]).filter(p=>p.evidence_id===e.evidence_id&&p.status==='VERIFIED')
const types = e => [...new Set([
  ...(scholars(e).length||high(e.evidence_id).some(h=>h.evidence_type.startsWith('DISTINGUISHED'))?['知名学者引用']:[]),
  ...high(e.evidence_id).flatMap(h=>(h.impact_types||[]).map(t=>({METHOD_ADOPTION:'方法采用',METHOD_EXTENSION:'方法扩展',POSITIVE_EVALUATION:'明确正面评价'})[t])).filter(Boolean)
])]
const premiumPraise=e=>types(e).includes('明确正面评价')
const pendingInfo=e=>(e.pending||[]).map(p=>entry(tag('待核验学者线索',true)+' '+esc(p.name)+'<p>名录线索 · '+esc(p.roster.join(' / '))+'。尚未确认与署名作者为同一人，不计入已核验学者。</p>')).join('')
function shownLabels(e,all=true){
  const labels=distinct([...types(e),...(all?citationLabels(e):[])])
  if(all&&e.pending?.length)labels.push('待核验学者线索')
  return labels.map(k=>k==='明确正面评价'?(premiumPraise(e)?'高价值正面评价':'普通正面评价'):k)
}
const workTabs = () => works().map((w,i)=>`<button data-work="${i}" aria-pressed="${!i}">${esc(workName(w.title))}</button>`).join('')
const forWork = w => data.evidence.filter(e=>e.target.title===w.title)
function quotes(e){
  const id=e.evidence_id
  const hits=high(id).map(h=>[h.page,h.evidence_span])
  const facts=(data.impact_claims||[]).filter(c=>c.evidence_id===id).flatMap(c=>[[c.page,c.proof],...(c.evidence_fragments||[]).map(f=>[f.page,f.text])])
  const list=[...hits,...facts,...(e.excerpts||[]).map(s=>[s.page,s.quote])]
  const unique=new Map()
  for(const [p,q] of list)if(p&&q)unique.set(p+':'+q,[p,q])
  return [...unique.values()]
}

function home(){
  dimensions[5]=data.benchmark?'资源复用':'数据集复用'
  const c=data.coverage,s=data.manifest.scope
  const labels=Object.entries(c.verified_labels||{}).sort((a,b)=>b[1]-a[1])
  const total=labels.reduce((n,[,v])=>n+v,0)
  let offset=0
  const slices=labels.map(([k,v],i)=>{
    const start=offset
    offset+=v/total*360
    const point=t=>[90+86*Math.sin(t*Math.PI/180),90-86*Math.cos(t*Math.PI/180)].join(' ')
    const shape=v===total?'circle cx="90" cy="90" r="86"':`path d="M90 90 L${point(start)} A86 86 0 ${v>total/2?1:0} 1 ${point(offset)} Z"`
    return `<${shape} data-slice="${i}" fill="${paint(k)}" stroke="white" stroke-width="2"><title>${esc(k)} · ${v} 次</title></${shape.split(' ')[0]}>`
  }).join('')
  const verified=c.status.VERIFIED||0
  $('view').innerHTML=`<div class="row"><div>${title(s.scholar_zh+'  '+s.scholar,s.institution_zh+'  ·  '+s.from_year+'–'+s.to_year+'  ·  '+data.manifest.started_at.slice(0,10))}</div>
    ${data.frozen?tag('V'+data.version+' · 冻结调查'):tag(data.validation?.valid?'自动回查通过':'本地调查')}</div>`+
    metrics([['代表作',works().length],['引用关系',c.candidates],['取得全文',c.pdf_obtained],['高价值引用论文',c.high_value.distinct_papers]])+
    (data.benchmark?card('<div class="row"><b>ScholerLens · 主实验与消融实验</b>'+goto('eval','查看实验评测')+'</div>'):data.frozen?'':comparison())+
    card(`<div class="analysis">
      <div><h2>从全文到结论</h2>${bar('匹配全文',c.pdf_obtained,c.attempted)}${bar('定位引用',c.body_located,c.pdf_obtained)}${bar('核实用途',verified,c.body_located)}</div>
      <div><div class="row"><h2>引用用途</h2><small>${verified} 条核实关系 · ${total} 个用途标签</small></div>
      <div class="piebox"><svg viewBox="0 0 180 180" aria-label="用途标签占比">${slices}</svg><div>${labels.map(([k,v],i)=>`<button data-slice="${i}"><i style="background:${paint(k)}"></i>${esc(k)}<b>${v}</b><small>${Math.round(v*100/total)}%</small></button>`).join('')}</div></div></div></div>`)+
    (data.frozen?matrix():'')+
    card(`<div class="row"><h2>代表作引用溯源</h2><div class="seg" id="work-switch">${workTabs()}</div></div>
    <div class="row filterline"><div class="seg" id="scope-switch"></div>${goto('evidence','证据浏览')}</div>
    <div class="reader"><div id="quotes"></div><div id="paper"></div></div>
    <small>点击用途图可筛选已核实的引用。一条关系可含多种用途。学者署名仅表示参与，评价归于作者团队。</small>`)
  let cell=-1,wi=focusWork, mode=data.high_value_evidence?.length?'high':'all',filter=-1
  const list=$('quotes'),pane=$('paper')
  function subset(w){
    return forWork(w).filter(e=>cell>=0?matchesDimension(e,cell):filter>=0?e.status==='VERIFIED'&&citationLabels(e).includes(labels[filter][0]):mode==='all'||high(e.evidence_id).length)
  }
  function draw(){
    focusWork=wi
    document.querySelectorAll('[data-cell]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.cell===wi+'-'+cell))
    const rows=subset(works()[wi]).sort((a,b)=>types(b).length-types(a).length)
    document.querySelectorAll('#work-switch button').forEach((b,i)=>{
      b.setAttribute('aria-pressed',i===wi)
      b.textContent=workName(works()[i].title)+' · '+subset(works()[i]).length
    })
    document.querySelectorAll('[data-slice]').forEach(b=>b.classList.toggle('faded',filter>=0&&+b.dataset.slice!==filter))
    $('scope-switch').innerHTML=['high','all'].map((m,i)=>`<button data-mode="${m}" aria-pressed="${cell<0&&filter<0&&mode===m}">${i?'全部引用':'高价值证据'}</button>`).join('')+(cell>=0?`<button data-mode="all" aria-pressed="true">${dimensions[cell]} ×</button>`:'')+(filter>=0?`<button data-mode="all" aria-pressed="true">${esc(labels[filter][0])} ×</button>`:'')
    pane.innerHTML=''
    list.scrollTop=0
    const wanted=cell>=0?dimensions[cell]:labels[filter]?.[0]
    const excerpts=rows.map(e=>{
      const items=quotes(e)
      const claim=data.impact_claims?.find(q=>q.evidence_id===e.evidence_id&&(names[q.kind]||q.kind)===wanted)
      const k=claim?items.findIndex(([p,q])=>p===claim.page&&q===claim.proof):0
      if(k>0)items.unshift(...items.splice(k,1))
      return items
    })
    list.innerHTML=rows.map((e,i)=>{
      const badges=shownLabels(e)
      const items=excerpts[i]
      return `<button class="quote" data-index="${i}">${(badges.length?badges:citationLabels(e)).map(chip).join('')}<b>${esc(e.citing.title)}</b><span class="snippet">${esc(items[0]?.[1]||e.reason)}</span><small>${esc(scholars(e).map(p=>p.name).join(' · '))} ${items.length?'第 '+items[0][0]+' 页  ↗':'查看记录'}</small></button>`
    }).join('')||'<p class="sub">该代表作暂无匹配证据。</p>'
    function select(i){
      list.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',j===i))
      focusEvidence=rows[i].evidence_id
      paperView(pane,rows[i],excerpts[i])
    }
    list.onclick=event=>{
      const b=event.target.closest('[data-index]')
      if(b){select(+b.dataset.index);if(innerWidth<761)pane.scrollIntoView({block:'start'})}
    }
    if(rows.length)select(Math.max(0,rows.findIndex(e=>e.evidence_id===focusEvidence)))
  }
  $('work-switch').onclick=e=>{if(e.target.dataset.work!=null){wi=+e.target.dataset.work;draw()}}
  $('scope-switch').onclick=e=>{if(e.target.dataset.mode){cell=-1;mode=e.target.dataset.mode;filter=-1;draw()}}
  document.querySelectorAll('[data-slice]').forEach(b=>b.onclick=()=>{
    cell=-1;filter=filter===+b.dataset.slice?-1:+b.dataset.slice
    if(!subset(works()[wi]).length)wi=Math.max(0,works().findIndex(w=>subset(w).length))
    draw()
  })
  document.querySelectorAll('[data-cell]').forEach(b=>b.onclick=()=>{
    [wi,cell]=b.dataset.cell.split('-').map(Number)
    filter=-1
    draw()
    $('work-switch').scrollIntoView({block:'start',behavior:'smooth'})
  })
  if(works().length)draw()
}

function paperView(pane,e,items=quotes(e),initial=0){
  const path='/api/pdf/'+e.document?.sha256
  pane.innerHTML=`<div class="paperbar">${button(e.evidence_id,e.citing.title)}<div class="row"><select aria-label="切换证据片段">${items.map(([p,q,ref],i)=>opt(i,(ref?ref+' · ':'')+'p.'+p+' · '+q.slice(0,45))).join('')}</select>${page==='home'&&!pane.closest('dialog')?replayBtn(e):''}<a target="_blank" rel="noopener">打开原文 ↗</a></div></div><div class="sheet"></div>`
  const select=pane.querySelector('select'),sheet=pane.querySelector('.sheet')
  select.selectedIndex=Math.max(initial,0)
  let request=0
  async function locate(){
    const seq=++request
    const [page,quote]=items[+select.value]||[1,'']
    pane.querySelector('a').href=path+'#page='+page
    sheet.innerHTML='<p role="status">正在定位原文…</p>'
    try{
      const r=await api('preview/'+e.document.sha256,{page,quote:quote.slice(0,3000)})
      const img=new Image()
      img.alt='原文第 '+page+' 页'
      img.src='data:image/jpeg;base64,'+r.image
      await img.decode()
      if(seq!==request||!sheet.isConnected)return
      sheet.replaceChildren(img)
      if(r.continuation){
        const next=new Image()
        next.alt='跨页原文第 '+(page+1)+' 页'
        next.src='data:image/jpeg;base64,'+r.continuation.image
        sheet.append(next)
      }
      if(r.match!=='exact')sheet.insertAdjacentHTML('afterbegin',r.match==='partial'?'<small>已定位部分原文</small>':'<small>仅定位到页，未匹配文本</small>')
      sheet.scrollTop=r.y*img.height-sheet.clientHeight*.16
    }catch{
      if(seq===request)sheet.innerHTML=link(e.document?.url,'查看公开全文')+'<blockquote>'+esc(quote)+'</blockquote>'
    }
  }
  select.onchange=locate
  locate()
}
function rank(){
  if(data.frozen){
    $('view').innerHTML=title('代表作筛选',data.benchmark?'按研究方向各选 1 篇代表作，再独立筛选引用论文。':'本轮固定 '+works().length+' 篇代表作，沿用 V8.6 的引用筛选结果。')+
      card(`<div class="seg" id="picks">${workTabs()}</div><div id="journey"></div>`)
    function journey(i){
      focusWork=i
      const w=works()[i]
      $('picks').querySelectorAll('button').forEach((b,n)=>b.setAttribute('aria-pressed',n===i))
      $('journey').innerHTML=`<h2>${esc(displayName(w.title))}</h2>${data.benchmark?tag(w.direction)+'<p>'+esc(w.shortlist[0]?.reason)+'</p><details><summary>方向排序前五名</summary>'+table(['论文','排序分'],w.shortlist.slice(0,5).map(r=>[esc(r.title),r.score?.toFixed(3)??'—']))+'</details>':'<small>'+esc(w.start)+' — '+esc(w.until)+'</small>'}
      <div class="journey">${[['多源检索',w.raw],['去重候选',w.pool],['进入排序',w.ranked],['正文调查',w.picks.length]].map(([label,n],j)=>`<div><small>0${j+1}　${label}</small><strong>${count(n)}</strong><div class="track"><i style="width:${100*n/Math.max(w.raw,1)}%"></i></div></div>`).join('')}</div>
      <details><summary>检索来源与状态</summary>${table(['来源','状态','返回量'],w.sources.map(s=>[esc(s.source),esc(s.status),esc(s.count)]))}</details>
      <details><summary>入选引用与依据 · ${w.picks.length} 篇</summary>${w.picks.map((p,i)=>entry(tag(i+1,true)+button(p.id,p.title)+'<p>'+esc(p.why)+'</p>')).join('')}</details>`
    }
    $('picks').onclick=e=>{if(e.target.dataset.work!=null)journey(+e.target.dataset.work)}
    journey(focusWork)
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
    <select id="type"><option value="">全部用途</option>${['高价值','高价值正面评价','普通正面评价','待核验学者线索','待复核','未取得全文',...Object.keys(data.coverage.verified_labels)].map(t=>opt(t,t)).join('')}</select></div>`+card('<div id="list"></div>')
  function draw(){
    const t=$('type').value,w=$('work').value,q=$('query').value.toLowerCase()
    const rows=data.evidence.filter(e=>(!w||displayName(e.target.title)===w)&&(!q||JSON.stringify([e.code,e.candidate,e.evidence_id,e.citing.title,e.pending,e.excerpts,e.reason]).toLowerCase().includes(q))&&
      (!t||shownLabels(e).includes(t)||e.labels.includes(t)||(t==='高价值'&&high(e.evidence_id).length)||(t==='待复核'&&e.status==='NEEDS_REVIEW')||(t==='未取得全文'&&!e.document)))
    $('list').innerHTML='<h2>'+rows.length+' 条核查记录</h2>'+rows.map(e=>entry((e.code?tag(e.code,true)+tag(e.stop,true):'')+(e.grade?tag(e.grade+' 类高价值'):impact(e.evidence_id))+(e.note?tag('复核有争议',true):'')+button(e.evidence_id,e.citing.title)+'<br>'+tag(workName(e.target.title),true)+(shownLabels(e).map(l=>tag(l)).join('')+(e.labels.length?'':tag(e.document?'待复核':'未取得全文',true)))+'<small>'+esc(e.evidence_id)+'</small>')).join('')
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
  ${shownLabels(e).map(chip).join("")}${pendingInfo(e)}<p>${tag(e.author_overlap||'作者重合情况未知',true)}</p>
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
const graphLayers = [
  ['high','高价值引用','当前作品暂无已确认的高价值引用证据或知名学者引用。'],
  ['all','全部引用','当前作品暂无引用论文记录。']
]
const citationLabels = row => [...new Set([row.kind,...(row.labels||[])].filter(Boolean))]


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

function paperGraph(){
  $('view').innerHTML=title('影响力图谱','同一篇论文可连接多个类别，总数按论文去重。选择论文可突出全部关联。')+
    (data.frozen?tabs():'')+
    `<div class="row graph-controls"><div class="seg" id="graph-works">${workTabs()}</div>
    <div class="seg" id="graph-layers">${graphLayers.map(([key,label])=>`<button data-layer="${key}">${label}</button>`).join('')}</div></div>
    <p id="graphStats"></p><div class="atlas"><section class="card" id="network"></section><section class="card" id="inspector"></section></div>`
  const current=data.evidence.find(e=>e.evidence_id===focusEvidence)
  let index=focusWork,layer=current&&!types(current).length&&!high(current.evidence_id).length?'all':'high'
  const net=$('network'),info=$('inspector')
  function draw(){
    focusWork=index
    const w=works()[index],all=forWork(w)
    document.querySelectorAll('#graph-works button').forEach((b,i)=>b.setAttribute('aria-pressed',index===i))
    document.querySelectorAll('#graph-layers button').forEach(b=>b.setAttribute('aria-pressed',layer===b.dataset.layer))
    const papers=graphPapers(all.filter(e=>layer==='all'||types(e).length||high(e.evidence_id).length))
    const praised=graphPapers(all.filter(e=>citationLabels(e).includes('明确正面评价')))
    $('graphStats').innerHTML=tag('已核实正面评价 '+praised.length+' 篇')+'　'+tag('其中高价值 '+graphPapers(all.filter(premiumPraise)).length+' 篇')+'　'+tag('待核验学者线索 '+all.flatMap(e=>e.pending||[]).length+' 条',true)
    const groups=new Map()
    papers.sort((a,b)=>types(b.rows[0]).length-types(a.rows[0]).length)
    papers.forEach((p,i)=>{
      const labels=distinct(p.rows.flatMap(e=>shownLabels(e,layer==='all')))
      for(const k of labels.length?labels:['其他']){
        if(!groups.has(k))groups.set(k,[])
        groups.get(k).push(i)
      }
    })
    info.innerHTML=''
    if(!papers.length){net.textContent=graphLayers.find(l=>l[0]===layer)[2];return}
    const height=Math.max(410,papers.length*46+24,groups.size*54+24),center=height/2
    const paperY=i=>12+(i+.5)*(height-24)/papers.length
    const paths=[],nodes=[]
    Array.from(groups).forEach(([k,ids],j)=>{
      const cy=12+(j+.5)*(height-24)/groups.size,color=paint(k)
      paths.push(`<path d="M18 ${center} C28 ${center},24 ${cy},37 ${cy}" stroke="${color}" stroke-width="3"/>`)
      nodes.push(`<div class="branch" style="top:${cy}px;--tone:${color}">${esc(k)} · ${ids.length}</div>`)
      for(const i of ids)paths.push(`<path data-edge="${i}" d="M38 ${cy} C54 ${cy},48 ${paperY(i)},61 ${paperY(i)}" stroke="${color}" stroke-width="2"/>`)
    })
    papers.forEach((p,i)=>nodes.push(`<button class="leaf" data-node="${i}" title="${esc(p.name)}" style="top:${paperY(i)}px;--tone:${paint(shownLabels(p.rows[0])[0])}">${esc(p.name)}</button>`))
    net.innerHTML=`<div class="tree" style="height:${height}px"><svg viewBox="0 0 100 ${height}" preserveAspectRatio="none">${paths.join('')}</svg>
      <div class="rootwork"><b>${esc(workName(w.title))}</b><small>${papers.length} 篇引用</small></div>${nodes.join('')}</div>`
    function inspect(i){
      net.querySelectorAll('[data-node]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.node===i))
      net.querySelectorAll('[data-edge]').forEach(b=>b.classList.toggle('lit',+b.dataset.edge===i))
      const p=papers[i],e=p.rows[0],q=quotes(e)[0]
      chooseEvidence(e)
      info.innerHTML=`<small>引用工作　/　${esc(e.citing.year)}</small><h2>${esc(p.name)}</h2>
        ${distinct(p.rows.flatMap(r=>shownLabels(r))).map(chip).join('')}${p.rows.map(pendingInfo).join('')}
        ${scholars(e).map(s=>entry('<b>'+esc(s.name)+'</b><br>'+esc(s.distinctions?.[0]?.title||s.affiliations?.[0]||''))).join('')}
        ${q?'<blockquote>'+esc(q[1].slice(0,450))+'</blockquote><small>原文第 '+q[0]+' 页</small>':''}
        ${actions(e)}<div>${p.rows.map(r=>button(r.evidence_id,'查看引用证据 ↗')).join(' ')}</div>`
    }
    net.onclick=e=>{if(e.target.dataset.node!=null)inspect(+e.target.dataset.node)}
    inspect(Math.max(0,papers.findIndex(p=>p.rows.some(e=>e.evidence_id===focusEvidence))))
  }
  $('graph-works').onclick=e=>{if(e.target.dataset.work!=null){index=+e.target.dataset.work;draw()}}
  $('graph-layers').onclick=e=>{if(e.target.dataset.layer){layer=e.target.dataset.layer;draw()}}
  draw()
}
async function eco(){
  const root=$('view'), current=run
  const result=data.ecosystem_impact
  if(data.frozen&&!result){
    root.innerHTML=title('开源与产业','本轮仅调查论文引用，未运行生态分析。可切换至包含生态结果的运行记录。')
    return
  }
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
    const {renderEcosystemPanel}=await import('/ecosystem-panel.js?v=hosted-api-copy')
    if(page==='eco'&&run===current)renderEcosystemPanel(root,result,options)
  } catch(error) {
    if(page!=='eco'||run!==current)return
    root.innerHTML='<p role="alert">生态影响面板加载失败。请刷新页面重试。</p>'
    console.error(error)
  }
}
function evaluation(){
  if(data.benchmark)return benchmarkView()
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
      launchedRun=x.run;sessionStorage.setItem('created:'+x.run,'1')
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
