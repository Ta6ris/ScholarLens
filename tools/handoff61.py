"""Build portable review from the frozen records and metrics."""
from results61 import *
import csv
out=[]
def w(s):
    out.append(s.strip())


def table(h,rows):
    def line(r):
        return '| '+' | '.join(' '.join(str(x).split()).replace('|','\\|') for x in r)+' |'
    w('\n'.join([line(h),line(['---']*len(h))]+[line(r) for r in rows]))


w("""# ScholarLens V6.1｜固定 PDF 回归与独立分析交接

**结论：停止在 8 条，不建议扩展。** 正式请求 42 → 18，有通过事实的关系 5 → 5，非背景判断 3 → 4，旧严格 B 类 2 → 2。第 1 条恢复，第 3 条丢失。新组 16/18 回合有拒因或动作错误，三个无结果关系均以 NO_PROGRESS 停止。证据引用格式改善并未转化为稳定的调查收益。

## 1. 设计、冻结与因果边界

课程强调在中间证据不完整或有歧义时自主决定继续调查或停止。保留单智能体，模型选择事实、问题和下一动作。没有新增规划者、复核模型或投票。完整系统 A 层从学者和选作开始，B 层固定代表作。本轮只执行 C 层，复用 V6 导出的 8 个关系、元数据、目标贡献、原始锚点、文档块和本地 PDF 哈希。人物、在线检索、替换 PDF 均未开放。A 类不可评。样本不是随机抽取，没有人工真值。

历史 V6 取 outputs/v6-glm54-pair01/V6 的 glm-5.4 归档，不含 V5-R 和上轮错误配置的费用。新组 outputs/v61-ds1017-01/V6.1 按本轮用户指定使用 deepseek-v4.1-flash-1017，沿用供应商默认思考，不传关闭参数。两组不同模型、不同时间。只能报告覆盖差异，不能归因于单一改动或宣称准确率、召回率提高。

前 1、8、4 号作为 smoke，验证后沿原指纹复用，余下 2、3、5、6、7 号各执行一次。两线程按任务分派，实际发出顺序可能受排队影响。独立 SQLite 和缓存；只读旧回答用于重放与报告，不进入模型。每关系 8 步、12 次请求，全局 96 次，10 RPM、120 秒超时、最多两次传输重试。原始输入与数据库留在本地。以下是冻结代码与提示摘要，样本签名逐条见第 5 节。""")
w('~~~json\n'+json.dumps({k:x for k,x in m.items() if k not in ('samples','endpoint_hash')},indent=2)+'\n~~~')
w("""### 实现路径

- models.py、analysis.py 显式分派 V6.1；V6 保留旧策略，v6.persist 抽取为共用的单项持久化函数。v6_pair.run_one 复用原有解析核对、模型客户端、SQLite 和调用前事务预留，注入版本和总上限。llm.py 对 V6.1 不做独立 JSON 纠错重试。
- v61.py 使用同一类型生成动态 schema，证据枚举只含本轮可见短号。identify 检查包裹、唯一连续原文、ID 与附文一致性及版本。记录标准化偏移，不是 PDF 字节偏移。新的 search_document 必须使用独立 query，where 要与选项一致，read/resolve 需 question。已耗尽参数不能重复执行。首批、最近及部分未决锚点保留，redisplay 可恢复已见片段。
- accept 对证据集合排序并检查绑定与冲突，不依赖第一个 ID。正文校验使用完整片段，300 字符为兼容短引。局部行为判断、限定评价、扩展修改、联合子句独立记录。新增 ACTUAL_USE 与 COMPONENT_TEST 进入直接事实源，不计严格 B。严格 B 保留 claims.findings 和 high_value.collect_high_value 旧门槛，原始 grouped 仍可能阻断已拆分项。未验证的行为不得以其他主体的支持替代。
- 结构问题与事实拒绝分别保存。finish 携带部分可修复 ID 错误可触发一次同模型 corrections，不能修改已通过的项。结构完全不可解析时仍会技术退出。按事实保留成功项，记录新文本、相关锚点和新增事实。连续两轮未执行合法动作且无新增事实会停止，即使仍有未读路径。此策略有过早停止风险。

实际提示词如下。模型还会收到动态 schema 和可见片段。""")
w('~~~text\n'+Path('prompts/facts_v61.md').read_text(encoding='utf8')+'\n~~~')
w("""## 2. 零调用重放

修改前源码 SHA256 见下。旧校验按 trace 原始输出逐步取当轮可见 ID 和原文，并与 result.json 核对，顺序重建既有主张。55 个原始提议，旧拒因逐项零差异。旧代码对实际执行的搜索截取 where 的第 16 个字符之后文本，五次得到的均为字面 keyword。阶段内独立维护状态，替换校验不会改变冻结轨迹。阶段之间不能相加。""")
w(read(ROOT/'baseline.json')['source'])
replay=read(ROOT/'replay_diff.json')
table(['阶段','接纳','首拒因分布'],[(k,x['accepted'],{a:b for a,b in x.items() if a!='accepted'}) for k,x in replay['errors'].items()])
w('上表为通过含历史去重的逐项数量。完整 replay_diff.csv 含原始提议、可见集合、修复方式和累计存量。下表仅列判定发生变化的行。')
with (ROOT/'replay_diff.csv').open(encoding='utf-8-sig') as f:
    layers=['original','protocol','binding','behavior']
    table(['ID','步.项','行为']+layers,[[r['id'],r['step']+'.'+r['item'],r['kind']]+[r[k] for k in layers] for r in csv.DictReader(f) if len({r[k] for k in layers})>1])
