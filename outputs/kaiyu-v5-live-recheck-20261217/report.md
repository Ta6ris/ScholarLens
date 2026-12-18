# 俞凯学术影响力调研

研究对象为Shanghai Jiao Tong University的 俞凯（Kai Yu）。调查范围为 2005 至 2026 年，运行编号为 `kaiyu-v5-live-recheck-20261217`。

主页共解析 0 条论文记录。OpenAlex 作者档案未唯一绑定。 [公开主页](https://x-lance.sjtu.edu.cn/~kaiyu/)

## 摘要

入选 1 篇代表作，冻结 1 条目标—后续论文关系。本轮尝试 1 条关系，取得 1 条对应的匹配版全文，定位 1 条正文或表格引用并核实 1 条分类。A 类覆盖 0 篇，B 类覆盖 0 篇，交叉 0 篇，合计 0 篇独立引用论文。

## 代表作概览

候选排序结合被引、近期引文趋势、主页归属、论文类型和开放入口，并考虑研究方向覆盖与成熟论文的入选机会。排序服务于调查取样。完整取舍见 [代表作候选排序](representative_ranking.json)。

### F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching

固定代表作实验输入

experiment\_input

共获得 1 条去重候选，抽取 1 条，尝试 1 条并取得 1 条全文。定位到正文 1 条关系，表格 1 条关系，二者可重叠。

**贡献依据（摘要摘录）** This paper introduces F5-TTS, a fully non-autoregressive text-to-speech system based on flow matching with Diffusion Transformer (DiT). Without requiring complex designs such as duration model, text encoder, and phoneme alignment, the text input is simply padded with filler tokens to the same length as input speech, and then the denoising is performed for speech generation, which was originally proved feasible by E2 TTS. However, the original design of E2 TTS makes it hard to follow due to its slow convergence and low robustness. To address these issues, we first model the input with ConvNeXt to refine the text representation, making it easy to align with the speech. We further propose an inference-time Sway Sampling strategy, which significantly improves our model’s performance and efficiency. This sampling strategy for flow step can be easily applied to existing flow matching based models without retraining. Our design allows faster training and achieves an inference RTF of 0.15, which is greatly improved compared to state-of-the-art diffusion-based TTS models. Trained on a public 100K hours multilingual dataset, our F5-TTS exhibits highly natural and expressive zero-shot ability, seamless code-switching capability, and speed control efficiency. We have released all codes and checkpoints to promote community development, at https://SWivid.github.io/F5-TTS/ .。 摘要来源

**可量化影响** · 总被引 771 次，年均 385.5 次，领域加权引用影响力 102.32，归一化被引百分位 100.0%。采集时间 2026-12-15T12:51:39+00:00。 [OpenAlex](https://openalex.org/W4412945617)

来源年度被引次数为 2024 年 11、2025 年 192、2026 年 568。运行年份为采集时累计值。

本次候选的发表年份分布为 2026 年 1。

**学术传播与同行认可**

- 其他用途 · 背景引用 1 条。[E-04a6c98722e0](#E-04a6c98722e0)

已核查材料尚无满足本轮证据标准的扩展、独立性能验证或明确肯定。

## A 类 · 领域知名学者或重要团队的正向引用

本轮已核查的正文与公开身份资料中，尚未找到同时满足两项条件的案例。

## B 类 · 后续研究的实质性正向影响

### 明确正面评价

本轮已核查材料中尚未验证这类证据。

### 方法采用

本轮已核查材料中尚未验证这类证据。

### 方法扩展

本轮已核查材料中尚未验证这类证据。

## 过滤与未知情况

已核验的非正向分类（同一关系可有多项）包括 背景引用 1 条、负面引用 0 条、基线比较 0 条、数据集复用 0 条、性能验证 0 条。

有 0 条关系的已定位片段均归入非正向类别。其他已分类关系仍可能包含用途未定的片段，按原文片段分别记录。

已取得全文但用途或归属尚需复核 0 条，未取得可查全文 0 条。重要身份线索待核实 0 条。 [待复核清单](review_queue.csv)

共登记 10 条论文作者记录，核验 0 条身份，确认 0 条公开头衔或任职记录。候选中核验的重要学者 0 人、团队 0 个。 [人物档案](important_people.json) · [团队档案](important_teams.json) · [作者核验表](identity_evidence.csv)

## 证据、典型案例与限制

证据详情按目标—后续论文关系编号。报告中的未定位或待复核关系仍受可查材料和抽样范围约束。PDF 页码从 1 起。 [完整证据表](evidence.csv)

<a id="E-04a6c98722e0"></a>

### E-04a6c98722e0 · OmniVoice: Towards Omnilingual Zero-Shot Text-to-Speech with Diffusion Language Models

目标论文 F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。VERIFIED · 背景引用。 分类来源 llm。
The sentence 'current research primarily adheres to two paradigms: autoregressive ... and non-autoregressive (NAR) models \[12, 13, 14\]' includes F5-TTS among the NAR citations, but does not elaborate on its specific merits. The sentence 'NAR models offer advantages in both inference speed (via parallel decoding) and robustness (owing to bidirectional context) \[12, 14, 15\]' applies to NAR models generally, not uniquely to F5-TTS.

参考条目第 5 页，匹配方式为 `arxiv_id`。

> ch primarily adheres to two paradigms: autoregressive (AR) \[3, 4, 5, 6, 7, 8, 9, 10, 11\] and non-autoregressive (NAR) models \[12, 13, 14\].

背景引用，PDF 第 1 页，1. Introduction，片段 `S-021751a042d8`。 [公开 PDF](https://www.isca-archive.org/interspeech_2026/zhu26e_interspeech.pdf)

> NAR models offer advantages in both inference speed (via parallel decoding) and robustness (owing to bidirectional context) \[12, 14, 15\].

背景引用，PDF 第 1 页，1. Introduction，片段 `S-410ccea17548`。 [公开 PDF](https://www.isca-archive.org/interspeech_2026/zhu26e_interspeech.pdf)

## 调研覆盖与样本限制

- 候选名额填充率 20.0%，全文获取率（尝试关系） 100.0%，定位率（已取得全文） 100.0%，分类完成率（已定位） 100.0%。台账按目标—后续论文关系统计，候选名额填充率基于本轮样本配额。
- 匹配参考条目后未找到引用 0 条，定位成功但用途未定 0 条，参考条目尚未确认 0 条。
- 正文未获取 0 条，需人工复核 0 条，抽样后尚未尝试 0 条。 [覆盖统计](coverage.json)
- 每篇候选最多 5 条，以被引数、开放入口或方向相关性和固定随机种子 42 抽样。全文尝试跨代表作轮转安排，优先检查已知开放版本。数据库索引、同年发表或预印本版本差异会影响覆盖。
- PDF 多栏、断行、同一作者同年发表、组引及缩略题名都可能造成漏定位或错误归属。缺页或未定位记录保留未知状态。规则判定偏向识别明确句式，可能漏掉跨句、委婉评价与同段多个作用。 [人工复核清单](review_queue.csv)
- 同一后续论文的多处正文证据按关系聚合，各标签可重叠。署名重合或同名未消解的条目应谨慎用于同行认可结论。
- 本轮启用了模型。无效、缺失或低置信模型输出保留待复核。短引须匹配对应 PDF 片段。
- Unpaywall 需要联系邮箱，本轮未启用。
- 年均被引以发表年至运行年间的自然年数为分母。跨领域或跨年代比较需结合索引范围与归一化口径。 [指标明细](impact_metrics.json)

完整来源、补查和停止过程可回查。 [引用关系与证据探索](explore.html) · [请求索引](raw_sources.jsonl) · [Agent 决策](agent_decisions.jsonl) · [一致性校验](validation.json)

## 研究架构实验

V5 · C 层。按 Work 归并后有 1 篇，严格正向论文 0 篇，其中独立性已确认 0 篇。 [研究评测与实体索引](research_evaluation.json)

## 自主调查补充记录

在 1 条调查关系中，0 条含资源复用，0 条含基线重训。两者可重叠，不自动计入严格正向论文数。详见 [逐项主张](impact_claims.jsonl) 与 [调查轨迹](research_traces.jsonl)。自主模式的置信字段为流程等级（初核 0.8，独立复核 0.9），未经概率校准。
