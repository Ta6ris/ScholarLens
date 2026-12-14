# CitationScope 三项重点的完成情况

本说明以俞凯教授的正式调研 `kaiyu-core` 和同样本 Qwen 复算 `kaiyu-core-qwen` 为例。系统先找出值得研究的代表作，再确认哪些学者和团队引用了它们，最后进入后续论文核查作者具体说了什么、做了什么。

## 1. 识别代表作

**已实现学者消歧、候选排序和贡献溯源。**

1. **确认学者和候选论文。** 读取学者主页的论文列表，核对 OpenAlex 作者档案中的姓名、机构及论文记录。配置了 ORCID 时也会用它比对。已确认的作者档案用于补充发表记录，部分主页论文用 Crossref 补齐元数据。[学术数据与消歧](src/citationscope/scholarly.py)
2. **给候选计算分数。** 总被引和年均被引使用对数缩放，减少少数高被引论文对排序的影响。评分还考虑最近三个完整年份中可用的引文数据、归一化被引百分位、主页收录及论文类型、开放全文入口和摘要中的贡献表述。摘要中的 “we propose” 等措辞作为贡献线索，评分文件记录每项权重和来源。[候选评分](src/citationscope/discovery.py)
3. **确定名单和贡献出处。** 新调研可让模型在短名单中给出选择理由。模型建议不可用时，按分数选取，并优先覆盖尚未纳入的方向和较早的工作。人工可通过 `representative_overrides` 指定保留理由。已选论文的贡献用归档摘要、出版方或预印本摘要补齐，必要时读取 PDF 摘要。[选择逻辑](src/citationscope/discovery.py) · [贡献来源提取](src/citationscope/contributions.py)

| 本轮代表作 | 这篇论文主要做了什么 | 复算排名 |
| --- | --- | ---: |
| F5-TTS | 提出基于流匹配与扩散 Transformer 的语音合成系统，并设计推理时的采样策略 | 1 |
| ChemDFM | 用化学文献和化学指令训练面向化学领域的大语言模型 | 2 |
| The Hidden Information State Model | 用部分可观测马尔可夫决策过程处理口语对话中的不确定性 | 12 |

本轮沿用之前选出的三篇论文，便于对照同一批引用。第三篇在新版排序中位列第 12，保留它也有助于覆盖较早的对话系统方向。[排序明细](outputs/kaiyu-core/ranking_recomputed.json) · [贡献摘要与来源](outputs/kaiyu-core/representative_contributions.json)

## 2. 识别重要引用者和研究团队

**已实现从后续论文署名追到公开身份，并把身份线索用于安排全文阅读。**

1. **建立候选作者索引。** 通过 OpenAlex、Semantic Scholar 等来源检索代表作的后续引用，按 DOI、论文标识或题名去重。对每篇候选记录作者姓名、署名顺序、机构及可用的 OpenAlex ID、ORCID 等标识。[检索与去重](src/citationscope/scholarly.py) · [候选作者索引](outputs/kaiyu-core/candidate_author_index.json)
2. **核对学者。** 配置文件提供姓名变体和官方档案入口。程序检查网页是否有对应姓名与荣誉原文，再用机构和作者标识核对论文署名。遇到相同姓名对应多个索引身份时，未匹配的条目进入待复核。对少数多次署名且有 ORCID 的作者，也会查找公开荣誉线索并留待第三方核验。[核验来源配置](configs/kaiyu_public_sources.json) · [身份核验代码](src/citationscope/research_profiles.py)
3. **核对团队并安排阅读。** 程序检查官方项目页能否对应候选论文的 arXiv 编号，并保存出处、摘录和核验时间。自适应运行会结合已核实身份、全文可用性、题名或摘要中的技术线索以及已有核查结果调整顺序。同样本复算沿用冻结的阅读名单。[团队匹配](src/citationscope/research_profiles.py) · [候选优先级](outputs/kaiyu-core/candidate_priorities.json)

