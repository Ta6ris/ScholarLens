// Each experiment has its own candidate pool and column scales.
function benchmarkView(){
  const byArm=new Map(data.benchmark.metrics.map(row=>[row.arm,row]))
  const columns=['全文获取率','高价值引用数量','意图 F1','事实忠实度']
  const experiments=[
    ['主实验','各系统独立选作与检索，覆盖三个研究方向。',[
      ['98full','ScholerLens'],['98direct','Direct LLM','可调用检索与 PDF 阅读工具'],
      ['react','ReAct'],['planner','Planner']
    ]],
    ['消融实验','固定同一批全文，每组仅移除一个模块。',[
      ['98paired','ScholerLens'],
      ['98observation','w/o Observation','改用普通 PDF 搜索与翻页'],
      ['98planning','w/o Planning','采用固定阅读顺序与停止条件'],
      ['98grounding','w/o Grounding','移除证据绑定与校验反馈，仅提交页码和原文']
    ]]
  ]
  if(byArm.has('98memory'))experiments[1][2].push(['98memory','w/o Memory','只保留当前观察，不传历史、累计证据或已接受事实'])
  function panel([heading,note,arms]){
    const rows=arms.map(([id,name,hint])=>{
      const r=byArm.get(id)
      const rate=+r.N?Number((100*r.pdf/r.N).toFixed(2)):null
      return {name,hint,r,values:[rate,+r.H,+r.F1,+r.faith_rate]}
    })
    const scales=columns.map((_,i)=>{
      const values=rows.map(row=>row.values[i]).filter(Number.isFinite)
      return [Math.min(...values),Math.max(...values)]
    })
    const formatted=(value,i)=>!Number.isFinite(value)?'—':i===1?count(value):value.toFixed(2)+'%'
    const body=rows.map(({name,hint,r,values},j)=>{
      const cells=values.map((value,i)=>{
        const label=formatted(value,i)
        const tooltip=i===0?r.pdf+' / '+r.N+' 篇':i===3?r.faith+' / '+r.facts+' 条事实':columns[i]+' · '+label
        return `<td data-point="${j}-${i}" title="${esc(tooltip)}">${value===scales[i][1]?'<strong>'+label+'</strong>':label}</td>`
      }).join('')
      return `<tr><th scope="row" title="${esc(hint||name)}">${name}</th>${cells}</tr>`
    }).join('')
    const chart=rows.map(({name,values},j)=>{
      const tiles=values.map((value,i)=>{
        const [min,max]=scales[i]
        const strength=max===min?1:(value-min)/(max-min)
        const tip=esc(name+' · '+columns[i]+' · '+formatted(value,i))
        return `<span role="img" tabindex="0" aria-label="${tip}" title="${tip}" data-point="${j}-${i}"
          style="--level:${Number.isFinite(value)?8+strength*92:0}%"></span>`
      }).join('')
      return '<div>'+name+'</div>'+tiles
    }).join('')
    return card(`<div class="row"><h2>${heading}</h2><small>每组 ${count(+rows[0].r.N)} 篇</small></div>
      <p class="sub">${note}</p><div class="scorepair"><div class="scroller"><table class="scoremap" aria-label="${heading}">
      <thead><tr><th scope="col">方法</th>${columns.map(c=>'<th scope="col">'+c+'</th>').join('')}</tr></thead>
      <tbody>${body}</tbody></table></div>
      <figure class="scoreheat" aria-label="${heading}热力图">
        <figcaption>热力图</figcaption><small>全文</small><small>高价值</small><small>F1</small><small>忠实度</small>
        ${chart}
      </figure></div>`)
  }
  $('view').innerHTML=`<div class="row scoretop"><h1>实验评测</h1><small>各实验按列着色　低 <i></i> 高　<b>粗体为最高值</b></small></div>
    <div class="studies">${experiments.map(panel).join('')}</div>
    <p class="sub scorefoot">高价值引用按论文去重。意图 F1 为有银标论文的多标签微平均。事实忠实度要求原文可回查、语义支持且归属正确。评测由同一模型独立完成，未经人工标注。</p>`
  for(const pair of document.querySelectorAll('.scorepair')){
    function highlight(event){
      const point=event.target.dataset.point
      pair.querySelectorAll('[data-point]').forEach(el=>el.classList.toggle('matched',el.dataset.point===point))
    }
    for(const type of ['mouseover','focusin','mouseleave','focusout']){
      pair.addEventListener(type,type==='focusout'?()=>highlight({target:pair}):highlight)
    }
  }
}
