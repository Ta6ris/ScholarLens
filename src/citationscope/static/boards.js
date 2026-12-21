// Shared selection across the overview, graphs, reader and trace replay.
let focusWork=0, focusEvidence='', graphMode='papers', timer
const names={METHOD_ADOPTION:'方法采用',METHOD_EXTENSION:'方法扩展',POSITIVE_EVALUATION:'明确正面评价',
  BACKGROUND_MENTION:'背景引用',BENCHMARK_COMPARISON:'基线比较',ACTUAL_USE:'实际使用',
  DATASET_REUSE:'数据集复用',PROTOCOL_REUSE:'方案复用',MODEL_REUSE:'模型复用',CODE_REUSE:'代码复用',
  BASELINE_RETRAINING:'基线重训',COMPONENT_REUSE:'组件复用'}
const colors=['#147e70','#426ac0','#9660b9','#bd7728']
const distinct=arr=>[...new Set(arr)]
const traceFor=e=>data.research_traces?.find(t=>t.evidence_id===e.evidence_id)
const chooseEvidence=e=>{
  focusEvidence=e.evidence_id
  focusWork=Math.max(0,works().findIndex(w=>w.title===e.target.title))
}
const replayBtn=e=>traceFor(e)?.steps?.length&&data.frozen?`<button class="link" data-replay="${esc(e.evidence_id)}">▶ 调查回放</button>`:''
const sourceBtn=(e,i=0)=>`<button class="link" data-source="${esc(e.evidence_id)}" data-quote="${i}">原文定位 ↗</button>`
const actions=(e,i=0)=>`<div class="actions">${sourceBtn(e,i)}${replayBtn(e)}</div>`
const tabs=()=>`<div class="seg board-tabs">${[['papers','论文关系'],['bridges','跨代表作联系'],['people','知名学者网络'],['flow','贡献传播']].map(([id,title])=>`<button data-board="${id}" aria-pressed="${graphMode===id}">${title}</button>`).join('')}</div>`
document.addEventListener('click',event=>{
  const b=event.target.closest('button')
  if(!b)return
  const {source,replay,quote,board}=b.dataset
  if(board){
    graphMode=board
    show('graph')
    return
  }
  if(!source&&!replay)return
  const e=data.evidence.find(r=>r.evidence_id===(source||replay))
  if(!e)return
  chooseEvidence(e)
  clearInterval(timer)
  const dialog=document.querySelector('dialog')
  if(replay){
    dialog.close()
    show('replay')
    return
  }
  $('detail').innerHTML=`<h2>${esc(workName(e.target.title))} · 原文证据</h2><div class="reader modalReader"><div id="paper"></div></div>${replayBtn(e)}`
  dialog.showModal()
  paperView($('paper'),e,quotes(e),+quote)
  dialog.scrollTop=0
})

const dimensions=['高价值论文','明确正面评价','方法采用','方法扩展','基线比较','数据集复用','背景引用','知名学者']
const matchesDimension=(e,k)=>k===0?high(e.evidence_id).length:k===7?scholars(e).length:citationLabels(e).includes(dimensions[k])
function matrix(){
  const heads=dimensions.map(x=>`<small>${x.replace('明确','')}</small>`).join('')
  const rows=works().map((w,i)=>{
    const papers=forWork(w)
    return `<b>${esc(workName(w.title))}</b>`+dimensions.map((title,j)=>{
      const matched=papers.filter(e=>matchesDimension(e,j))
      const n=j===7?distinct(matched.flatMap(e=>scholars(e).map(p=>p.person_id))).length:matched.length
      return `<button data-cell="${i}-${j}" title="${esc(workName(w.title))} · ${title} · ${n}${j===7?' 人':' 篇'}" style="color:${n&&n/papers.length>=.32?'#fff':'#123b3e'};--heat:${Math.round(10+85*Math.sqrt(n/Math.max(papers.length,n,1)))}%" ${n?'':'disabled'}>${n}</button>`
    }).join('')
  }).join('')
  return card(`<div class="row"><h2>代表作影响力对比</h2><button class="link" data-board="people">知名学者网络 →</button></div>
    <div class="scroller"><div class="heat"><span></span>${heads}${rows}</div></div>
    <small>点击数字查看对应证据。按论文计数，用途可重叠，末列按学者去重。</small>`)
}