| 本轮已核实 | 找到的公开依据及论文关联 |
| --- | --- |
| Jianfeng Gao | Microsoft Research 档案支持其 IEEE Fellow 身份。他署名的候选包括《Deep Reinforcement Learning for Dialogue Generation》 |
| Dan Jurafsky | MacArthur 基金会档案支持其 Fellow 身份。他也是上述论文的共同作者 |
| Qwen Team | 官方项目页关联 Qwen2.5-Omni 和 Qwen3-Omni 的技术报告 |
| FunAudioLLM / CosyVoice | 官方项目页关联 CosyVoice 3 论文 |

这些结果回答了「谁参与了引用论文」。判断是否存在正面评价或技术采用，还需要核查论文原文。同名身份尚未消解的记录继续留在待复核清单中。[学者档案](outputs/kaiyu-core/important_people.json) · [团队档案](outputs/kaiyu-core/important_teams.json)

## 3. 进入正文辨别引用用途

**已实现参考文献匹配、正文定位、用途判断和证据回查。**

1. **从参考文献找到引用位置。** 用 PyMuPDF 按页提取文本和章节，先以 DOI、arXiv ID 或题名与作者信息匹配参考文献。再按编号如 `[25]`、编号范围或作者年份如 `Chen et al., 2024c` 定位正文。表格行单独标记，保存表题和页码。[PDF 解析](src/citationscope/fulltext.py) · [引用定位](src/citationscope/locator.py)
2. **先用规则筛查，再按需深读。** 对性能表中的对照行和正文中的明确线索，规则可先给出可回查的判断。对疑似采用、扩展或评价的正文，从引用句扩读到所在段落，再选取相关方法、实验或讨论小节。启用 Qwen 等模型时，把这些文本和代表作的贡献一起交给模型，要求它返回判断类别、引用方做了什么及原文短引。[规则与扩读](src/citationscope/analysis.py) · [模型提示词](prompts/citation_analysis.md)
3. **核对模型判断。** 程序检查短引是否逐字出现在对应片段、是否含有引用标记，以及页码和章节能否复现。正向判断还要说明具体贡献与引用方行为。多篇论文共用一个引用标记时，当前校验会拦下需要明确归属的判断。报告用证据编号串联短引、位置和 PDF 版本。[证据校验](src/citationscope/evidence_validator.py)

| 重点用途 | 判定依据 | 本轮效果 |
| --- | --- | --- |
| 明确正面评价 | 作者直接肯定目标论文的贡献 | **核实 1 条。** 一篇综述在第 20 页用 “pioneers” 评价 ChemDFM 在化学领域专用语言模型方面的贡献 |
| 方法采用 | 后续论文明确记录实际使用了前作的具体方法 | **尚未核实。** CosyVoice 3 的第 9 页明确说采用了 DiT 骨干，同时引用了两篇论文。它对 F5-TTS 的明确证据来自基准比较 |
| 方法扩展 | 后续论文说明以哪项原方法为基础，以及改动了什么 | **尚未核实。** 本轮样本里的可查原文未提供足够依据 |

本轮在 45 条候选关系中核查了 **20 条**，其中 **19 条定位到正文或表格**，**11 条核实了引用用途**，另有 **9 条待复核**。11 条包括 6 条基准比较、4 条背景引用和 1 条明确正面评价。与初版对照，同一批 PDF 的定位数从 11 条增至 19 条，核实分类从 2 条增至 11 条。数字反映核查覆盖，分类准确率仍待人工标注评估。[真实案例](outputs/kaiyu-core/manual_audit.md) · [证据表](outputs/kaiyu-core/evidence.csv) · [覆盖统计](outputs/kaiyu-core/coverage.json)

**Qwen 复算的实际分工。** 同样本复算只对 3 条经过筛选的候选调用 Qwen。模型对 ChemDFM 的正面评价和另一条背景引用通过校验，对 CosyVoice 3 的方法采用判断因组引归属不清被拒绝。Qwen 版共核实 11 条关系，其中 9 条来自规则、2 条来自模型。本轮实际核实了正面评价，方法采用和扩展仍待更多明确语境验证。[Qwen 报告](outputs/kaiyu-core-qwen/report.html) · [逐条校验日志](outputs/kaiyu-core-qwen/model_validation.jsonl) · [人工评估状态](outputs/kaiyu-core/evaluation.json)
