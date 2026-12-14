# CitationScope 高价值证据优化与新样本审计

## 重新选出的代表作

本次使用 `kaiyu_fresh_impact.json` 从俞凯主页与学术索引的原始响应重建候选池、排序并抽样。首次选文走加权规则，保留方向覆盖与成熟论文配额。配置排除了旧核心样本中的 F5-TTS、ChemDFM 和 The Hidden Information State Model 及其已知版本。新选作品为 MMAR（2025，音频推理基准）、SciEval（2024，科学研究能力评估基准）和 Towards Universal Dialogue State Tracking（2018，提出通用跟踪器 StateNet）。每篇独立取 15 条引文候选。后续复算只冻结这次新发现的关系和 PDF。 [配置](configs/kaiyu_fresh_impact.json) · [代表作排序](outputs/kaiyu-impact-new/representative_ranking.json) · [引文检索](outputs/kaiyu-impact-new/citation_search.json)

## 基线审计和修改

旧 `kaiyu-core` 与 `kaiyu-core-qwen` 样本中，Qwen 团队的技术报告支持基线比较。署名 Jianfeng Gao 或 Dan Jurafsky 的已分析关系只有背景或用途待定证据。唯一的明确评价来自 ChemDFM 的综述，未同时满足重要身份条件。CosyVoice 3 原文 “we adopt the recent diffusion transformer (DiT) [25,44] as the backbone” 中两个来源共享归因。历史 Qwen 提议的 `METHOD_ADOPTION` 因 `invalid_attribution` 被拒绝，程序保留独立的基线比较。 [旧身份档案](outputs/kaiyu-core-qwen/important_people.json) · [旧案例原文](outputs/kaiyu-core-qwen/report.md#E-934af4fff9c7) · [旧模型判定](outputs/kaiyu-core-qwen/model_validation.jsonl)

| 模块 | 实际改动 |
| --- | --- |
| 代表作和调度 | 增加按论文标识排除已调查作品的配置。调度增加题名或型号的直接关联信号，提高已核验身份和技术线索的权重，并保留按代表作平衡及普通候选路径。 |
| 正文扩读 | 初读后查看段落，必要时查看小节和其他技术章节。可从多文献并列句中提取拥有单独引用锚点的完整分句。组引自身仍受严格归属限制。保留已由规则证实的结果，即使模型超时。 |
| 身份与团队 | 将公开人物身份绑定至同一引用关系的具体署名。在限定范围内查机构主页、专业学会名录、ORCID 线索和项目官方报告。保留身份原文、时间与存档。 |
| A/B 数据和验收 | 两类结果共享关系编号和原文判定编号。A 类额外绑定身份依据。验证器回查 PDF 和身份存档、报告锚点与独立论文计数。 |
| 报告和评估 | HTML 与 Markdown 各列 A 类、B 类、过滤、未知和覆盖。证据浏览页支持按 A/B 筛选。人工评估接入 B 类正式证据，并兼容旧产物。 |

修改实现见 [选文](src/citationscope/discovery.py) · [调度及分类](src/citationscope/analysis.py) · [定位](src/citationscope/locator.py) · [身份核验](src/citationscope/research_profiles.py) · [A/B 模型](src/citationscope/high_value.py) · [校验](src/citationscope/evidence_validator.py) · [报告](src/citationscope/reporting.py)。

## 同一批新样本对照

从改动前代码 `1e65e54` 启动规则分支，用本次新选的 20 条关系和本地 PDF 做代码基线。核心复算沿用这 20 条关系，两轮中有 19 对 PDF 哈希一致，另一条均未通过版本校验。新版同样本启用 Qwen，因此下表综合反映代码和模型差异。另用新版调度在 45 条候选内重新安排全文，并记录模型服务的实际返回结果。旧选文的运行仅用于历史问题分析。 [改动前代码输出](outputs/kaiyu-impact-code-baseline/coverage.json) · [新版同样本](outputs/kaiyu-impact-verified/coverage.json) · [自适应补查](outputs/kaiyu-impact-adaptive/coverage.json)

| 指标 | 改动前规则，同样本 | 新版 Qwen，同样本 | 新版自适应补查 |
| --- | ---: | ---: | ---: |
| 候选 / 尝试关系 / PDF | 45 / 20 / 19 | 45 / 20 / 19 | 45 / 20 / 19 |
| 正文或表格定位 | 14 | 14 | 13 |
| 核验分类 / 待复核 / 全文未核实 | 2 / 17 / 1 | 4 / 15 / 1 | 4 / 15 / 1 |
| 明确正面评价 / 方法采用 / 方法扩展 | 0 / 0 / 0 | 2 / 0 / 0 | 1 / 0 / 0 |
| A 类 / B 类 / 去重后论文 | 原版无此结构 | 1 / 2 / 2 | 1 / 1 / 1 |

## 已确认案例及剩余边界

- **A 类和 B 类共同证据 `E-b3e1b5948879`。** Jianfeng Gao 参与署名的 *Neural Approaches to Conversational AI* 在 PDF 第 43 页将 “more scalable with the domain size” 明确用于 Ren 等提出的 StateNet。原句并列两个方法，扩读提取的独立分句同时保留了 StateNet、Ren 等人的引文锚点和可扩展性评价。Microsoft Research 公开档案提供 Gao 的 IEEE Fellow 身份依据及采集时间。报告将评价归于引用论文。 [正文与身份合并案例](outputs/kaiyu-impact-verified/report.html#A-E-b3e1b5948879-F-104239db9f19) · [机构档案](https://www.microsoft.com/en-us/research/people/jfgao/)
- **B 类证据 `E-8cdb5ad5c15d`。** 另一个综述在 PDF 第 20 页称 SciEval 的一个子集是少数能反映所述能力的基准。确认的是该子集在引用论文所讨论条件下的评价。 [正文证据](outputs/kaiyu-impact-verified/report.html#B-E-8cdb5ad5c15d-F-156a6c19429f)
- **团队核验 `E-663a2c928ff9`。** 自适应运行验证了 Xiaomi MiMo Audio Team 官方项目页所发布的技术报告与对应引用论文。团队关联触发优先级提升。对应正文尚未确认三类正向用途，因此它没有进入 A 类。 [官方项目](https://github.com/XiaomiMiMo/MiMo-Audio) · [团队档案](outputs/kaiyu-impact-adaptive/important_teams.json) · [调度记录](outputs/kaiyu-impact-adaptive/agent_decisions.jsonl)

同样本新版有 4 次 Qwen 结构化响应。自适应补查的 5 次模型请求均超时，独立规则证实的 StateNet 评价仍被保留。对方法采用和扩展，现有实现通过了归因与过滤回归测试，已取得的真实样本仍缺少足够证据。不同 OpenAlex 标识和机构线索无法相互确认时，身份保持待复核。 [同样本模型结果](outputs/kaiyu-impact-verified/model_validation.jsonl) · [补查统计](outputs/kaiyu-impact-adaptive/coverage.json)

人工标注表冻结了正面评价、组引、背景引用、身份核验和团队发布样本。9 条均待独立人工标注，Precision、Recall、F1 和身份准确率当前为 `null`。报告中的覆盖和通过计数来自原始运行。 [标注样本](evaluation/kaiyu_fresh_impact_annotations.csv) · [评估输出](outputs/kaiyu-impact-verified/evaluation.json)

## 复现入口

```powershell
citationscope --config configs/kaiyu_fresh_impact.json --run-id kaiyu-fresh-local run
citationscope --run-id kaiyu-fresh-check --reuse-from kaiyu-impact-new --same-sample --cache-only run
python -m citationscope.evaluation outputs/kaiyu-impact-verified evaluation/kaiyu_fresh_impact_annotations.csv --impact
python -m pytest -q
```

复算依赖此前运行的本地 SQLite 与文献归档。当前代码的 21 项测试通过，真实导出运行通过版本哈希、PDF 位置、身份链接和计数一致性校验。 [代码基线检查](outputs/kaiyu-impact-code-baseline/validation.json) · [同样本校验](outputs/kaiyu-impact-verified/validation.json) · [自适应校验](outputs/kaiyu-impact-adaptive/validation.json)
