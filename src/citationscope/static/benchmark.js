// Frozen aggregate scores and the live links into the main investigation.
function benchmarkView(){
  const b=data.benchmark, by=Object.fromEntries(b.metrics.map(r=>[r.arm,r]))
  const main=by['98full'], full=by['98paired']
  const names={'98full':'ScholarLens V9.8',full:'V9.7 重评','98direct':'Direct LLM · 工具版',react:'ReAct',planner:'Planner',
    '98paired':'完整系统','98observation':'去专业观察','98planning':'去自主规划','98grounding':'去证据绑定与反馈'}
  const systems=['98full','full','98direct','react','planner']
  const paired=['98paired','98observation','98planning','98grounding']
  const pct=v=>Number(v).toFixed(2)+'%'
  const label=r=>r.arm==='98full'||r.arm==='98paired'?tag(names[r.arm]):names[r.arm]
  const scores=ids=>table(['配置','全文','高价值','银标命中','意图 F1','集合全对率','事实忠实度','严格通过'],ids.map(id=>{
    const r=by[id]
    return [label(r),r.pdf+'/'+r.N,'<b>'+r.H+'</b>',r.hit+'/'+r.refH,pct(r.F1),pct(r.accuracy),pct(r.faith_rate),r.strict+'/'+r.facts]
  }))
  const notes='<p class="sub">银标命中按论文计算，至少一类高价值意图与自动参考标签一致。F1 为多标签微平均，集合全对率要求整篇意图完全一致。两者仅统计有银标的论文。事实忠实度要求原文可回查、语义支持且归属正确，严格通过还要求意图正确。</p>'
  const history=b.retention, verified=id=>history.filter(r=>r[id]==='verified').length
  const state={verified:'核验通过',absent:'未入池',rejected:'未通过','no high claim':'未提出高价值主张'}
  const tabs=['端到端对比','主实验明细','架构消融']
  $('view').innerHTML=title('实验评测','V9.8 · deepseek-v4.1-flash-1017 · 同模型独立自动评测，尚未人工标注')+
    '<div class="seg" id="studyTabs">'+tabs.map((s,i)=>'<button data-study="'+i+'">'+s+'</button>').join('')+'</div><br><div id="studyPanel"></div>'
  function draw(i){
    const url=new URL(location.href)
    url.searchParams.set('study',['comparison','main','ablation'][i])
    window.history.replaceState(null,'',url)
    $('studyTabs').querySelectorAll('button').forEach((el,k)=>el.setAttribute('aria-pressed',i===k))
    const panel=$('studyPanel')
    if(i===0)panel.innerHTML=metrics([['主实验高价值论文',main.H],['意图 F1',pct(main.F1)],['事实忠实度',pct(main.faith_rate)],['历史保留',verified('98full')+' / '+history.length]])+
      card('<h2>从学者信息到引用证据</h2><p>各系统从同一学者和三个方向独立选作，每个方向调查 20 篇。候选池不同，银标命中不代表全库召回率。</p>'+scores(systems)+notes)+
      card('<h2>各系统选出的代表作</h2>'+table(['系统',...data.coverage.per_work.map(w=>esc(w.direction)),'有效银标'],systems.map(id=>[label(by[id]),...b.targets[id].map(t=>esc(workName(t))),by[id].eligible]))+
      '<p>Direct LLM 通过通用检索与 PDF 工具自行选择论文和阅读动作，上游分阶段调度。未预置完整材料。ReAct、Planner 和 V9.7 复用原始记录并统一重评。</p>')
    if(i===1)panel.innerHTML=metrics([['获取全文',main.pdf],['核实引用用途',data.coverage.status.VERIFIED],['A 类论文',main.A],['调查轮次',main.rounds]])+
      card('<div class="row"><h2>按代表作核查</h2>'+goto('evidence','浏览证据')+'</div>'+table(['代表作','全文','高价值（含 A）','A 类','银标命中','意图 F1','忠实度','调查轮次'],b.works.filter(r=>r.arm==='98full').map(r=>{
        const w=data.coverage.per_work.find(w=>w.key===r.direction)
        return [esc(workName(w.title)),r.pdf,r.H,r.A,r.hit+'/'+r.refH,pct(r.F1),pct(r.faith_rate),r.rounds]
      }))+'<p>高价值要求明确正面评价、方法采用或实质扩展通过复核。A 类另有已核验学者身份，作者独立性单独判断。</p>'+goto('rank','筛选过程')+'　'+goto('replay','调查回放'))+
      card('<h2>V8.9 历史高价值保留</h2>'+['full','98full'].map(id=>bar(names[id]+' · 入池 '+history.filter(r=>r[id]!=='absent').length+' 篇，最终保留',verified(id),history.length)).join('')+
        table(['代表作','引用论文','V9.7','V9.8'],history.map(r=>{
          const e=data.evidence.find(e=>e.citing.title===r.title)
          return [esc(workName(r.target)),e?button(e.evidence_id,r.title):esc(r.title),state[r.full],tag(state[r['98full']],r['98full']!=='verified')]
        })))
    if(i===2)panel.innerHTML=card('<h2>固定材料配对实验</h2><p>各组共享 V9.6 冻结的 '+full.N+' 篇 PDF，逐项移除一个模块。此处完整系统使用固定候选，与端到端主实验分开统计。</p>'+scores(paired)+notes)+
      card('<h2>移除模块后的变化</h2>'+table(['配置','替代方式','高价值变化','F1 变化','忠实度变化','阅读动作','回查成功'],paired.slice(1).map((id,j)=>{
        const r=by[id],diff=k=>((r[k]-full[k])>0?'+':'')+(r[k]-full[k]).toFixed(2)+' pp'
        return [label(r),['普通 PDF 搜索与翻页','固定阅读顺序与停止条件','仅提交页码与原文'][j],r.H-full.H,diff('F1'),diff('faith_rate'),r.reads,r.bound+'/'+r.facts]
      }))+'<p>变化以完整系统为基准，pp 表示百分点。完整系统有 '+full.reads+' 次阅读动作。去掉绑定与反馈后意图 F1 略升，忠实度下降。单次配对无法证明统计显著性。</p>')
    if(i!==1)panel.insertAdjacentHTML('beforeend',card('<details><summary>实际调用量与回查统计</summary>'+table(['系统','模型请求','Tokens','原文回查','忠实事实'],b.usage.filter(u=>(i===0?systems:paired).includes(u.group)).map(u=>{
      const r=by[u.group]
      return [label(r),u.requests,count(+u.tokens),r.bound+'/'+r.facts,r.faith+'/'+r.facts]
    }))+'<p>按最终保留事实统计，通用基线已过滤不符合原文要求的提交。V9.7 重评未重新调用调查模型。</p></details>'))
  }
  $('studyTabs').onclick=e=>{if(e.target.dataset.study!=null)draw(+e.target.dataset.study)}
  draw(Math.max(0,['comparison','main','ablation'].indexOf(new URLSearchParams(location.search).get('study'))))
}