function replay(){
  clearInterval(timer)
  const choices=works().map(w=>forWork(w).filter(e=>traceFor(e)?.steps?.length))
  const all=choices.flat()
  if(!data.frozen||!all.length){
    $('view').innerHTML=title('调查回放','当前记录未包含逐步调查日志，请选择 v98-full。')
    return
  }
  if(!all.some(e=>traceFor(e).spans)){
    $('view').innerHTML=title('调查回放','本地服务尚未加载片段索引，请重启控制台服务。')
    return
  }
  const steps=all.reduce((n,e)=>n+traceFor(e).steps.length,0)
  $('view').innerHTML=title('Agent 调查回放',`历史记录 · ${all.length} 篇论文 · ${steps} 个步骤 · 按归档顺序播放`)+
    `<div class="row pickrow"><div class="seg" id="traceWorks">${workTabs()}</div><select id="tracePaper" aria-label="引用论文"></select></div>
    <div class="replayGrid"><section class="card traceSide"><div id="traceInfo"></div>
      <div class="player"><button id="prev" aria-label="上一步">‹</button><button id="play" class="primary">▶ 播放</button><button id="next" aria-label="下一步">›</button><input type="range" id="seek" min="0" aria-label="回放进度"><b id="counter"></b></div>
      <div id="timeline"></div><div id="state"></div></section><section id="paper"></section></div>`
  let e,t,i=0,playing=false
  const labels={page:'阅读页面',search:'全文检索',anchor:'定位引用',read_context:'补读上下文',read_section:'阅读章节',read_page:'阅读页面',search_document:'全文检索',finish:'提交结论',review:'复核证据',redisplay:'重新查看'}
  const endings={complete:'完成',incomplete:'未完成',FINISHED:'正常结束',PARTIAL:'部分完成',LIMIT_REACHED:'达到上限',REJECTED:'未通过'}
  function stop(){clearInterval(timer);playing=false;$('play').textContent='▶ 播放'}
  function stepName(s){const k=(s.where||s.action).split(':')[0];return labels[k]||k}
  function draw(){
    const s=t.steps[i],last=i===t.steps.length-1
    if(last)stop()
    $('seek').value=i
    $('traceInfo').parentElement.scrollTop=0
    $('counter').textContent=(i+1)+' / '+t.steps.length
    $('prev').disabled=!i
    $('next').disabled=last
    $('timeline').innerHTML=t.steps.map((v,j)=>`<button data-step="${j}" aria-pressed="${i===j}">${j+1} · ${esc(stepName(v))}</button>`).join('')
    const current=$('timeline').querySelector('[aria-pressed=true]')
    $('timeline').scrollLeft=current.offsetLeft-15
    const receipt=s.receipt||[]
    const refs=distinct([...(s.added||[]),...receipt.map(r=>r.source),...(s.visible||[])]).filter(id=>t.spans?.[id]?.page&&t.spans[id].text)
    const items=refs.map(id=>[t.spans[id].page,t.spans[id].text,id])
    const facts=(data.impact_claims||[]).filter(q=>q.evidence_id===e.evidence_id&&(s.saved_after||s.after||[]).includes(q.claim_id))
    const saved=receipt.map(r=>`<div class="receipt">${chip(names[r.kind]||r.kind)}<span>${esc(({saved:'已保存',rejected:'未通过',revised:'已修订'})[r.status]||r.status)}</span>${refs.includes(r.source)?`<button class="link" data-ref="${refs.indexOf(r.source)}">${esc(r.source)} ↗</button>`:''}</div>`).join('')
    $('state').innerHTML=`<div class="row"><h2>${stepName(s)}</h2>${tag(last?endings[t.stop]||t.stop:'新增片段 '+(s.added||[]).length,true)}</div>
      <small>${esc(s.where||s.action)} · ${s.added?.length?'右侧优先展示新读片段':'右侧展示本步可见片段'}</small><p class="reason">${esc(s.question||'本步没有记录调查问题。')}</p>
      <div class="row"><b>本步校验</b><small>累计保存 ${(s.saved_after||s.after||[]).length} 条</small></div>
      ${saved||'<small>本步未提交事实</small>'}
      ${s.errors?.length?'<details><summary>校验反馈 · '+s.errors.length+'</summary>'+esc(s.errors.join(' · '))+'</details>':''}
      ${facts.length?'<details><summary>截至本步仍在最终记录中的事实</summary>'+facts.map(q=>entry(chip(names[q.kind]||q.kind)+esc(q.statement))).join('')+'</details>':''}
      <div class="actions">${button(e.evidence_id,'最终调查结果 ↗')}<button class="link" data-board="papers">论文关系 →</button></div>`
    if(data.benchmark){
      $('state').innerHTML='<div class="row"><h2>'+esc(stepName(s))+'</h2>'+tag(last?endings[t.stop]||t.stop:'本轮可见 '+refs.length+' 个片段',true)+'</div>'+
        (s.arg?entry('工具参数 · '+esc(s.arg)):'')+'<p class="reason">'+esc(s.question||'')+'</p>'+
        (['page','search'].includes(s.action)?entry('新增片段 · '+esc(s.gained)):'')+
        (s.errors.length?entry('校验反馈 · '+esc(s.errors.join(' · '))):'')+
        (last?entry('最终提交 '+t.submitted+' 条事实，复核通过 '+t.accepted+' 条'):'')+
        '<div class="actions">'+button(e.evidence_id,'最终调查结果 ↗')+'</div>'
    }
    if(items.length)paperView($('paper'),e,items)
    else $('paper').innerHTML='<p>本步未保存可定位的阅读片段。</p>'
    $('state').onclick=event=>{
      const n=event.target.dataset.ref
      if(n!=null){stop();paperView($('paper'),e,items,+n)}
    }
  }
  function select(row){
    stop();e=row;chooseEvidence(e);t=traceFor(e);i=0
    $('traceInfo').innerHTML='<small>'+esc(workName(e.target.title))+'　/　'+esc(e.citing.year)+'</small><h2>'+esc(e.citing.title)+'</h2>'
    $('seek').max=t.steps.length-1
    $('play').disabled=t.steps.length===1
    draw()
  }
  function work(n){
    const list=choices[n]
    $('traceWorks').querySelectorAll('button').forEach((b,j)=>{b.disabled=!choices[j].length;b.setAttribute('aria-pressed',j===n)})
    $('tracePaper').innerHTML=list.map(r=>opt(r.evidence_id,r.citing.title)).join('')
    const initial=list.find(r=>r.evidence_id===focusEvidence)||list[0]
    $('tracePaper').value=initial.evidence_id
    select(initial)
  }
  $('traceWorks').onclick=ev=>{if(ev.target.dataset.work!=null)work(+ev.target.dataset.work)}
  $('tracePaper').onchange=ev=>select(all.find(r=>r.evidence_id===ev.target.value))
  function seek(n){stop();i=n;draw()}
  $('seek').oninput=ev=>seek(+ev.target.value)
  $('prev').onclick=()=>seek(i-1)
  $('next').onclick=()=>seek(i+1)
  $('timeline').onclick=ev=>{if(ev.target.dataset.step!=null)seek(+ev.target.dataset.step)}
  $('play').onclick=()=>{
    if(playing){stop();return}
    if(i===t.steps.length-1)seek(0)
    playing=true;$('play').textContent='Ⅱ 暂停'
    timer=setInterval(()=>{i++;draw()},3500)
  }
  work(choices[focusWork]?.length?focusWork:choices.findIndex(a=>a.length))
}