w("""## 3. 正式结果与口径

judged 为至少一项通过，substantive 排除纯背景。strict 是旧 B 类关系，strict_works 按后续论文键去重；八份后续工作互异。extended 取严格 B 与资源复用或宽类实际使用并集，组件测试单列。mapped 为兼容 Finding 条数。重复拒绝按关系内相同类别、对象、证据集合和拒因在此前出现计；实际工具重复按执行参数计，不能识别全部同义改写。unavailable 为未执行动作数。空结果请看 unknown；empty_finish 只统计主动结束时为空的子集。墙钟为首个请求到最后响应跨度，含两阶段间隔，历史还含与旧对照交错的等待。seconds 为关系耗时之和。""")
keys=list(dict.fromkeys(k for x in metrics.values() for k in x))
table(['指标','历史 V6','本轮 V6.1'],[[k,metrics['V6'].get(k,0),metrics['V6.1'].get(k,0)] for k in keys])
w("""V6.1 接纳 10 条中，按关系、类型与锚点合并得到 8 条。第 6 条的两个锚点因 object 有值与空值重复。没有在线定点修复或 ID 自动恢复，不能把本轮无 ID 错误解释为恢复器的效果。在线冲突拒绝为零，离线重放检出一次。正式组 3 条仅未知，均为 NO_PROGRESS。新旧均无第 5 步以后新增事实，不能由八例推断应截短调查。

## 4. 逐关系总览""")
table(['ID','组','请求','停止','各步新增','提议','拒绝','事实类型','严格案例'],[[x[k] for k in ['id','version','requests','stop','delta','proposals','rejected','kinds','strict']] for i in ids for x in data if x['id']==i])
notes=[
'第 7 页 “exceled in a range of chemical tasks” 限定于化学任务。旧组填长引文未能绑定；新组直接用 S1，接纳评价。没有发生省略号自动重绑。',
'第 5 页架构遵循前作，修改仅限最后输出层。采用改为扩展，有具体原句；第 2 页联合背景保留。旧比较未复现，最后一次比较缺绑定，另有多次动作依据被拒。实际补读预训练章节、指标章节和第 7 页，第 3–5 步未新增主张。',
'第 2 页 improving performance and efficiency 旧组记为正面评价，新组仅作背景。指向第 1 页集合的肯定被拒绝合理，但并未另提第 2 页具体优势。丢失了原来的评价粒度。',
'第 5 页 We utilize ... to synthesize speech 是低承诺用途。模型三次提出实际使用，都卡在联合标记；有独立锚点但未切换。一次补读后两次把搜索工具名填成 op，未执行。不能推断官方权重。',
'第 6 页 We also tested ... 支持组件测试，不证明最终采用。第 3 页背景保留，原有成组背景部分未保留。第 5 页重训与限定比较锚点在候选池中，但实际只补读第 6 页，未看到该组关键句，未形成对应重训提议。评价及比较提议另因优势、对象不足被拒。组件测试进入事实表而非兼容视图。',
'第 9、20 页协议复用均保留，注意第 20 页音频预处理差异。旧第 9 页的同协议句不足以独立证明比较；新组未再升格。第 20 页确有比较线索，但联合标记导致比较丢失。四项实为两处协议，需归一对象后去重。',
'第 2 页列举多个系统仅支持联合背景。旧组编号混写，新组不再报编号错误，但未提供 joint 或拆分依据，两次拒绝。没有正向误升格。',
'第 13 页 ChemLLMBench [34] 与题录 ChemDFM 冲突，另处 ChemLLMBench [37] 提供旁证。旧组 unique 背景错误。离线新绑定器阻断该项。在线第 1 步缺问题，第 2 步动作名不合法，未提交该冲突句。事实表、兼容 Finding 和案例都为空，报告没有写成目标独有行为，但合法联合背景也丢失。不能声称完成了在线消歧。']
w('## 5. 逐样本证据和行动\n\n表中为模型简短调查问题、提议、系统反馈和事实净变化；不包含内部推理。主体及限定范围见模型陈述和原文，未单列的对象不补造。')
for n,s in enumerate(m["samples"]):
    i=s["id"]
    snap=read(OLD/"inputs"/(i+".json"))
    w('### '+str(n+1)+' · '+i+' · '+snap['edge']['paper']['title'])
    w('目标：'+snap['edge']['target']['title']+'。PDF `'+s['pdf']+'`，输入 `'+s['input']+'`。')
    w(notes[n])
    table(['版本','变化','类型','页','归属','对象','陈述','原文','兼容 ID','严格'],[[q[k] for k in ['version','change','kind','page','scope','object','statement','proof','finding','strict']] for q in changes if q['id']==i])
    for version in metrics:
        w('#### '+version)
        table(['步','可见 ID','请求动作','实际参数','问题','提议与拒因','错误','事实数','进展','未决'],logs[i,version])
