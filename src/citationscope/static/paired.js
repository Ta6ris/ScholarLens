// Fixed archive, independent of the console's live run selector.
async function paired(){
  const view=$('view')
  view.innerHTML='<p role="status">正在读取冻结的配对结果…</p>'
  let rows
  try { rows=await api('paired') }
  catch(error){if(page==='paired')view.textContent=error.message;return}
  if(page!=='paired')return
  const changed=r=>r.B==='True'&&r.old_B!=='True'
  const grade=(a,b)=>a==='True'?'A':b==='True'?'B':'—'
  const status=s=>({FINISHED:'完整',PARTIAL:'部分',LIMIT_REACHED:'达上限',REJECTED:'拒绝'})[s]||s
  const labels={METHOD_EXTENSION:'方法扩展',METHOD_ADOPTION:'方法采用',POSITIVE_EVALUATION:'正向评价',DATASET_REUSE:'数据复用',BACKGROUND_MENTION:'背景提及',BENCHMARK_COMPARISON:'基准比较',BASELINE_RETRAINING:'基线重训',ACTUAL_USE:'实际使用',PROTOCOL_REUSE:'协议复用'}
  const notice=r=>r.note?'复核有争议':changed(r)?'新增':r.old_B==='True'&&r.B!=='True'?'丢失':''
  view.innerHTML=title('V8.7 配对实验','Kai Yu · V8.6 → V8.7 · 同一批 40 篇 PDF · deepseek-v4.1-flash-1017')+
    metrics([['自动判定 B 类（含 A）','11 → 14'],['历史 B 类保留','11 / 11'],['原正向类型保留','13 / 16'],['完整收尾','16 → 17']])+
    card('<h2>两篇代表作的变化</h2>'+table(['代表作','B 类','其中 A 类','非背景事实篇数','完整收尾','决策轮数'],[
      ['F5-TTS','11 → 13','1 → 1','16 → 19','3 → 3','116 → 121'],
      ['META-GUI','0 → 1','0 → 0','3 → 5','13 → 14','61 → 57']])+
    '<p>新增 3 篇中，2 篇有明确评价依据。Semantic-VAE 采用的是训练设置，方法采用判定存疑。两版均无已确认独立的 B 类。</p><small>按旧收尾规则重算新轨迹，19 篇可完整结束。新规则允许 3 篇撤回主张，另有 5 篇因明确缺口转为部分完成。</small>')+
    '<h2>逐篇复核</h2><div class="tools"><select id="pairWork" aria-label="代表作">'+opt('','全部代表作')+opt('F5-TTS','F5-TTS')+opt('META-GUI','META-GUI')+'</select><select id="pairGroup" aria-label="结果筛选">'+opt('','全部结果')+opt('added','新增 B 类')+opt('B','全部 B 类')+opt('A','A 类')+opt('unfinished','未完整收尾')+'</select><input id="pairSearch" placeholder="论文标题或编号" aria-label="查找论文"><small id="pairTotal"></small></div><div id="pairs"></div>'
  function draw(){
    const group=$('pairGroup').value, word=$('pairSearch').value.trim().toLowerCase()
    const subset=rows.filter(r=>(!$('pairWork').value||r.target===$('pairWork').value)&&
      (!group||(group==='added'?changed(r):group==='unfinished'?r.stop!=='FINISHED':r[group]==='True'))&&
      (r.title+' '+r.id).toLowerCase().includes(word))
    $('pairTotal').textContent=subset.length+' 篇'
    $('pairs').innerHTML=subset.length?table(['代表作','论文 · 点击查看两版原文和轨迹','类别','收尾','轮数'],subset.map(r=>[
      esc(r.target)+' #'+esc(r.rank),'<button class="link" data-pair="'+rows.indexOf(r)+'">'+esc(r.title)+'</button> '+(notice(r)?tag(notice(r)):''),grade(r.old_A,r.old_B)+' → '+grade(r.A,r.B),esc(status(r.old_stop)+' → '+status(r.stop)),esc(r.old_steps+' → '+r.steps)])):'没有符合条件的论文'
  }
  $('pairSearch').oninput=$('pairWork').onchange=$('pairGroup').onchange=draw
  draw()
  $('pairs').onclick=async e=>{
    const b=e.target.closest('[data-pair]')
    if(!b)return
    const i=b.dataset.pair,r=rows[i]
    const dialog=document.querySelector('dialog')
    $('detail').textContent='正在读取证据…'
    dialog.showModal()
    dialog.scrollTop=0
    try {
      const details=await api('paired/'+i)
      if(!dialog.open||page!=='paired')return
      $('detail').innerHTML=title(r.title,r.target+' · '+r.id+' · '+r.independence)+
        (notice(r)==='复核有争议'?card('复核提示 · '+esc(r.note)):'')+
        '<div class="dual">'+details.map((d,j)=>card('<h2>V8.'+(6+j)+' · '+esc(status(d.stop))+'</h2>'+
          (d.claims.map(c=>entry(tag(labels[c.kind]||c.kind)+' '+link(r.pdf.split('#')[0]+'#page='+c.page,'第 '+c.page+' 页')+'<p>'+esc(c.statement)+'</p><blockquote>'+esc(c.proof)+'</blockquote>')).join('')||'<p>没有通过校验的事实。</p>')+
          '<h3>调查轨迹 · '+d.steps.length+' 轮</h3>'+d.steps.map((s,n)=>'<details class="entry"><summary>第 '+(n+1)+' 轮 · '+esc(s.where||s.action)+' · 新增 '+(s.new||[]).length+'</summary><p>'+esc(s.question)+'</p>'+esc((s.errors||[]).join(' · '))+Object.values(s.resolved||{}).map(x=>'<p>'+esc(x.decision)+' · '+esc(x.reason||x.index)+'</p>').join('')+'</details>').join(''))).join('')+'</div>'
    }catch(error){$('detail').textContent=error.message}
  }
}
