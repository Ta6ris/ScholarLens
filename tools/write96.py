from base96 import *
import csv
m=read(root/'metrics.json')
rows=list(csv.DictReader((root/'pairs.csv').open(encoding='utf-8-sig')))
names=['V9.6','Direct 完整材料','ReAct','Planner','ReAct 同篇','仅初始材料','固定追加阅读','普通历史记忆','无提交反馈']
body="""# ScholarLens V9.6 评测

模型 deepseek-v4.1-flash-1017。俞凯，上交大，2015–2026 年，指定三个方向的作品，每篇选 20 条。重建检索和预览时仅导入公开 HTTP 响应。无工具 Direct 未提交可核查引用，覆盖 0/60，分类及忠实度无分母。

## 实验边界

- 共享本轮消歧、检索图谱、候选卡、定位器和身份工具。完整系统、ReAct、Planner 分别排序并提名学者，比较共享基础设施上的端到端策略。未测试独立开放网络搜索。排序输出不传给阅读器。Planner 另有全局计划。
- 其余组复用完整系统选篇和身份材料。Direct 一次性看到锚点和至多四个相关页面的前 95 个片段，并非整篇 PDF。仅初始材料组只有首轮上下文。各多轮组上限八轮。相同请求按摘要复用。三个消融首轮响应逐篇相同。固定策略在请求扩读时提供固定上下文并结案，普通历史用原始回复替代调查摘要，去反馈仍保留最终 ID 门槛。
- 先冻结 187 条可排序关系，独立读 PDF 搜索片段与锚点页生成标签。评审按事实摘要去重、隐藏组名、独立请求。调查和评测使用同一模型，仍有共同偏差。评测排除无可回查标签的意图样本。只代表可排序池。非人工金标准。
- 高价值包括明确采用、实际扩展和具体正面评价。通过需同时满足原文、绑定、陈述、意图、归属和高价值复核。A 还需知名作者凭据，不能保证独立性。严格命中要求参考同篇且至少一种相同高价值意图。意图全对按标签集合，F1 按标签微平均。原始绑定按去重的模型提交检查 ID 和原文，语义忠实按最终事实统计。扩读支持数指至少引用一个新增片段且通过复核的事实，不能等同因果净增。
- [逐篇记录](pairs.csv) · [汇总](metrics.csv) · [参考锁](silver.lock.json) · [盲审](audit/) · [轨迹](full/turns/)

"""
for part,title in zip(['all','common',1,2,3],['全池','各组共同选中','StateNet','F5-TTS','META-GUI']):
    body+='\n## '+title+'\n\n|组|篇|选中参考高价值|预测→通过(A)|严格命中/分母|意图全对|F1 %|原始绑定 %|语义忠实 %|扩读篇|新增片段支持事实|轮数|\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n'
    for q in m:
        if q['scope']==part:
            body+='|'+names[arms.index(q['arm'])]+'|'+('{N}|{selected_H}|{high_predictions}→{verified}({A})|{correct_H}/{H}|{exact}/{eligible}|{micro_F1}|{raw_rate}|{faith_rate}|{expanded}|{added}|{rounds}|\n').format(**q)
d={a:{q['rank']:q for q in rows if q['arm']==a} for a in arms}
for a in ['initial','planning','direct','feedback','memory','matched_react']:
    print(a,[(k,sum(d['full'][i][k]>q[k] for i,q in d[a].items()),sum(d['full'][i][k]<q[k] for i,q in d[a].items())) for k in ['valid_h','match','exact']])
print([(q['rank'],q['title'][:30],q['verified_high']) for q in d['full'].values() if q['valid_h']=='1' and d['initial'][q['rank']]['valid_h']=='0'])
(root/'REPORT.md').write_text(body,encoding='utf8')

