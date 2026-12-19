export const renderEcosystemPanel = (() => {
  const sources = {
    github_fork: 'GitHub Fork', github_issue: 'GitHub Issues',
    huggingface_model: 'Hugging Face', web_article: '技术博客与产业案例'
  }
  const scholarSources={github_project:'GitHub 项目',hf_project:'Hugging Face 模型',academic_group:'学术引用元数据',
    scholar_web:'公开网页'}
  const scholarCategories={open_source:'开源生态',academic:'学术社区',industry:'产业与技术社区'}
  const webSourceRelations={third_party:'第三方',uncertain:'来源不明确',first_party:'第一方'}
  const applicationEvidence={third_party_report:'第三方报道',company_disclosure:'招股材料转述',signed_agreement:'已签署合作文件'}
  const sourceLabel=key=>sources[key]||scholarSources[key]||'公开来源'
  const types = {
    PORT:'代码移植', EXTENSION:'代码功能扩展', OPTIMIZATION:'性能优化', REPRODUCTION:'技术方案复现', DIRECT_FORK:'仓库复制',
    REAL_WORLD_USAGE:'实际项目使用', THIRD_PARTY_INTEGRATION:'实际项目集成', TECHNICAL_EXTENSION:'技术功能扩展',
    DEVELOPMENT_DISCUSSION:'技术开发讨论', ORDINARY_BUG_REPORT:'普通问题报告', LOW_VALUE:'讨论线索',
    FINETUNE:'模型微调', QUANTIZATION:'模型量化', ADAPTER:'轻量模型适配', MODEL_MERGE:'模型融合', LANGUAGE_ADAPTATION:'模型语言适配',
    MODEL_DERIVATIVE:'模型衍生', TECHNICAL_TUTORIAL:'使用教程', THIRD_PARTY_REPRODUCTION:'技术方案复现',
    PUBLIC_HOSTED_API:'在线 API 服务', INDUSTRIAL_ADOPTION:'企业采用', PRODUCTION_DEPLOYMENT:'实际生产部署', MENTION_ONLY:'文章提及',
    UNKNOWN:'影响类型未明确', SCHOLAR_PROJECT:'学者公开成果', LAB_PROJECT:'团队公开成果',
    UNKNOWN_OWNERSHIP:'归属证据不足', THIRD_PARTY_ADOPTION:'第三方采用', PROJECT_EXTENSION:'外部项目扩展',
    TEAM_PLATFORM_ACTIVITY:'学者或团队账号活动',
    PROJECT_REPRODUCTION:'外部项目复现', SAME_PUBLISHER_MODEL:'同账号发布或归属待确认',
    RECURRING_AUTHOR:'持续引用的作者', RECURRING_TEAM:'持续引用的团队', CITING_AUTHOR:'引用作者',
    CITING_TEAM:'引用团队', CITING_INSTITUTION:'引用者所在机构', INDUSTRY_COLLABORATION:'企业合作',
    PRODUCT_INTEGRATION:'产品集成', TECHNICAL_COMMUNITY_USE:'第三方技术实践', TECHNICAL_COMMUNITY_INTEGRATION:'第三方技术集成',
    COMMUNITY_DISCUSSION:'实质技术讨论', PUBLIC_HOSTED_SERVICE:'公开在线服务'
  }
  const statuses = {verified:'已确认', candidate:'证据不足', rejected:'不构成有效影响', unknown:'状态未标注'}
  const compactStatus = {...statuses, rejected:'已排除'}
  const insufficientEvidence = '「证据不足」表示已发现相关线索，但现有公开材料尚不足以确认其与目标研究成果之间的实际关联，并不意味着该成果没有产生影响。'
  const confidenceLabels = {high:'高', medium:'中', low:'低', unknown:'未标注'}
  const stageLabels = {complete:'采集完成', partial:'部分来源受限或缺少公开证据', skipped:'采集已跳过', failed:'采集失败'}
  const industry = new Set(['INDUSTRIAL_ADOPTION','PRODUCTION_DEPLOYMENT'])
  const models = new Set(['FINETUNE','QUANTIZATION','ADAPTER','MODEL_MERGE','LANGUAGE_ADAPTATION','MODEL_DERIVATIVE','PORT'])
  const reuse = {
    github_fork: new Set(['PORT','EXTENSION','OPTIMIZATION']),
    github_issue: new Set(['REAL_WORLD_USAGE','THIRD_PARTY_INTEGRATION','TECHNICAL_EXTENSION']),
    web_article: new Set(['THIRD_PARTY_INTEGRATION'])
  }
  const impactPriority = {
    PRODUCTION_DEPLOYMENT:7, INDUSTRIAL_ADOPTION:6, REAL_WORLD_USAGE:6, THIRD_PARTY_INTEGRATION:5,
    PORT:5, EXTENSION:5, TECHNICAL_EXTENSION:5, OPTIMIZATION:5,
    LANGUAGE_ADAPTATION:4, FINETUNE:4, QUANTIZATION:4, ADAPTER:4, MODEL_MERGE:4, MODEL_DERIVATIVE:3,
    THIRD_PARTY_REPRODUCTION:3, REPRODUCTION:3, PUBLIC_HOSTED_API:2, TECHNICAL_TUTORIAL:2,
    DEVELOPMENT_DISCUSSION:1, DIRECT_FORK:0, SCHOLAR_PROJECT:4, LAB_PROJECT:4, THIRD_PARTY_ADOPTION:6,
    PROJECT_EXTENSION:5, PROJECT_REPRODUCTION:3, RECURRING_AUTHOR:5, RECURRING_TEAM:5, CITING_INSTITUTION:2,
    INDUSTRY_COLLABORATION:4, PRODUCT_INTEGRATION:6, TECHNICAL_COMMUNITY_USE:4, TECHNICAL_COMMUNITY_INTEGRATION:5,
    COMMUNITY_DISCUSSION:2, PUBLIC_HOSTED_SERVICE:2
  }
  const verificationRank = {verified:3, candidate:2, unknown:1, rejected:0}
  const confidenceRank = {high:3, medium:2, low:1, unknown:0}
  const pageSize = 8

  const list = value => Array.isArray(value) ? value : []
  const text = value => typeof value === 'string' ? value.trim() : ''
  const numeric = value => Number.isFinite(value) && value >= 0 ? value : null
  const time = value => text(value) && Number.isFinite(Date.parse(value)) ? Date.parse(value) : null
  const date = value => value == null ? '' : new Date(value).toISOString().slice(0,10)
  const typeLabel = (type,source) => type==='PORT'&&source==='huggingface_model' ? '模型移植' :
    Object.hasOwn(types,type) ? types[type] : types.UNKNOWN
  const workTitle = row => {
    const title=row.target.title.split(':')[0]
    return title.match(/^Developing ([-\w.]+) as /i)?.[1] || title || '目标研究成果'
  }
  const languages = new Intl.DisplayNames(['zh-CN'],{type:'language',fallback:'none'})

  function languageNames(codes){
    return [...new Set(list(codes).filter(code=>typeof code==='string'&&/^[a-z]{2,3}(-[A-Za-z]{4})?(-[A-Za-z]{2}|-\d{3})?$/.test(code))
      .map(code=>languages.of(code)).filter(Boolean))]
  }

  function publicUrl(value, canonical = false){
    try {
      const url = new URL(text(value))
      if (!['http:','https:'].includes(url.protocol) || url.username || url.password) return ''
      if (canonical){
        url.hash = ''
        url.pathname = url.pathname.replace(/\/+$/,'') || '/'
        if (url.hostname === 'github.com') url.pathname = url.pathname.toLowerCase()
        for (const key of [...url.searchParams.keys()]){
          if (/^(utm_|fbclid$|gclid$)/i.test(key)) url.searchParams.delete(key)
        }
        url.searchParams.sort()
      }
      return url.href
    } catch { return '' }
  }

  const matchesBase = {exact:'模型发布页明确列出原模型',readme:'发布者在模型说明中写明原模型',unconfirmed:'公开材料尚未说明原模型'}
  const publisherRelations = {third_party:'第三方发布',original_author:'原作者',original_organization:'原组织',unknown:'发布关系未知'}
  const adapters = {
    github_fork(raw,d,m){
      return {title:d.fork_repository, updatedAt:d.pushed_at, heat:[m.stars],
        metadata:[['Owner',raw.publisher], ['Stars',numeric(m.stars)], ['领先提交',numeric(m.ahead_by)]],
        details:[['上游仓库',d.source_repository], ['分支',[d.base_branch,d.fork_branch].filter(Boolean).join(' → ')],
          ['改动文件',list(d.changed_files).join(' · ')], ['提交记录',list(d.commits).join('\n')]]}
    },
    github_issue(raw,d,m){
      return {heat:[m.comments],
        metadata:[['作者',raw.publisher], ['评论',numeric(m.comments)], ['仓库',d.repository]],
        details:[['Issue 编号',d.issue_number]]}
    },
    huggingface_model(raw,d,m){
      return {title:d.derived_model, updatedAt:d.updated_at, heat:[m.downloads,m.likes],
        metadata:[['下载',numeric(m.downloads)], ['点赞',numeric(m.likes)]],
        details:[['发布关系',publisherRelations[d.publisher_relation]],
          [['exact','readme'].includes(d.base_model_match)?'发布页标注的原模型':'拟关联的原模型',d.base_model],
          ['其他关联模型',list(d.related_base_models).filter(model=>model!==d.base_model).join(' · ')], ['语言',list(d.language).join(' · ')],
          ['数据集',list(d.datasets).join(' · ')]], extraEvidence:text(d.derivation_evidence)}
    },
    web_article(raw,d){
      return {updatedAt:d.modified_at, heat:[],
        metadata:[['发布机构',raw.publisher]], details:[['系统提取的使用场景',raw.verification_status==='verified'?d.use_case:''],
          ['正文来源',({provider_extract:'Tavily 提取',direct_html:'网页正文'})[d.body_source]]]}
    },
    github_project(raw,d,m){
      return {updatedAt:d.updated_at,heat:[m.stars],metadata:[['Stars',numeric(m.stars)],['Forks',numeric(m.forks)]],
        details:[['许可',d.license],['默认分支',d.default_branch]]}
    },
    hf_project(raw,d,m){
      return {updatedAt:d.updated_at,heat:[m.downloads,m.likes],metadata:[['下载',numeric(m.downloads)],['点赞',numeric(m.likes)]],
        details:[['公开声明的基础模型',list(d.base_model).join('、')]]}
    },
    academic_group(raw,d,m){
      return {heat:[m.distinct_works_cited,m.total_citations],
        metadata:[['关联作品',numeric(m.distinct_works_cited)],['引用论文',numeric(m.total_citations)],
          ['机构',list(d.affiliations).join('、')]],
        details:[['主题',list(d.research_topics).join('、')],['不同已识别引用作者',numeric(m.distinct_identified_authors)]]}
    },
    scholar_web(raw,d){
      const company=[['关联企业',d.affiliated_company?.name],['应用或合作方',d.application_actor],
        ['证据类型',applicationEvidence[d.application_evidence_basis]]]
      return {heat:[],metadata:[['发布机构',raw.publisher],['来源关系',webSourceRelations[d.source_relation]],
        ...company],details:[...company,['来源关系',webSourceRelations[d.source_relation]],['来源判断依据',d.relation_reason],
          ['公开使用场景',raw.verification_status==='verified'?d.use_case:'']]}
    }
  }

  function normalizeImpactCase(raw){
    if (!raw || !Object.hasOwn(adapters,raw.source_type)) return null
    const sourceType = raw.source_type
    const adapted = adapters[sourceType](raw,raw.details||{},raw.metrics||{})
    const title = text(raw.title) || text(adapted.title)
    const sourceUrl = publicUrl(raw.source_url)
    const evidenceUrl = publicUrl(raw.evidence_url)
    if (!title && !sourceUrl && !evidenceUrl) return null
    const resource = sourceType==='academic_group'&&text(raw.case_id) || publicUrl(sourceUrl||evidenceUrl,true) || text(raw.case_id) ||
      JSON.stringify([sourceType,title,text(raw.publisher)])
    const target = {id:text(raw.target_work_id), title:text(raw.target_work)}
    const row = {...adapted, raw, sourceType, resource,
      id:text(raw.case_id) || JSON.stringify([sourceType,resource,target.id||target.title]),
      title:title||'未命名案例', publisher:text(raw.publisher), impactType:text(raw.impact_type), target, category:text(raw.category),
      description:text(raw.description), evidenceText:text(raw.evidence_text), sourceUrl, evidenceUrl,
      verificationStatus:Object.hasOwn(statuses,raw.verification_status)?raw.verification_status:'unknown',
      confidence:Object.hasOwn(confidenceLabels,raw.confidence)?raw.confidence:'unknown',
      publishedAt:time(raw.published_at), updatedAt:time(adapted.updatedAt), collectedAt:time(raw.collected_at)}
    return {...row, impactExplanation:row.category ? scholarExplanation(row) : explainImpact(row)}
  }

  function scholarExplanation(row){
    if(text(row.raw.impact_explanation))return row.raw.impact_explanation
    if(row.verificationStatus==='rejected')return '原文没有提供明确的持续使用或技术影响证据。'
    if(row.verificationStatus!=='verified')return '已发现相关公开线索，现有材料尚不足以确认实际关联。'
    const projects=list(row.raw.related_project_ids).map(id=>id.replace(/^[^:]+:/,''))
    const subject=row.publisher||'公开来源的发布者'
    const target=projects.length?projects.map(id=>'「'+id+'」').join('、'):'相关项目'
    if(row.impactType==='DIRECT_FORK')return subject+'复制了'+target+'的仓库，现有证据只支持派生关系。'
    const action=row.sourceType==='huggingface_model' ?
      (row.extraEvidence&&modelActions[row.raw.details?.original_impact_type]||'在模型卡中说明了基础模型来源') :
      forkActions[row.raw.details?.original_impact_type]||issueActions[row.raw.details?.original_impact_type]
    if(action)return '公开材料显示，'+subject+'围绕'+target+action+'。'
    return '已找到支持关联的公开证据，可展开查看原文。'
  }

  const forkActions = {
    PORT:'移植到了其他技术环境', EXTENSION:'扩展了现有功能',
    OPTIMIZATION:'进行了性能或资源优化', REPRODUCTION:'完成了复现'
  }
  const issueActions = {
    REAL_WORLD_USAGE:'在实际项目中使用了这项技术，并分享了使用情况',
    THIRD_PARTY_INTEGRATION:'将这项技术集成到自己的项目中',
    TECHNICAL_EXTENSION:'在这项技术基础上进行了功能扩展', REPRODUCTION:'复现了相关方法或实验',
    DEVELOPMENT_DISCUSSION:'讨论了这项技术的实现和开发细节'
  }
  const modelActions = {
    FINETUNE:'继续训练并发布了适配特定任务或场景的模型',
    QUANTIZATION:'发布了压缩版本，以减少存储或推理资源需求',
    ADAPTER:'增加了轻量模块，让模型适配新的任务',
    MODEL_MERGE:'将原模型与其他模型融合，发布了新版本',
    LANGUAGE_ADAPTATION:'针对特定语言发布了适配版本',
    PORT:'将原模型适配到其他架构、运行环境或部署平台'
  }
  const webActions = {
    TECHNICAL_TUTORIAL:'发布了使用教程', THIRD_PARTY_REPRODUCTION:'独立复现了相关技术方案',
    THIRD_PARTY_INTEGRATION:'把这项技术集成到自己的系统中',
    PUBLIC_HOSTED_API:'提供了基于这项技术的在线 API 服务',
    INDUSTRIAL_ADOPTION:'采用了这项技术',
    PRODUCTION_DEPLOYMENT:'把这项技术部署到了实际业务的生产环境中'
  }

  function explainImpact(row){
    const details=row.raw.details||{}
    const work=workTitle(row)
    const category=row.impactType
    const actor=row.publisher
    if(row.evidenceText&&category==='ORDINARY_BUG_REPORT'&&row.sourceType==='github_issue'){
      return (actor||'讨论参与者')+'报告了使用问题或软件缺陷，讨论未提供具体项目采用的证据。'
    }
    if(category==='LOW_VALUE'&&row.sourceType==='github_issue'){
      return '这条讨论缺少具体使用场景，无法据此确认对「'+work+'」的技术采用。'
    }
    if(category==='MENTION_ONLY'&&row.sourceType==='web_article'&&row.verificationStatus==='rejected'&&row.evidenceText){
      return '文章提及「'+work+'」，公开材料尚未说明有实际使用。'
    }
    if(row.verificationStatus==='rejected')return '现有材料未能支持这条记录所指的实际影响。'
    if(row.verificationStatus!=='verified'||!row.evidenceText){
      const gaps={
        github_fork:category==='DIRECT_FORK'?'与原项目的复制关系':'是否实施了相应的代码改动',
        github_issue:'讨论中是否存在具体使用、集成或扩展',
        huggingface_model:'该模型是否基于原模型开发',
        web_article:category==='MENTION_ONLY'?'文章与目标成果的具体关联':typeLabel(category,row.sourceType)+'是否发生'
      }
      return '发现与「'+work+'」相关的线索，现有材料尚不足以确认'+gaps[row.sourceType]+'。'
    }
    if(row.sourceType==='github_fork'){
      const project=details.source_repository||work
      if(category==='DIRECT_FORK')return (actor||'该仓库的发布者')+'复制了「'+project+'」的仓库，现有材料尚不足以确认实质性改进。'
      const action=forkActions[category]
      if(action)return '仓库说明显示，'+(actor||'该仓库的发布者')+'基于「'+project+'」'+action+'。'
    }
    if(row.sourceType==='github_issue'&&issueActions[category]){
      return (actor||'开发者')+'在讨论中表示，围绕「'+work+'」，其'+issueActions[category]+'。'
    }
    if(row.sourceType==='huggingface_model'){
      const publisher=actor||'模型发布者'
      const base=details.base_model||work+'提出的原模型'
      const lineage='「'+row.title+'」的发布者'+(actor?' '+actor+' ':'')+'明确说明，该模型是在「'+base+'」基础上开发的。'
      if(!['exact','readme'].includes(details.base_model_match)){
        return '模型说明中发现与「'+work+'」相关的线索，原模型关系尚不明确。'
      }
      if(!modelActions[category]||!row.extraEvidence){
        return lineage+'当前材料未明确说明具体的衍生方式。'
      }
      if(category==='LANGUAGE_ADAPTATION'){
        const names=languageNames(details.language)
        if(names.length)return '模型说明显示，'+publisher+'基于「'+base+'」发布了面向'+names.join('、')+'的适配版本。'
      }
      return '模型说明显示，'+publisher+'基于「'+base+'」'+modelActions[category]+'。'
    }
    if(row.sourceType==='web_article'&&webActions[category]){
      const publisher=actor==='github.com'&&row.sourceUrl.startsWith('https://github.com/') ?
        new URL(row.sourceUrl).pathname.split('/')[1] : actor
      const subject=publisher||'文章发布者'
      if(category==='TECHNICAL_TUTORIAL')return subject+'发布了「'+work+'」的使用教程，公开了运行或实现方式。'
      if(category==='PUBLIC_HOSTED_API')return subject+'公开提供基于「'+work+'」的在线 API。现有证据支持服务已公开，客户使用情况仍缺少证据。'
      return '原文显示，'+subject+'围绕「'+work+'」'+webActions[category]+'。'
    }
    return '现有原文可以回查，能够确认的具体影响仍需结合原始材料判断。'
  }

  function evidenceSummary(row){
    if(!row.evidenceText)return '当前记录缺少可展示的原文。'
    if(row.sourceType==='huggingface_model'&&row.verificationStatus==='verified'&&
      Object.hasOwn(matchesBase,row.raw.details?.base_model_match))return matchesBase[row.raw.details.base_model_match]+'。'
    const origin={
      github_fork:row.impactType==='DIRECT_FORK'?'GitHub 仓库关系记录':'仓库说明',
      github_issue:'讨论正文或评论',huggingface_model:'模型发布页',web_article:'文章正文',
      github_project:'项目归属资料',hf_project:'模型发布资料',academic_group:'公开引用元数据',scholar_web:'网页正文'
    }[row.sourceType]||'公开来源'
    if(row.verificationStatus==='verified')return '依据公开的'+origin+'。'
    if(row.verificationStatus==='rejected')return '留存'+origin+'，供回查排除依据。'
    return '已留存'+origin+'，材料仍不足以确认实际关联。'
  }

  const direction = row => industry.has(row.impactType)&&row.sourceType==='web_article'
  const thirdParty = row => row.sourceType==='huggingface_model'
    ? models.has(row.impactType)&&row.raw.details?.publisher_relation==='third_party'
    : reuse[row.sourceType]?.has(row.impactType)===true
  const evidenceBinding = row => {
    if (!row.evidenceText || !row.evidenceUrl) return 0
    if (row.raw.details?.base_model_match==='exact') return 3
    return row.target.id||row.target.title ? 2 : 1
  }
  const descending = (a,b) => (b??-Infinity) - (a??-Infinity) || 0
  function byEvidence(a,b){
    return descending(verificationRank[a.verificationStatus],verificationRank[b.verificationStatus]) ||
      descending(confidenceRank[a.confidence],confidenceRank[b.confidence]) ||
      descending(evidenceBinding(a),evidenceBinding(b))
  }
  function byValue(a,b){
    return descending(verificationRank[a.verificationStatus],verificationRank[b.verificationStatus]) ||
      descending(impactPriority[a.impactType]??0,impactPriority[b.impactType]??0) ||
      byEvidence(a,b) || a.title.localeCompare(b.title)
  }
  const sorts = {
    value:byValue,
    evidence:(a,b)=>byEvidence(a,b)||byValue(a,b),
    heat:(a,b)=>descending(numeric(a.heat[0]),numeric(b.heat[0]))||
      descending(numeric(a.heat[1]),numeric(b.heat[1]))||byValue(a,b),
    date:(a,b)=>descending(a.updatedAt??a.publishedAt,b.updatedAt??b.publishedAt)||byValue(a,b)
  }

  function uniqueBy(rows,key){
    const unique = new Map()
    for (const row of rows){
      const id=key(row)
      const current=unique.get(id)
      if (!current || byValue(row,current)<0) unique.set(id,row)
    }
    return [...unique.values()]
  }

  function organize(raw){
    const cases = list(raw).map(normalizeImpactCase).filter(Boolean)
    const groups = new Map()
    for (const row of cases){
      const key = JSON.stringify([row.sourceType,industryAgreement(row)||row.resource])
      if (!groups.has(key)) groups.set(key,[])
      groups.get(key).push(row)
    }
    const records = [...groups.values()].map(group => ({
      ...group.toSorted(byValue)[0],
      relations:uniqueBy(group,row=>JSON.stringify([row.target.id||row.target.title,row.impactType,industryAgreement(row)?row.resource:null]))
    }))
    return {cases,records}
  }

  function industryAgreement(row){
    const d=row.raw.details
    if(row.category!=='industry'||row.verificationStatus!=='verified'||d?.application_evidence_basis!=='signed_agreement'||
       !d.affiliated_company?.name||!d.application_actor)return null
    const agreement=row.evidenceText.match(/\bsigned\b[\s\S]*/i)?.[0]
    if(!agreement)return null
    return JSON.stringify([row.impactType,d.affiliated_company.name,d.application_actor,date(row.publishedAt),
      agreement.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'')])
  }

  function summarize(cases){
    const verified = cases.filter(row=>row.verificationStatus==='verified')
    const countResources=rows=>new Set(rows.map(row=>row.resource)).size
    const active=cases.filter(row=>['verified','candidate'].includes(row.verificationStatus))
    const totals=[
      ['发现案例',countResources(active)], ['已确认影响',countResources(verified)],
      ['第三方采用',countResources(verified.filter(thirdParty))]
    ]
    const supported=verified.filter(row=>row.evidenceText).sort(byValue)
    const developments=supported.filter(thirdParty)
    const applications=supported.filter(direction)
    const modelRows=developments.filter(row=>row.sourceType==='huggingface_model'&&
      ['exact','readme'].includes(row.raw.details?.base_model_match))
    const otherReuse=developments.find(row=>row.sourceType!=='huggingface_model')
    const tutorial=supported.find(row=>row.impactType==='TECHNICAL_TUTORIAL'&&row.sourceType==='web_article')
    const forks=supported.some(row=>row.sourceType==='github_fork'&&row.impactType==='DIRECT_FORK')
    const pendingIndustry=countResources(active.filter(row=>row.verificationStatus==='candidate'&&direction(row)))
    const findings=[]
    if(modelRows.length){
      const examples=uniqueBy(modelRows.filter(row=>row.publisher),workTitle).slice(0,2)
        .map(row=>row.publisher+'发布了基于「'+workTitle(row)+'」的衍生模型')
      const forms=[...new Set(modelRows.filter(row=>row.extraEvidence&&Object.hasOwn(modelActions,row.impactType))
        .map(row=>typeLabel(row.impactType,row.sourceType)))]
      findings.push(['后续开发',(examples.length?examples.join('，')+'。':'第三方公开发布了基于代表作原模型的衍生版本。')+
        (forms.length?'发布说明记录了'+forms.join('、')+'等开发方式。':'发布说明明确写出了原模型来源。')])
    } else if(otherReuse) findings.push(['后续开发',otherReuse.impactExplanation])
    else if(forks) findings.push(['后续开发','公开资料确认仓库复制关系，现有证据尚不足以确认实质性改进。'])
    else findings.push(['后续开发','当前证据不足，尚无法确认第三方采用或继续开发。'])

    if(modelRows.length&&otherReuse) findings.push(['项目应用',otherReuse.impactExplanation])
    else if(tutorial||forks&&modelRows.length) findings.push(['社区传播',
      (tutorial?tutorial.impactExplanation:'')+
      (forks&&modelRows.length?'GitHub 记录目前主要确认仓库复制关系，实质改动证据不足。':'')])
    else {
      const publicService=supported.find(row=>row.impactType==='PUBLIC_HOSTED_API')
      if(publicService)findings.push(['公开服务',publicService.impactExplanation])
    }
    findings.push(['产业应用',applications.length ? applications[0].impactExplanation :
      '尚无充分证据确认企业采用或实际生产部署。'+(pendingIndustry?'发现 '+pendingIndustry+' 条相关线索，材料仍不足以支持结论。':'')])
    return {totals,findings}
  }

  function highlights(records,categories=[]){
    const pool=records.filter(row=>row.verificationStatus==='verified'&&evidenceBinding(row)&&
      (impactPriority[row.impactType]??0)>0).sort(byValue)
    const chosen=[]
    for(const category of categories){
      const eligible=pool.filter(item=>item.category===category&&!chosen.some(pick=>pick.resource===item.resource))
      const row=category==='academic'?eligible.sort((a,b)=>descending(impactPriority[a.impactType],impactPriority[b.impactType])||
        byEvidence(a,b)||sorts.heat(a,b))[0]:eligible[0]
      if(row)chosen.push(row)
    }
    for (const row of pool){
      if(chosen.length===4)break
      if(!chosen.some(item=>item.resource===row.resource||item.impactType===row.impactType)) chosen.push(row)
    }
    // Keep one place for a different source when the first four come from a single platform.
    if(!categories.length){
      const alternate=pool.find(row=>!chosen.some(item=>item.sourceType===row.sourceType||item.resource===row.resource))
      if(alternate && chosen.length===4 && chosen.filter(row=>row.sourceType===chosen[3].sourceType).length>1) chosen[3]=alternate
    }
    return chosen.sort(byValue)
  }

  function metaList(pairs){
    const known=pairs.filter(([,value])=>typeof value==='number'||text(value))
    return known.length?'<dl class="eco-meta">'+known.map(([name,value])=>
      '<div><dt>'+esc(name)+'</dt><dd>'+esc(typeof value==='number'?count(value):value)+'</dd></div>').join('')+'</dl>':''
  }

  function stateBadge(row,labels=compactStatus){
    return '<span class="eco-state" data-state="'+row.verificationStatus+'">'+labels[row.verificationStatus]+'</span>'
  }

  function links(row){
    const source = row.sourceUrl ? link(row.sourceUrl,'原始来源') : ''
    const evidence = row.evidenceUrl && row.evidenceUrl!==row.sourceUrl ? link(row.evidenceUrl,'证据定位') : ''
    return source||evidence?'<div class="eco-links">'+source+evidence+'</div>':''
  }

  function titleLink(row){
    return row.sourceUrl ? '<a href="'+esc(row.sourceUrl)+'" target="_blank" rel="noopener noreferrer">'+esc(row.title)+'</a>' : esc(row.title)
  }

  function evidenceDetails(row){
    const refs=list(row.raw.details?.representative_citing_papers)
    const papers=refs.length?'<h4>代表性引用论文</h4><ul>'+refs.map(ref=>
      '<li>'+(link(publicUrl(ref.url),ref.citing_title)||esc(ref.citing_title))+' · 引用 '+esc(ref.work_title)+'</li>').join('')+'</ul>':''
    const attribution=row.raw.details?.identity_evidence
    const relation=attribution?.url?'<h4>归属依据</h4><p>'+esc(attribution.quote||'')+' '+
      link(publicUrl(attribution.url),'查看官方入口')+'</p>':''
    const companyProof=list(row.raw.details?.affiliated_company?.evidence).find(item=>item.quote&&publicUrl(item.url))
    const companyRelation=companyProof?'<h4>学者与企业的关联依据</h4><p>'+esc(companyProof.quote)+' '+
      link(publicUrl(companyProof.url),'查看资料')+'</p>':''
    return '<div class="eco-evidence"><p class="eco-evidence-target">'+esc(row.target.title||row.target.id||
      list(row.raw.related_project_ids).map(id=>id.replace(/^[^:]+:/,'')).join('、')|| (row.category?'学者整体影响':'未标注代表作'))+
      ' '+stateBadge(row,statuses)+'</p><h4>案例影响力说明</h4><p>'+esc(row.impactExplanation)+'</p>'+
      '<h4>判断依据</h4><p>'+esc(evidenceSummary(row))+'</p>'+
      '<h4>原始证据</h4>'+(row.evidenceText?'<blockquote>'+esc(row.evidenceText)+'</blockquote>':'<p class="sub">当前记录没有可展示的原文。</p>')+
      (row.extraEvidence&&row.extraEvidence!==row.evidenceText?'<blockquote>'+esc(row.extraEvidence)+'</blockquote>':'')+
      papers+relation+companyRelation+metaList([['发布',date(row.publishedAt)],['更新',date(row.updatedAt)],['采集',date(row.collectedAt)], ...row.details])+links(row)+'</div>'
  }

  function recordCard(row,featured=false){
    const targets=[...new Set(row.relations.map(item=>item.target.title||item.target.id).filter(Boolean))]
    const type=typeLabel(row.impactType,row.sourceType)+(row.verificationStatus==='candidate'?'线索':'')
    const facts=featured?[]:[...row.metadata,['发布',date(row.publishedAt)],['更新',date(row.updatedAt)]]
    return '<section class="'+(featured?'eco-highlight':'eco-record')+'"><div class="eco-card-title"><span>'+
      esc(sourceLabel(row.sourceType))+'</span><h3>'+titleLink(row)+'</h3>'+stateBadge(row)+'</div>'+
      '<p class="eco-impact-explanation">'+esc(row.impactExplanation)+'</p>'+
      '<div class="eco-card-context"><div class="eco-badges"><span>'+esc(type)+'</span><span>'+
      (row.confidence==='unknown'?'置信度未标注':confidenceLabels[row.confidence]+'置信度')+'</span></div>'+
      metaList(facts)+'</div>'+
      (!featured&&targets.length?'<p class="eco-targets">'+targets.map(esc).join(' · ')+'</p>':'')+
      '<div class="eco-card-proof"><p>'+esc(evidenceSummary(row))+'</p><details><summary>查看证据'+
      (row.relations.length>1?' · '+row.relations.length+(industryAgreement(row)?' 个来源':' 项关联'):'')+'</summary>'+
      row.relations.map(evidenceDetails).join('')+'</details></div></section>'
  }

  function featuredCases(records,{categories=[],archived='',industry=[]}={}){
    const picks=[...industry,...highlights(records,categories)]
    return '<section class="eco-section" id="eco-featured" aria-labelledby="eco-featured-heading"><h2 id="eco-featured-heading">代表性案例</h2>'+
      (picks.length?'<div class="eco-highlights">'+picks.map(row=>recordCard(categories.length?{
        ...row,relations:row.relations.filter(item=>item.verificationStatus==='verified'&&evidenceBinding(item))
      }:row,true)).join('')+'</div>':
        '<p class="eco-empty">当前没有具备充分原文证据的代表性案例。'+
        (archived?' <a href="'+esc(archived)+'">查看前五篇代表作的结果</a>':'')+'</p>')+'</section>'
  }

  function archivedEvidence(assets,adoption){
    if(!list(assets).length&&!list(adoption).length)return ''
    return '<details class="eco-archive"><summary>平台资源与早期下游证据</summary>'+
      list(adoption).filter(row=>row&&typeof row==='object').map(row=>entry(tag(row.type)+
        link(publicUrl(row.url),row.name)+'<p>'+esc(row.target)+'</p>'+(row.quote?'<blockquote>'+esc(row.quote)+'</blockquote>':''))).join('')+
      (list(assets).length?table(['资源','关联作品','平台指标','采集时间'],list(assets).filter(row=>row&&typeof row==='object').map(row=>[
        link(publicUrl(row.url),row.name)||esc(row.name),esc(row.target),
        (row.platform==='GitHub'?[['Stars',row.stars],['Forks',row.forks]]:[['下载',row.downloads],['Likes',row.likes]])
          .filter(([,value])=>numeric(value)!=null).map(([label,value])=>label+' '+count(value)).join(' · ')||'—',
        esc(date(time(row.at))||'—')
      ])):'')+'</details>'
  }

  function recordsPanel(root,records,modules,labels=sources){
    const keys=Object.keys(labels)
    const grouped=Object.fromEntries(keys.map(key=>[key,records.filter(row=>(row.category||row.sourceType)===key)]))
    let source=keys.map((key,index)=>[key,index,grouped[key].filter(row=>row.verificationStatus==='verified').length])
      .sort((a,b)=>b[2]-a[2]||a[1]-b[1])[0][0]
    let position=0
    const find=id=>root.querySelector('#eco-'+id)
    const filters=['status','type','confidence','sort','query']
    const controls=Object.fromEntries(filters.map(key=>[key,find(key)]))
    const tabs=[...root.querySelectorAll('[role=tab]')]
    for(const tab of tabs){
      const key=tab.dataset.source
      tab.querySelector('small').textContent=count(grouped[key].length)
      tab.onclick=()=>activate(key)
    }
    root.querySelector('[role=tablist]').onkeydown=event=>{
      const moves={ArrowLeft:-1,ArrowRight:1}
      if(!Object.hasOwn(moves,event.key)&&!['Home','End'].includes(event.key))return
      event.preventDefault()
      const index=event.key==='Home'?0:event.key==='End'?keys.length-1:
        (keys.indexOf(source)+moves[event.key]+keys.length)%keys.length
      activate(keys[index])
      tabs[index].focus()
    }
    for(const [key,control] of Object.entries(controls)){
      control[key==='query'?'oninput':'onchange']=()=>{position=0;draw()}
    }
    find('previous').onclick=()=>{position--;draw()}
    find('next').onclick=()=>{position++;draw()}
    function activate(key){
      source=key
      position=0
      const options=[...new Map(grouped[source].flatMap(row=>row.relations.map(item=>
        [item.impactType,typeLabel(item.impactType,item.sourceType)]))).entries()].filter(([type])=>type)
        .sort((a,b)=>a[1].localeCompare(b[1],'zh-CN'))
      controls.type.innerHTML=opt('','全部类型')+options.map(([type,label])=>opt(type,label)).join('')
      for(const tab of tabs){
        const current=tab.dataset.source===source
        tab.setAttribute('aria-selected',String(current))
        tab.tabIndex=current?0:-1
        if(current)find('tab-panel').setAttribute('aria-labelledby',tab.id)
      }
      draw()
    }
    function draw(){
      const query=controls.query.value.trim().normalize('NFKC').toLocaleLowerCase().split(/\s+/).filter(Boolean)
      const status=controls.status.value
      const rows=grouped[source].flatMap(row=>{
        const relations=row.relations.filter(item=>{
          if(status==='active'&&!['verified','candidate'].includes(item.verificationStatus))return false
          if(status!=='active'&&status!=='all'&&item.verificationStatus!==status)return false
          if(controls.type.value&&item.impactType!==controls.type.value)return false
          if(controls.confidence.value&&item.confidence!==controls.confidence.value)return false
          const haystack=[item.title,item.description,item.impactExplanation,item.publisher,item.evidenceText,item.extraEvidence,
            item.target.title,...item.metadata.map(pair=>pair[1])]
            .join(' ').normalize('NFKC').toLocaleLowerCase()
          return query.every(part=>haystack.includes(part))
        })
        return relations.length?[{...relations.toSorted(byValue)[0],relations}]:[]
      }).sort(sorts[controls.sort.value])
      const start=position*pageSize
      const visible=rows.slice(start,start+pageSize)
      find('items').innerHTML=visible.length?visible.map(row=>recordCard(row)).join(''):
        '<p class="eco-empty">'+(grouped[source].length?'没有符合筛选条件的记录。可调整筛选或清除关键词。':'当前运行没有该来源的记录。')+'</p>'
      find('count').textContent='显示 '+count(visible.length)+' / '+count(grouped[source].length)+' 条记录'+
        (rows.length>visible.length?' · 筛选命中 '+count(rows.length)+' 条':'')
      const stage=modules?.[source]?.status
      const missingKey=list(modules?.[source]?.errors).some(entry=>entry?.reason==='missing_TAVILY_API_KEY')
      const unavailableHeat=controls.sort.value==='heat'&&rows.length&&!rows.some(row=>row.heat.some(n=>numeric(n)!=null))
      find('stage').textContent=[
        missingKey?'网页搜索已跳过，缺少 Tavily API Key':stageLabels[stage],
        unavailableHeat?'缺少社区热度数据，按影响价值排序':''
      ].filter(Boolean).join(' · ')
      find('pagination').hidden=rows.length<=pageSize
      find('page-number').textContent=(position+1)+' / '+Math.max(1,Math.ceil(rows.length/pageSize))
      find('previous').disabled=position===0
      find('next').disabled=start+pageSize>=rows.length
    }
    activate(source)
  }

  function directory(labels){
    const filter=(id,label,options)=>'<label>'+label+'<select id="eco-'+id+'">'+options.map(pair=>opt(...pair)).join('')+'</select></label>'
    return '<section class="eco-section" aria-labelledby="eco-records-heading"><h2 id="eco-records-heading">全部发现记录</h2>'+
      '<div class="eco-browser"><div class="eco-tabs" role="tablist" aria-label="影响来源">'+Object.entries(labels).map(([key,label])=>
        '<button type="button" role="tab" id="eco-tab-'+key+'" aria-controls="eco-tab-panel" data-source="'+key+'">'+label+' <small></small></button>').join('')+
      '</div><div id="eco-tab-panel" role="tabpanel" tabindex="0"><div class="eco-filters">'+
      '<label>关键词<input type="search" id="eco-query" placeholder="名称、发布者或证据"></label>'+
      filter('status','核验状态',[['active','已确认及证据不足'],['all','全部'],...Object.entries(statuses).filter(([key])=>key!=='unknown')])+
      filter('type','影响类型', [['','全部类型']])+
      filter('confidence','证据置信度',[['','全部置信度'],['high','高'],['medium','中'],['low','低']])+
      filter('sort','排序',[['value','影响价值优先'],['evidence','证据可信度优先'],['heat','社区热度优先'],['date','时间顺序（最新）']])+
      '</div><div class="eco-results-line"><p id="eco-count" role="status"></p><p id="eco-stage"></p></div>'+
      '<div id="eco-items" class="eco-items"></div><div id="eco-pagination" class="eco-pagination" hidden>'+
      '<button type="button" id="eco-previous">上一页</button><span id="eco-page-number" aria-live="polite"></span>'+
      '<button type="button" id="eco-next">下一页</button></div></div></div></section>'
  }

  function statsCards(totals, missing){
    return '<dl class="eco-stats">'+totals.map(([label,value])=>'<div><dt>'+label+'</dt><dd>'+
      (value==null?missing:count(value))+'</dd></div>').join('')+'</dl>'
  }
  function representativePanel(root,result,{archived,assets,adoption}){
    const {cases,records}=organize(result?.cases)
    const {totals,findings}=summarize(cases)
    const known=Array.isArray(result?.cases)
    root.innerHTML='<section aria-label="代表作影响总览">'+statsCards(known?totals:totals.map(([label])=>[label,null]),'—')+
      '<p class="eco-count-note">按资源去重。第三方采用按已确认的类型统计。不构成有效影响的记录可通过筛选查看。</p>'+
      '<p class="eco-count-note">'+insufficientEvidence+'</p></section>'+
      '<section class="eco-findings"><h2>核心发现</h2><dl>'+findings.map(([label,value])=>
        '<div><dt>'+esc(label)+'</dt><dd>'+esc(value)+'</dd></div>').join('')+'</dl></section>'+
      featuredCases(records,{archived})+
      directory(sources)+archivedEvidence(assets,adoption)
    recordsPanel(root,records,result?.modules)
  }

  const coverageErrors = {
    not_in_cache:'无对应缓存', bibliography_partial:'论文目录只覆盖所选范围的一部分',
    bibliography_unavailable:'缺少可确认的论文目录', verified_resource_entries_unavailable:'缺少可确认的开源资源入口',
    official_homepage_unavailable:'无法获取官方主页', official_homepage_missing:'缺少官方主页入口',
    homepage_identity_unconfirmed:'主页身份尚未确认', homepage_affiliation_unconfirmed:'主页机构尚未确认',
    citation_metadata_unavailable:'缺少引用元数据', missing_TAVILY_API_KEY:'未配置网页检索凭证',
    http_401:'来源要求认证', http_403:'来源限制访问', http_404:'来源页面不可获取',
    http_429:'请求频率超限', source_cooldown:'来源触发限流，后续访问已暂停',
    extract_failed:'网页正文提取失败', model_output_or_quote_invalid:'分类或原文证据未通过旧版校验',
    tavily_extract_failed:'Tavily 正文提取失败', direct_fetch_failed:'备用网页读取失败',
    invalid_json:'模型响应无法解析为 JSON 对象', invalid_document_id:'模型返回的文档标识不匹配',
    invalid_impact_type:'模型未返回有效的影响类型', quote_not_found:'在归档正文中找不到摘录',
    quote_too_short:'原文摘录过短', anchor_not_found:'缺少可核实的学者、团队或项目关联',
    action_not_supported:'原文缺少对应行为证据', publisher_not_supported:'发布方身份未达到确认要求',
    body_too_short:'正文长度不足', model_unavailable:'模型未配置、已暂停或预算用尽', model_cache_miss:'没有可复用的模型结果',
    model_request_failed:'模型服务请求失败',
    source_relation_uncertain:'发布者与目标项目的关系尚不能确认',
    http_budget_exhausted:'请求预算用尽', fetch_skipped_budget:'请求预算不足，未执行在线查询',
    fetch_disabled:'本轮仅使用缓存', fetch_error:'在线查询失败', parse_error:'来源响应结构不合要求',
    http_400:'请求参数无效', http_500:'来源服务器出错', http_503:'来源服务暂不可用',
    TIMEOUT:'来源读取超时', SOURCE_UNAVAILABLE:'来源暂不可用', AUTH_REQUIRED:'来源要求认证',
    RuntimeError:'模块执行异常', ValueError:'模块数据校验失败', PermissionError:'模块访问受限',
    invalid_search_results:'搜索结果包含无法解析的条目'
  }

  const coverageStages={tavily_search:'网页搜索',tavily_extract:'正文提取',direct_fetch:'备用网页读取',
    body:'正文校验',relevance:'关联校验',model_evidence:'分类及摘录',verification:'正式证据核验',
    quote_repair:'摘录复核',openalex_citation:'学术引用查询',openalex_catalog:'学术目录查询'}
  const queryOutcomeLabels={cache_hit:'命中引用缓存',cache_miss_fetch_success:'在线取得结果',
    cache_miss_fetch_empty:'在线返回空结果',fetch_skipped_budget:'预算不足',fetch_disabled:'仅缓存，无匹配记录',
    fetch_error:'在线查询失败',not_attempted:'未发起查询'}
  const errorLabel=code=>coverageErrors[code]||(/^[\w_]+$/.test(code||'')?'来源或模块执行异常':code||'未记录原因')
  const metric=(value,unit)=>value==null?'暂无数据':count(value)+(unit?' '+unit:'')
  const combinedCount=(first,second)=>first==null&&second==null?null:(first??0)+(second??0)

  function moduleStatus(module){
    if(!module)return '<p class="eco-coverage-note">尚未运行</p>'
    const date=value=>value ? new Date(value).toLocaleString('zh-CN',{hour12:false}) : '未记录'
    const errors=list(module.errors)
    const grouped=new Map()
    for(const error of errors){
      const stage=coverageStages[error.stage]||'采集'
      const label=stage+' · '+errorLabel(error.reason)
      if(!grouped.has(label))grouped.set(label,[])
      grouped.get(label).push(error)
    }
    return '<p class="eco-coverage-note">最近尝试 '+esc(stageLabels[module.status]||'状态未记录')+
      ' · '+esc(date(module.last_attempt_at||module.generated_at))+'<br>最近成功 '+esc(date(module.last_success_at||
        (['complete','partial'].includes(module.status)?module.generated_at:null)))+
      (module.using_previous_snapshot?' · 含上次有效归档':'')+'</p>'+(grouped.size?'<details class="eco-coverage-errors"><summary>查看执行缺口（'+
      count(errors.length)+' 条）</summary><ul>'+Array.from(grouped,([label,entries])=>'<li>'+esc(label)+' · '+count(entries.length)+' 条'+
      entries.slice(0,3).map(error=>'<div>'+esc(error.anchor||'')+' '+(error.url?(link(publicUrl(error.url),'查看来源')||''):'')+
      (error.cause?' · '+esc(errorLabel(error.cause)):'')+'</div>').join('')+'</li>').join('')+'</ul></details>':'')
  }

  function scholarMetrics(c,s,modules,records,confirmedIndustry){
    const funnel=c.bibliography_funnel||{}
    const open=modules.open_source||{}, academic=modules.academic||{}, industry=modules.industry||{}
    const web=industry.attempt_statistics||c
    const mentions=web.pages_mention_only??(!industry.attempt_statistics ? records.filter(row=>row.category==='industry'&&
      row.impact_type==='MENTION_ONLY'&&row.verification_status==='rejected').length : null)
    const coverage=['partial','failed','skipped'].includes(academic.status)||c.bibliography_complete_for_scope===false
    const group=(name,source,fields,module,detail='')=>'<section class="eco-scholar-metric-group"><h2>'+name+'</h2><p class="eco-coverage-note">'+
      source+'</p>'+metaList(fields.map(([label,value,unit])=>[label,metric(value,unit)]))+detail+moduleStatus(module)+'</section>'
    const stages=[['搜索候选',web.web_candidates],['正文深查',web.pages_examined],['获取正文',web.pages_with_text],
      ['关联校验',web.pages_relevant],['有效分类',web.pages_valid_impact_type],['原文匹配',web.pages_quote_matched??web.pages_classified],
      ['通过核验的网页',web.pages_verified??(web.pages_classified?0:null)]]
    const countIndustry=(...types)=>confirmedIndustry.filter(row=>types.includes(row.impactType)).length
    const industryStats=confirmedIndustry.length?[
      ['已确认案例',confirmedIndustry.length,'例'],
      ['部署与产品应用',countIndustry('PRODUCTION_DEPLOYMENT','PRODUCT_INTEGRATION','INDUSTRIAL_ADOPTION'),'例'],
      ['产业合作',countIndustry('INDUSTRY_COLLABORATION'),'例'],
      ['技术社区案例',countIndustry('TECHNICAL_COMMUNITY_USE','TECHNICAL_COMMUNITY_INTEGRATION','COMMUNITY_DISCUSSION','PUBLIC_HOSTED_SERVICE'),'例']
    ].filter(([,value])=>value>0):[['已确认案例',industry.status==='complete'&&web.pages_classified?0:null,'例']]
    const relationCounts=web.web_candidate_source_relations&&web.web_examined_source_relations ?
      '<details class="eco-coverage-errors"><summary>查看网页来源关系</summary>'+metaList(Object.entries(webSourceRelations)
        .map(([key,label])=>[label,metric(web.web_candidate_source_relations[key],'条候选')+' · '+
          metric(web.web_examined_source_relations[key],'页深查')]))+'</details>':''
    const outcomes=Object.entries(c.citation_query_outcomes||{}).map(([stage,total])=>[queryOutcomeLabels[stage]||'其他状态',metric(total,'篇')])
    return '<div class="eco-scholar-metrics">'+group('开源生态','已归属项目及抽查样本 · GitHub、Hugging Face',[
      ['公开成果',combinedCount(s.team_open_source_projects,s.scholar_open_source_projects),'项'],
      ['第三方仓库复制',s.third_party_repository_copies,'个'],['第三方模型衍生',s.third_party_model_derivatives,'个'],
      ['深查 GitHub 仓库',c.github_repos_analyzed,'个'],['取得 GitHub README',c.github_readmes_obtained,'份'],
      ['深查 Hugging Face 模型',c.hf_models_analyzed,'个']],open,
      c.github_checkpoint?.rate_limit?.retry_at?'<p class="eco-coverage-note">GitHub 可重试时间 '+
      esc(new Date(c.github_checkpoint.rate_limit.retry_at*1000).toLocaleString('zh-CN',{hour12:false}))+'</p>':'')+
      group('学术社区','入选论文及其引用记录 · OpenAlex、已归档引用图',[
      ['索引报告总数',funnel.index_reported_total??c.publication_list_total,'篇'],['取得索引记录',funnel.index_records_fetched,'篇'],
      ['归集去重',funnel.deduplicated??c.works_discovered,'篇'],['纳入分析',funnel.selected_for_analysis??c.works_analyzed,'篇'],
      ['取得引用数据的作品',s.works_with_citation_data,'篇'],['引用关系',s.citing_edges,'条'],['不同引用论文',s.unique_citing_works,'篇'],
      ['已识别引用作者及团队',combinedCount(s.distinct_citing_authors,s.distinct_citing_teams)],
      ['重要引用作者及团队',combinedCount(s.important_citing_authors,s.important_citing_teams)],
      ['已识别引用机构',s.distinct_affiliations,'个'],['待消歧的机构名称',c.unresolved_affiliation_labels,'个']],academic,
      (coverage?'<p class="eco-coverage-note">论文目录或引用数据覆盖不完整，统计基于已有公开资料。</p>':'')+
      (outcomes.length?'<details class="eco-coverage-errors"><summary>查看引用查询状态</summary>'+metaList(outcomes)+'</details>':''))+
      group('产业与技术社区','Tavily、公开网页及原文核验',[...industryStats,['证据不足的线索',s.industry_candidate_leads,'条']],industry,
      (confirmedIndustry.length?'<p class="eco-coverage-note"><a href="#eco-featured">查看代表性案例</a></p>':'')+
      '<p class="eco-coverage-note">最近一次尝试的网页样本</p><ol class="eco-scholar-funnel" aria-label="网页发现漏斗">'+stages.map(([label,value])=>'<li>'+label+' <strong>'+
        metric(value,'页')+'</strong></li>').join('')+'</ol>'+
      relationCounts+
      (mentions?'<p class="eco-coverage-note">'+count(mentions)+' 页完成原文校验，正文仅提及相关对象。</p>':'')+
      (list(web.web_query_plan).length?'<details class="eco-coverage-errors"><summary>查看网页查询锚点</summary><ul>'+
        web.web_query_plan.map(row=>'<li>'+esc(row.name)+' · '+esc(row.query)+' · '+count(row.results)+' 条</li>').join('')+'</ul></details>':''))+'</div>'
  }

  function scholarPanel(root,result){
    if(!result){
      root.innerHTML='<p class="eco-empty">当前运行没有学者整体调查记录。完成学者影响专项采集后可在此查看。</p>'
      return
    }
    const p=result.profile||{}, c=result.coverage||{}, s=result.statistics||{}
    const {records}=organize(result.cases)
    const confirmedIndustry=records.filter(row=>row.category==='industry'&&row.verificationStatus==='verified'&&evidenceBinding(row))
      .sort(byValue).map(row=>{
        const d=row.raw.details||{}
        const label=d.application_evidence_basis==='company_disclosure'?'披露的产品应用':typeLabel(row.impactType,row.sourceType)
        return {...row,title:d.application_actor?d.application_actor+' · '+label:row.title}
      })
    const reasons=errors=>[...new Set(list(errors).map(e=>errorLabel(e.reason)))].slice(0,5).join('、')
    const linksFor=values=>list(values).map(x=>{
      const platform={github:'GitHub',huggingface:'Hugging Face'}[x.platform]
      const name=platform?platform+' / '+x.account:x.name||x.account
      return link(publicUrl(x.homepage||x.url),name)||esc(name)
    }).join(' · ')
    root.innerHTML='<section class="eco-findings eco-scholar-coverage"><h2>调查范围</h2><p><strong>'+esc(p.name||'学者身份未取得')+'</strong> '+
      link(publicUrl(p.homepage),'官方主页')+'</p>'+metaList([['机构',list(p.affiliations).join('、')],['论文年份',list(c.year_range).join('–')],
        ['已确认平台账号',c.verified_accounts]])+
      (p.teams?.length?'<p class="eco-coverage-note">团队入口 '+linksFor(p.teams)+
        (p.teams.some(t=>t.verification_status!=='verified')?' · 含证据不足的团队线索':'')+'</p>':'')+
      (p.verified_accounts?.length?'<p class="eco-coverage-note">已确认平台账号 '+linksFor(p.verified_accounts)+'</p>':'')+
      (p.account_candidates?.length?'<p class="eco-coverage-note">平台账号线索 '+linksFor(p.account_candidates)+'</p>':'')+
      (c.identity_errors?.length?'<p class="eco-coverage-note">身份资料 '+esc(reasons(c.identity_errors))+'</p>':'')+
      '</section>'+scholarMetrics(c,s,result.modules||{},list(result.cases),confirmedIndustry)+
      featuredCases(records.filter(row=>row.category!=='industry'),{categories:['open_source','academic'],industry:confirmedIndustry})+
      directory(scholarCategories)
    recordsPanel(root,records,result.modules,scholarCategories)
  }

  return function render(root,result,options){
    root.innerHTML='<div class="eco-panel">'+title('开源与产业影响力',options.run)+
      '<div class="eco-scope" role="group" aria-label="分析视图"><button type="button" data-scope="works">代表作影响</button>'+
      '<button type="button" data-scope="scholar">学者整体影响</button></div><div id="eco-scope-content"></div></div>'
    const content=root.querySelector('#eco-scope-content')
    const buttons=[...root.querySelectorAll('[data-scope]')]
    function select(view){
      buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.scope===view)))
      if(view==='scholar')scholarPanel(content,result?.scholar_impact)
      else representativePanel(content,result,options)
    }
    buttons.forEach(button=>button.onclick=()=>select(button.dataset.scope))
    select(options.view==='scholar'?'scholar':'works')
  }
})()