function graph(){
  if(!data.frozen)graphMode='papers'
  if(graphMode==='bridges')return bridgeGraph()
  if(graphMode==='papers')return paperGraph()
  const people=graphMode==='people'
  $('view').innerHTML=title('影响力图谱',people?'连线表示学者参与了引用论文，评价归属作者团队。':'技术主题按原文人工归纳。每条流带代表一篇引用工作的一种已确认用途。')+
    tabs()+'<div id="pendingPeople"></div><div id="relationTop" class="row"></div><div class="atlas"><section class="card chart" id="relations"></section><section class="card" id="inspector"></section></div>'
  if(people)peopleGraph()
  else flowGraph()
}
const curve=(a,b,c,d)=>`M${a} ${b} C${(a+c)/2} ${b},${(a+c)/2} ${d},${c} ${d}`
const labelNode=(x,y,text,attr,color,width)=>`<button class="node" ${attr} style="left:${x}%;top:${y}px;width:${width}%;--tone:${color}" title="${esc(text)}">${esc(text)}</button>`
function peopleGraph(){
  const leads=data.evidence.filter(e=>e.pending?.length)
  if(leads.length)$('pendingPeople').innerHTML='<details><summary>待核验学者线索 · '+leads.flatMap(e=>e.pending).length+' 条（未计入图谱）</summary>'+leads.map(e=>pendingInfo(e)+button(e.evidence_id,e.citing.title)).join('')+'</details>'
  const byPerson=new Map(),edges=[]
  works().forEach((w,i)=>forWork(w).forEach(e=>scholars(e).forEach(p=>{
    const id=p.person_id
    if(!id||edges.some(x=>x.id===id&&x.e===e))return
    if(!byPerson.has(id))byPerson.set(id,{p,edges:[]})
    const edge={id,i,e,p}
    edges.push(edge);byPerson.get(id).edges.push(edge)
  })))
  const people=[...byPerson.values()]
  if(!people.length){$('relations').textContent='当前没有已核验学者。';return}
  const height=Math.max(330,people.length*48+16)
  const y=i=>height*(i+.5)/works().length
  const theme=i=>colors[i%colors.length]
  const chart=$('relations')
  $('relationTop').innerHTML=`<b>${people.length} 位学者　·　${edges.length} 条署名关系</b><small>点击左侧作品筛选，右侧数字为关联论文数</small>`
  const paths=people.flatMap(({edges},j)=>distinct(edges.map(x=>x.i)).map(i=>
    `<path data-pair="${i}-${j}" d="${curve(23,y(i),58,32+j*48)}" stroke="${theme(i)}" stroke-width="${edges.filter(x=>x.i===i).length*3}"/>`))
  chart.innerHTML=`<div class="web" style="height:${height}px"><svg viewBox="0 0 100 ${height}" preserveAspectRatio="none">${paths.join('')}</svg>
    ${works().map((w,i)=>labelNode(0,y(i),workName(w.title),'data-origin="'+i+'"',theme(i),24)).join('')}
    ${people.map(({p,edges},j)=>labelNode(57,32+j*48,p.name+' · '+edges.length,'data-person="'+j+'"','#146c63',43)).join('')}</div>`
  function inspect(j){
    const {p,edges}=people[j]
    $('inspector').scrollTop=0
    chart.querySelectorAll('[data-pair]').forEach(el=>el.classList.toggle('lit',el.dataset.pair.endsWith('-'+j)))
    chart.querySelectorAll('[data-person]').forEach((b,k)=>b.setAttribute('aria-pressed',k===j))
    chart.querySelectorAll('[data-origin]').forEach((b,k)=>b.setAttribute('aria-pressed',edges.some(x=>x.i===k)))
    $('inspector').innerHTML=`<small>已核验学者 · ${distinct(edges.map(x=>x.i)).length} 篇代表作</small><h2>${esc(p.name)}</h2>
      <p>${esc(p.affiliations?.join(' · ')||'')}</p>
      ${(p.distinctions||[]).map(a=>link(a.source,a.title)).join(' · ')}
      ${edges.map(({e,i})=>entry('<b>'+esc(workName(works()[i].title))+'</b><p>'+esc(e.citing.title)+'</p>'+citationLabels(e).map(chip).join('')+actions(e))).join('')}`
  }
  chart.onclick=ev=>{
    const {person,origin}=ev.target.dataset
    if(person!=null)inspect(+person)
    if(origin!=null){
      focusWork=+origin
      const j=people.findIndex(p=>p.edges.some(x=>x.i===focusWork))
      chart.querySelectorAll('[data-person]').forEach((b,k)=>b.classList.toggle('dimmed',!people[k].edges.some(x=>x.i===focusWork)))
      if(j>=0)inspect(j)
    }
    if(person!=null)chart.querySelectorAll('.dimmed').forEach(b=>b.classList.remove('dimmed'))
  }
  const initial=people.findIndex(p=>p.edges.some(x=>x.e.evidence_id===focusEvidence))
  const shared=people.findIndex(p=>distinct(p.edges.map(x=>x.i)).length>1)
  inspect(shared>=0?shared:Math.max(0,initial))
}

