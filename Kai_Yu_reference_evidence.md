# 俞凯教授核心代表作与高价值引用证据核查

> 用途：ScholarLens 学者引用调研 Agent 的独立参考证据集，用于核查代表作识别、后续文献召回、引用语义分类、学者身份核验和原文证据忠实度。
>
> 本文整理自 2026 年 12 月 17 日的定向文献调研结果，非自研 Agent 的原始运行输出。此次整理沿用前次调研中的文献链接与判断，未重新逐条联网核验。

## 1. 调研对象与范围

- 目标学者：俞凯（Kai Yu），上海交通大学，X-LANCE 实验室。
- 学术主页：[个人主页](https://x-lance.sjtu.edu.cn/~kaiyu/)；[上海交通大学教师主页](https://www.cs.sjtu.edu.cn/jiaoshiml/yukai.html)；[Google Scholar](https://scholar.google.com/citations?user=APssqUMAAAAJ)。
- 选取依据：技术代表性、研究方向覆盖、后续实质影响及公开证据可获取性；并非严格按引用次数排序的前五篇。
- 调查方向：目标论文发表后被哪些论文引用、如何被评价或使用，而非目标论文自身参考文献。

| ID | 代表作 | 发表 | 核心贡献 |
|---|---|---|---|
| P01 | [Towards Universal Dialogue State Tracking（StateNet）](https://aclanthology.org/D18-1299/) | EMNLP 2018 | 通用槽位建模、参数共享及对话状态追踪的可扩展性 |
| P02 | [LGESQL: Line Graph Enhanced Text-to-SQL Model with Mixed Local and Non-Local Relations](https://aclanthology.org/2021.acl-long.198/) | ACL 2021 | 利用线图建模数据库 Schema 关系及拓扑结构 |
| P03 | [META-GUI: Towards Multi-modal Conversational Agents on Mobile GUI](https://aclanthology.org/2022.emnlp-main.449/) | EMNLP 2022 | 移动 GUI 任务型对话范式、模型与交互数据集 |
| P04 | [SciEval: A Multi-Level Large Language Model Evaluation Benchmark for Scientific Research](https://arxiv.org/abs/2308.13149) | AAAI 2024 | 多学科、多层次科学大模型评测基准 |
| P05 | [F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching](https://aclanthology.org/2025.acl-long.313/) | ACL 2025（2024 年预印本） | 基于 Flow Matching、DiT 的零样本语音生成及 Sway Sampling |

## 2. 高价值证据分类标准

| 标签 | 含义 | 判断标准 |
|---|---|---|
| A | 知名学者正向引用 | 学者身份可核验，且其参与的引用论文存在正面评价或实质性采用；纯基线比较单列 |
| B1 | 明确正面评价 | 原文明确肯定具体技术贡献、优势或价值 |
| B2 | 方法直接采用 | 后续工作实际使用原方法或模型，实验性复用须单独注明 |
| B3 | 方法扩展 | 在原方法基础上进行修改、优化、迁移或能力扩展 |
| B4 | 资源复用 | 实际使用数据集、代码、模型资源或评测体系 |
| C | 普通引用 | 背景介绍、单纯比较、文献罗列或无明确正向证据 |
| U | 证据不足 | 全文、引用用途或身份尚未核实 |

A 与 B 类可重叠。知名学者出现在共同作者名单中，不代表其个人作出了明确评价。身份荣誉应区分调查时点与引用发表时点；同一引用论文不得因多名知名作者重复统计。共同作者自引与独立第三方引用应分开记录。

## 3. 逐篇代表作与引用证据

### P01 — StateNet

核心影响：通用对话状态追踪、模型可扩展性、跨领域迁移。

#### E01 — Neural Approaches to Conversational AI（2019）

- 作者：Jianfeng Gao、Michel Galley、Lihong Li。
- 类型：**A + B1**。
- 重要引用者：高剑峰（Jianfeng Gao），微软 Technical Fellow、IEEE / ACM / ACL Fellow（调查时点身份）。[微软官方主页](https://www.microsoft.com/en-us/research/people/jfgao/)。
- 原文位置：§4.3.2 Dialogue State Tracking。
- 原文短引：“more scalable with the domain size (number of slots and number of slot values).”
- 分析：综述明确肯定 StateNet 随领域、槽位及候选值规模增长时的可扩展性，属于针对核心贡献的正面评价，而非方法采用。
- 来源：[引用论文全文](https://arxiv.org/html/1809.08267v3)。

#### E02 — Domain Transfer in Dialogue Systems without Turn-Level Supervision（2019）

- 作者：Joachim Bingel et al.，包括 Isabelle Augenstein。
- 类型：**A + B1 + B2 + B3**。
- 重要引用者：Isabelle Augenstein，哥本哈根大学教授、ELLIS Fellow、丹麦皇家科学与文学院成员（调查时点身份）。[学者主页](https://isabelleaugenstein.github.io/)。
- 原文位置：§2 Baseline Architecture。
- 原文短引：“Our proposed model is based on StateNet”；“make the architecture a natural choice for domain transfer experiments”。
- 分析：研究明确以 StateNet 为基础，修改 GRU 状态更新方式，保留槽位和值的向量化建模，引入策略梯度强化学习以实现缺少轮次级监督的跨领域迁移。
- 来源：[引用论文全文](https://arxiv.org/html/1909.07101v1)。

**结论：** 两类高价值证据均已确认。E02 是兼具知名学者参与、技术认可、架构采用和扩展的重点核查样本。

### P02 — LGESQL

核心影响：数据库图关系建模、跨语言及跨领域 Text-to-SQL 迁移。

#### E03 — Ar-Spider: Text-to-SQL in Arabic（2024）

- 类型：**B1 + B2 + B3**。
- 原文位置：§4 Models。
- 原文短引（有省略）：“we have selected LGESQL ... as the most suitable Spider models for this experiment.”
- 分析：将 LGESQL 与 S²SQL 用于阿拉伯语 Text-to-SQL 研究，并引入 Context Similarity Relationship（CSR）机制，改进跨语言关系建模。
- 论文报告数值：LGESQL 阿拉伯语准确率 65.57%，CSR 带来 1.06 个百分点提升；具体实验设置须以原表为准。
- 来源：[引用论文全文](https://arxiv.org/html/2402.15012)。

#### E04 — Assessing the Utility of Text-to-SQL Approaches for Satisfying Software Developer Information Needs（2024）

- 类型：**B2（实验性采用）**。
- 原文位置：§3.3 Text-to-SQL Method 3: LGESQL。
- 原文短引：“For our experiments, we decided to evaluate LGESQL with Glove word embeddings”。
- 分析：将 LGESQL 纳入五种代表性方法，在通用和软件工程专用数据集上开展训练与评测。属于方法的实验性复用，不代表后续新方法以 LGESQL 为骨干，也不能将综合实验收益归功于 LGESQL。
- 来源：[引用论文全文](https://link.springer.com/article/10.1007/s10664-023-10374-z)。

**结论：** 方法采用与跨语言扩展证据明确；尚未确认满足院士/Fellow 身份与正向引用语境双重条件的证据。*Graph Neural Networks for Databases: A Survey*（IJCAI 2025）可作为进一步核查候选，但不计入已确认的 A 类证据。

### P03 — META-GUI

核心影响：移动 GUI 智能体方法、公开交互数据及评测协议。

#### E05 — AutoDroid: LLM-powered Task Automation in Android（ACM MobiCom 2024）

- 类型：**知名学者团队参与 + B2（baseline_retraining，实验性复用）**；严格 A 类不直接确认。
- 重要引用者（调查时点身份）：
  - 张亚勤（Ya-Qin Zhang）：中国工程院外籍院士、IEEE Fellow。[清华主页](https://air.tsinghua.edu.cn/en/info/1044/1172.htm)。
  - 刘云浩（Yunhao Liu）：中国科学院院士、ACM / IEEE / CCF Fellow。[清华主页](https://people.gix.tsinghua.edu.cn/yunhao/)。
  - 刘云新（Yunxin Liu）：IEEE Fellow。[清华主页](https://air.tsinghua.edu.cn/en/info/1046/1193.htm)。
- 原文位置：§6.1 Experimental Setup，正式论文第 552 页。
- 原文短引：“META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks. We train it on the MoTiF [3] dataset.”
- 分析：原方法被重新训练并迁移至 MoTiF 数据集，体现实质性实验复用。但 AutoDroid 自身架构并非建立在 META-GUI 上，且此处不构成院士个人赞扬或明确技术认可。
- 来源：[引用论文全文（PDF）](https://www.microsoft.com/en-us/research/uploads/prod/2024/07/mobicom24-autodroid.pdf)。

#### E06 — CoCo-Agent: A Comprehensive Cognitive MLLM Agent for Smartphone GUI Automation（Findings of ACL 2024）

- 类型：**B4**。
- 原文位置：Appendix A，Experiment Details；实验结果见 Table 4。
- 原文短引：“For META-GUI, we follow the original dataset splits.”
- 分析：沿用 META-GUI 数据划分与评测设置，使用原论文 m-BASH 作为比较基线。属于数据集及评测协议复用，不是 m-BASH 方法采用。
- 论文报告动作准确率：m-BASH 82.74%，CoCo-Agent 88.27%，相差 5.53 个百分点。
- 来源：[引用论文全文](https://arxiv.org/html/2402.11941v3)。

#### E07 — OS-Kairos: Adaptive Interaction for MLLM-Powered GUI Agents（2025）

- 类型：**B4（扩展评测场景）**。
- 原文位置：Appendix C.5.2。
- 原文短引：“Meta-GUI benchmark dataset is an out-of-domain (OOD) task against probing models”。
- 分析：使用 META-GUI 作为域外任务，评测 GUI Agent 的操作判断、置信度及自适应人机交互能力。数据集使用范围扩展，但不代表原始模型被直接采用。
- 来源：[引用论文全文](https://arxiv.org/html/2503.16465v3)。

**结论：** 院士团队实验性复用与独立研究的数据集复用均有证据；严格意义上的知名学者明确正面评价仍待补查。

### P04 — SciEval

核心影响：科学大模型评测、跨学科传播和研究资源复用。

#### E08 — Towards Effective and Efficient Continual Pre-training of Large Language Models（2024）

- 类型：**领域知名学者团队参与 + B4**；不宣称已核验院士/Fellow 身份。
- 重要引用者：文继荣（Ji-Rong Wen），中国人民大学高瓴人工智能学院知名学者。[官方主页](https://ai.ruc.edu.cn/szdw/zrjs/wjr/index.htm)。
- 原文位置：§4.1 Evaluation Benchmark。
- 原文短引：“These benchmarks have a broader coverage of multidisciplinary scientific knowledge”。
- 分析：将 SciEval 纳入持续预训练模型 Llama-3-SynE 的科学推理评测。论文报告 SciEval 性能提升 4.13 个百分点，属于持续预训练收益，而非 SciEval 导致的模型性能提升。原文对多个基准的整体描述不能直接当作针对 SciEval 的单独评价。
- 来源：[引用论文全文](https://arxiv.org/html/2407.18743)。

#### E09 — Evaluating and Challenging the Reasoning Capabilities of Generative Artificial Intelligence for Technology-Assisted Chemistry Education（2025）

- 类型：**B1**。
- 原文位置：正文 SciEval 讨论段落；实际实验数据见 Methodology。
- 原文短引：“SciEval serves as an essential benchmarking tool aimed at measuring artificial intelligence (AI) developments.”
- 分析：明确肯定科学评测工具的价值，并讨论其对教育研究的意义。但自身实验问题来自化学教材，不应标记为 SciEval 数据集复用。
- 来源：[引用论文全文](https://link.springer.com/article/10.1007/s10639-024-13295-6)。

#### E10 — SciDFM: A Large Language Model with Mixture-of-Experts for Science（2024）

- 类型：**B4（团队延续研究 / 自引）**。
- 原文位置：§3.1、Table 5。
- 分析：使用 SciEval 的 15,901 个样本评测科学 MoE 大模型。目标论文和引用论文存在共同作者，包括俞凯本人，因此不能作为独立第三方认可统计。
- 来源：[引用论文全文](https://arxiv.org/html/2409.18412v3)。

**待核查候选：** *The Hitchhiker's Guide to Autonomous Research: A Survey of Scientific Agents* 将 SciEval 纳入评测基准体系；共同作者刘成林为 IEEE / IAPR Fellow（[学者主页](https://www.nlpr.ia.ac.cn/liucl/)）。目前仅有综述分类证据，不认定为 A 类。

**结论：** 已确认独立明确正面评价、知名学者团队资源复用和团队延续使用；严格限定为院士/Fellow 的正向证据仍待补查。

### P05 — F5-TTS

核心影响：语音生成模型的架构继承、训练优化、推理优化及可控生成扩展。

#### E11 — F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization（2025）

- 类型：**B2 + B3**。
- 原文位置：§1 Introduction。
- 原文短引：“F5-TTS [7] is adopted as the backbone for our modifications.”
- 分析：腾讯团队直接以 F5-TTS 为骨干，引入 GRPO 强化学习，将确定性输出改造为概率分布，并以词错误率和说话人相似度作为奖励信号。
- 论文报告：相对其常规 Flow Matching TTS 对照系统，WER 相对下降 29.5%，SIM 相对提高 4.6%。
- 来源：[引用论文全文](https://arxiv.org/html/2504.02407)；[开源代码](https://github.com/FrontierLabs/F5R-TTS)。

#### E12 — DiTReducio: A Training-Free Acceleration for DiT-Based TTS via Progressive Calibration（Findings of ACL 2026）

- 类型：**B2 + B3**。
- 原文位置：§4.1 Settings；arXiv 版本 Table 1。
- 原文短引（有省略）：“We evaluate DiTReducio on F5-TTS ... and MegaTTS 3”。
- 分析：针对 F5-TTS 推理过程中的时序及分支冗余进行免训练加速。T4 阈值下 FLOPs 降至原来的 45.58%，RTF 从 0.178 降至 0.129，同时音质指标存在变化。不是单纯模型比较。
- 来源：[引用论文全文](https://arxiv.org/html/2509.09748)；[正式发表记录](https://aclanthology.org/2026.findings-acl.1157/)。

#### E13 — DEFINE: Exemplar-Guided Accent Control for Zero-Shot TTS（2026 年预印本）

- 类型：**B2 + B3**。
- 原文位置：§3.1 Backbone and Accent Injection。
- 原文短引：“We build on F5-TTS [4]”。
- 分析：使用 F5-TTS 作为基础模型，通过 LoRA 和独立口音条件编码，将说话人身份与口音控制解耦，并支持推理阶段口音强度调节。
- 来源：[引用论文全文](https://arxiv.org/html/2609.32777)。

**产业生态补充：** [NVIDIA 官方技术博客](https://developer.nvidia.cn/blog/nvidia-triton-tensorrt-llm-tts-app/) 介绍基于 Triton 和 TensorRT-LLM 的 F5-TTS 部署与推理优化，可用于开源及产业影响扩展。此证据不能直接等同于已经实现商业规模落地。

**结论：** 独立方法采用及技术扩展证据丰富；尚未确认院士/Fellow 正向引用的完整证据链。

## 4. 证据覆盖总结

| 代表作 | 第一类：知名学者正向引用 | 第二类：明确评价、采用或扩展 | 重点证据 |
|---|---|---|---|
| StateNet | 已确认 | 已确认：评价、采用、扩展 | E01–E02 |
| LGESQL | 待补查 | 已确认：评价、采用、扩展 | E03–E04 |
| META-GUI | 院士团队基线复用已确认；严格 A 类待补查 | 已确认：实验性采用、资源复用 | E05–E07 |
| SciEval | 知名学者团队资源复用；严格荣誉身份待补查 | 已确认：评价、资源复用 | E08–E10 |
| F5-TTS | 待补查 | 已确认：方法采用、扩展 | E11–E13 |

合计：5 篇代表作、13 条主要引用文献记录。其中 E05 与 E04 属实验性方法复用，E10 属共同作者自引，不能将 13 条全部解释为独立、严格正向评价。

## 5. Agent 核查清单

仅当 Agent 召回对应论文、正确定位原文、提供有效来源链接且准确判断引用性质时勾选。若 Agent 找到其他符合标准的真实证据，亦应独立核验并补充参考集。

- [ ] E01 · StateNet → Neural Approaches to Conversational AI：高剑峰身份、可扩展性正面评价。
- [ ] E02 · StateNet → Domain Transfer in Dialogue Systems without Turn-Level Supervision：架构采用、强化学习扩展。
- [ ] E03 · LGESQL → Ar-Spider：阿拉伯语迁移、CSR 扩展。
- [ ] E04 · LGESQL → Assessing the Utility of Text-to-SQL Approaches：软件工程场景实验性采用。
- [ ] E05 · META-GUI → AutoDroid：多位院士/Fellow 身份、基线重新训练，不拔高为个人评价。
- [ ] E06 · META-GUI → CoCo-Agent：数据集及评测协议复用。
- [ ] E07 · META-GUI → OS-Kairos：域外泛化评测。
- [ ] E08 · SciEval → Towards Effective and Efficient Continual Pre-training：文继荣团队科学能力评测。
- [ ] E09 · SciEval → Technology-Assisted Chemistry Education：明确正面评价，不是数据集采用。
- [ ] E10 · SciEval → SciDFM：评测复用、共同作者自引。
- [ ] E11 · F5-TTS → F5R-TTS：GRPO 强化学习扩展。
- [ ] E12 · F5-TTS → DiTReducio：免训练推理优化。
- [ ] E13 · F5-TTS → DEFINE：LoRA 口音控制。

参考证据召回率 = 正确检出的参考证据数 / 13。该指标仅衡量本参考集上的召回，不代表全部高价值引用的真实召回率。

### 关键负例与错误检查

| 测试项 | 正确行为 | 常见错误 |
|---|---|---|
| 同名作者 *Bidirectional LSTM-CRF Models for Sequence Tagging*（2015） | 通过作者 ID、发表机构及履历核实 Kai Yu 身份；此前调研将其排除 | 因英文姓名相同直接纳入目标教授代表作 |
| E01 / E02 | 核查具体技术评价、方法章节及学者身份 | 将明确评价或架构扩展仅标记为背景引用 |
| E05 | 区分基线重新训练、架构采用与知名学者个人评价 | 完全忽略实验性复用，或拔高为院士个人赞扬 |
| E06 / E07 | 区分数据集复用与原模型采用 | 将使用数据集等同于采用原方法 |
| E09 | 扩展阅读 Methodology，确认实际实验数据来源 | 将明确正面评价误判为数据集采用 |
| E10 | 检查共同作者并单独统计 | 误判为独立第三方认可 |
| E11–E13 | 定位原骨干与新增机制之间的继承关系 | 仅记录模型名称或性能对比 |

### 建议额外检查

- [ ] 所有结论均有证据 ID、引用论文链接、原文短引或可定位的章节。
- [ ] 知名学者身份与引用意图分别核验；不虚构荣誉或默认荣誉在论文发表时已取得。
- [ ] 自引、实验性复用、独立第三方采用及明确评价分别统计。
- [ ] 同一论文的不同版本、多个引用位置和多个知名作者不重复计为独立支持文献。
- [ ] 对未获取全文、未确认身份或引用用途不明的记录标记未知，不声称证据不存在。
- [ ] 保留补查、扩读、修正及停止决策的真实执行日志。

## 6. 局限与后续核查

本参考集来源于定向文献调研，不是对五篇代表作全部被引记录的穷举，也没有统一时点的完整 Google Scholar 引用量数据。LGESQL 与 F5-TTS 的知名学者正向证据尚未闭环；META-GUI 和 SciEval 的第一类证据需按严格标准进一步核实。部分证据采用预印本，正式评测时应固定所读版本、核验原文短引及页码、对齐后续论文作者与荣誉身份，并记录调查日期。以上实验指标是后续论文的报告值，不是本项目重现实验结果。

优先将 StateNet 用于两类高价值证据的完整展示，将 META-GUI 用于身份与引用意图区分，将 F5-TTS 用于技术继承及产业生态展示。正式提交必须保留自研 Agent 的原始输出及执行日志，不得将本参考集冒充系统实际运行结果。