w("""## 6. 验收与下一轮优先项

- P0：先修联合背景和单一行为的区分。原始分组不能直接当成任何行为的联合归属，也不能导致所有未写 joint 的背景都消失。反馈应提供可核查的拆分子句和锚点。用第 4、7 类合成例验证。
- P0：统一 next.op、where、query、question 的动态条件约束和定点修复。当前 schema 的可选字段与运行时对问题的要求存在落差。无效动作连续两次即结束会丢失证据。对尚有明确替代路径的问题允许自主改选。
- P0：对象规范化、主体冲突和跨句支持仍依赖局部规则。别名覆盖有限，未实现通用指代链；采用和扩展的跨句补充仅支持有限显式同名情形。优先用同一批原文盲核，独立检查扩展、实际用途、受益对象和限定范围。不可把对照中消失的标签一律当作错误。
- P1：为提议级重复增加跨轮反馈，区分排除假设与读到新文本。当前重复统计对改写对象敏感。旧版缺少同等未决问题埋点。第 8 条需验证冲突隔离与其他背景同时保留。第 2、3、4、6 条仍有证据丢失，暂不扩大。
- 上游只读复查：历史身份工具 AUTH_REQUIRED；Mobile GUI 的 DOI、OpenAlex、arXiv、Semantic ID 缺失，唯一候选 reference_unresolved。91 个新线索有 28 个冻结结果（26 无全文，2 未确认参考），另 63 个不在冻结样本，具体淘汰理由 unknown。建议保存每条过滤与替代来源状态。没有重新探测这些服务。

## 7. 测试、复现与回退

常规 pytest 仍在 tests/test_recall.py 导入 build_profile 时收集失败，未改旧测试。短路径排除该模块后，改造前 92 通过，最终 112 通过。新增测试为合成边界，不能代替真实语义金标。运行目录 outputs/v61-ds1017-01。保留原始日志及 SQLite 在本地，避免上传 inputs、数据库、长响应或 .env。

~~~powershell
.venv/Scripts/python tools/replay61.py
.venv/Scripts/python -m pytest -q --ignore=tests/test_recall.py --basetemp=data/new61test
.venv/Scripts/python tools/run61.py dry-run
# 以下三行仅供另获授权的模型执行；已完成结果跳过，resume 是中断恢复选择
.venv/Scripts/python tools/run61.py smoke
.venv/Scripts/python tools/run61.py quick
.venv/Scripts/python tools/run61.py resume
# 离线重算指标和本文
.venv/Scripts/python tools/handoff61.py
~~~

一般 CLI 用 HARNESS_VERSION=V6.1；回退设为 V6 并新建运行 ID。不要清除原预算账本。冻结签名变化后不应混合旧成绩。""")
doc='\n\n'.join(out)+'\n'
assert 'sk-ws-' not in doc
for filename in ('report.md','ScholarLens_V6_1_Analysis_Handoff.md'):
    (ROOT/filename).write_text(doc,encoding='utf8')