function flowGraph(){
  const top=$('relationTop'),chart=$('relations'),panel=$('inspector')
  function redraw(i){
    focusWork=i
    const flows=[]
    for(const e of forWork(works()[i])){
      for(const h of high(e.evidence_id)){
        for(const type of h.impact_types||[]){
          if(flows.some(f=>f.e===e&&f.type===type))continue
          flows.push({e,h,type,keys:['其他贡献',names[type]||type,e.citing.title]})
        }
      }
    }
    top.innerHTML='<div class="seg">'+workTabs()+'</div><small>'+distinct(flows.map(f=>f.e)).length+' 篇论文 · '+flows.length+' 条传播关系</small>'
    top.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',i===j))
    panel.innerHTML=''
    if(!flows.length){chart.textContent='暂无已确认贡献关系。';return}
    flows.sort((a,b)=>a.keys[1].localeCompare(b.keys[1]))
    const height=Math.max(310,distinct(flows.map(f=>f.keys[2])).length*49)
    const unit=Math.min(14,160/flows.length)
    const nodes=[],xs=[0,38,72],widths=[24,21,28]
    for(let col=0;col<3;col++){
      const keys=distinct(flows.map(f=>f.keys[col]))
      const gap=(height-unit*flows.length)/keys.length
      let pos=gap/2
      for(const key of keys){
        const group=flows.filter(f=>f.keys[col]===key)
        const center=pos+unit*group.length/2
        const text=col===2?key.split(':')[0]:key+' · '+group.length
        nodes.push(labelNode(xs[col],center,text,'data-group="'+col+'" data-index="'+flows.indexOf(group[0])+'"',col===1?paint(key):'#355971',widths[col]))
        if(col===2)nodes[nodes.length-1]=nodes.at(-1).replace('title="'+esc(text)+'"','title="'+esc(key)+'"')
        for(const f of group){f[col]=pos+unit/2;pos+=unit}
        pos+=gap
      }
    }
    chart.innerHTML='<div class="flowheads"><b>原始贡献</b><b>引用用途</b><b>后续工作</b></div>'+
      `<div class="web" style="height:${height}px"><svg viewBox="0 0 100 ${height}" preserveAspectRatio="none">${flows.map((f,j)=>
        `<path data-path="${j}" stroke="${paint(f.keys[1])}" stroke-width="${unit}" d="${curve(23,f[0],39,f[1])} ${curve(58,f[1],73,f[2])}"><title>${esc(f.keys.join(' → '))}</title></path>`).join('')}</svg>${nodes.join('')}</div>`
    function select(j,col=-1){
      const selected=flows.filter(f=>col<0?f===flows[j]:f.keys[col]===flows[j].keys[col])
      chart.querySelectorAll('[data-path]').forEach((el,k)=>el.classList.toggle('lit',selected.includes(flows[k])))
      chart.querySelectorAll('[data-group]').forEach(b=>{
        const k=b.dataset.group
        b.setAttribute('aria-pressed',selected.some(f=>f.keys[k]===flows[b.dataset.index].keys[k]))
      })
      chooseEvidence(selected[0].e)
      panel.innerHTML='<small>已选关系 · '+selected.length+'</small>'+selected.map(({e,h,keys})=>{
        const n=quotes(e).findIndex(([p,q])=>p===h.page&&q===h.evidence_span)
        return entry(chip(keys[1])+'<b>'+esc(keys[0])+'</b><h2>'+esc(e.citing.title)+'</h2><blockquote>'+esc(h.evidence_span)+'</blockquote><small>第 '+h.page+' 页</small>'+actions(e,n))
      }).join('')
      panel.scrollTop=0
    }
    chart.onclick=ev=>{
      const {path,group,index}=ev.target.dataset
      if(path!=null)select(+path)
      if(group!=null)select(+index,+group)
    }
    select(Math.max(0,flows.findIndex(f=>f.e.evidence_id===focusEvidence)))
  }
  top.onclick=ev=>{if(ev.target.dataset.work!=null)redraw(+ev.target.dataset.work)}
  redraw(focusWork)
}

// Join citing papers on a shared OpenAlex author, never on a display name.
function bridgeGraph(){
  const groups=works().map(forWork),paths=[],seen=new Set()
  const authors=p=>p.authors||[]
  for(const [i,left] of groups.entries()){
    for(const right of groups.slice(i+1)){
      for(const a of left)for(const b of right){
        if(a.citing.title===b.citing.title||['doi','arxiv_id','openalex_id'].some(k=>a.citing[k]&&a.citing[k]===b.citing[k]))continue
        for(const person of authors(a.citing)){
          const id=person.openalex_id
          if(!id||!authors(b.citing).some(p=>p.openalex_id===id))continue
          const key=[a.evidence_id,id,b.evidence_id].join('|')
          if(seen.has(key))continue
          seen.add(key)
          const both=[a,b].every(e=>authors(e.target).some(p=>p.openalex_id===id))
          paths.push({a,b,person,id,both})
        }
      }
    }
  }
  const short=e=>e.citing.title.split(':')[0].split(/\s+to\s+/i)[0]
  const node=(text,kind,side,full=text)=>`<button class="${kind}" data-side="${side}" title="${esc(full)}">${esc(text)}</button>`
  const edge=text=>`<small>${text}</small>`
  $('view').innerHTML=title('影响力图谱','跨代表作联系通过两篇后续论文的共同署名建立，不代表两篇代表作互相引用。')+tabs()+
    card(`<div class="row"><h2>跨代表作联系</h2><small>${data.evidence.length} 条引用记录　/　${paths.length} 条路径</small></div>
    <div id="bridges">${paths.map(({a,b,person},i)=>`<div class="bridge" data-route="${i}">
      ${node(workName(a.target.title),'origin','a')}${edge('被引用')}
      ${node(short(a),'paperNode','a',a.citing.title)}${edge('署名')}
      ${node(person.name,'personNode','center')}${edge('署名')}
      ${node(short(b),'paperNode','b',b.citing.title)}${edge('引用')}
      ${node(workName(b.target.title),'origin','b')}</div>`).join('')||'未找到具有相同 OpenAlex 作者 ID 的跨作品引用论文。'}</div>
      <small>点击作者对照两侧证据，点击论文直接定位原文。</small>`)+
    '<div id="bridgeDetails"></div>'
  if(!paths.length)return
  function inspect(index){
    const {a,b,id,person,both}=paths[index]
    const profile=scholars(a).find(p=>p.name===person.name&&scholars(b).some(q=>q.person_id===p.person_id))
    document.querySelectorAll('.bridge').forEach((row,j)=>{
      row.classList.toggle('chosen',index===j)
      row.querySelector('.personNode').setAttribute('aria-pressed',index===j)
    })
    const evidenceCard=e=>{
      const items=quotes(e)
      const n=Math.max(0,items.findIndex(([,q])=>q.length>50))
      const [p,q]=items[n]||[]
      const pos=authors(e.citing).findIndex(x=>x.openalex_id===id)+1
      return card(`<div class="row"><b>${esc(workName(e.target.title))}</b><small>${esc(e.citing.year)} · 第 ${pos} 作者</small></div>
        <h3>${button(e.evidence_id,e.citing.title)}</h3>
        <div>${shownLabels(e).map(chip).join('')}</div>
        ${q?'<blockquote>'+esc(q)+'</blockquote><small>原文第 '+esc(p)+' 页</small>':''}
        ${actions(e,n)}`)
    }
    $('bridgeDetails').innerHTML=`<div class="row bridgeBio"><div><b>${esc(person.name)}</b>　${tag(both?'两端代表作作者':'后续论文共同作者',!both)}
      ${profile?.distinctions?.map(d=>link(d.source,d.title)).join(' ')||''}</div>
      ${link(id,'OpenAlex · '+id.split('/').pop())}</div>
      <div class="dual">${evidenceCard(a)}${evidenceCard(b)}</div>`
  }
  $('bridges').onclick=ev=>{
    const row=ev.target.closest('[data-route]')
    if(!row)return
    const index=+row.dataset.route
    inspect(index)
    const side=ev.target.closest('button')?.dataset.side
    if(side==='a'||side==='b')$('bridgeDetails').querySelectorAll('[data-source]')[side==='a'?0:1].click()
  }
  inspect(Math.max(0,paths.findIndex(({a,b})=>[a,b].some(e=>e.evidence_id===focusEvidence))))
}
