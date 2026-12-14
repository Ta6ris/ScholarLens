# CitationScope 项目说明

CitationScope（ScholarLens）是上海交通大学自然语言处理课程项目。它想回答一个具体问题：**一位学者的代表作发表后，哪些后续研究引用了它们，引用时又具体说了什么？**

目前以俞凯教授为调研对象。系统从学者主页和公开学术数据库收集论文，找出代表作及引用它们的后续论文，再进入 PDF 核查原文。最终报告可以回答「哪篇论文引用了哪项工作」「引用出现在第几页」以及「原文支持怎样的判断」。

## 项目结构

| 位置 | 主要职责 |
| --- | --- |
| `src/citationscope/cli.py`、`store.py` | 命令行入口和 SQLite 存储。每次调研有独立的运行编号，可复用缓存或断点续跑。 |
| `src/citationscope/scholarly.py`、`discovery.py`、`contributions.py` | 获取学者和论文资料，区分同名作者，给代表作候选打分，并保存入选理由和贡献来源。 |
| `src/citationscope/identity.py`、`research_profiles.py` | 核验引用者的公开身份和荣誉，确认研究团队与后续论文的关联。 |
| `src/citationscope/fulltext.py`、`locator.py` | 获取和解析公开 PDF，从参考文献追到正文引文或表格中的对照行。 |
| `src/citationscope/analysis.py`、`llm.py`、`evidence_validator.py` | 安排核查顺序，判断引用用途，遇到歧义时补读，并核对短引、章节和页码。 |
| `configs/`、`prompts/` | 保存调研对象、公开核验入口、预算和模型提示词。 |
| `data/`、`outputs/` | 前者存放本地数据库和 PDF 缓存，后者存放各轮报告、证据表和决策日志。 |
| `tests/`、`evaluation/` | 自动测试、人工标注样本和指标计算说明。 |

## 已实现的功能

1. **选代表作。** 结合总被引、近年引文变化、研究方向和摘要中的贡献线索，给候选排序。系统保留各项评分及来源，并允许人工指定保留理由。
2. **找后续论文和重要引用者。** 通过 OpenAlex 等公开数据库检索后续引用并去重。核查前先根据论文署名、机构和公开档案识别重要学者，通过官方项目页确认团队与论文的关系。身份核验和引用用途分别记录。
3. **读 PDF、找原文。** 先确认参考文献条目对应哪篇代表作，再去正文或表格定位。系统保存短引、上下文、页码、章节和所读 PDF 的版本指纹。原文不足时会扩读相关段落或小节，公开全文获取失败时会尝试其他合法公开版本。
4. **判断引用用途。** 当前重点关注明确正面评价、方法采用和方法扩展，也保留基准比较、背景引用等类别。无密钥时用规则核查，配置兼容接口后可调用模型。原文归属或用途有歧义时进入待复核清单。
5. **输出结果并支持回查。** 每条关系都有证据编号，可从中文报告跳到对应原文记录。证据页可按代表作和引用用途筛选，决策日志记录系统为什么补查、扩读或调整核查顺序。

## 目前的效果

正式运行 `kaiyu-core` 保留了 **F5-TTS、ChemDFM 和 The Hidden Information State Model** 三篇代表作。共有 **45 条候选引用关系**，其中 **20 条进入全文核查**，与早期对照使用相同的 PDF 版本。

| 同一批 20 条关系 | 定位到正文或表格 | 核实了引用用途 | 待复核 |
| --- | ---: | ---: | ---: |
| 初版 | 11 | 2 | 18 |
| 上一轮规则版 | 19 | 10 | 10 |
| 当前规则版 | **19** | **11** | **9** |

- **引用证据。** 当前核实了 6 条基准比较、4 条背景引用和 1 条明确正面评价。定位率为 95%。这个比例衡量找到了多少条引用位置，分类准确率需用人工标注另行评估。[覆盖统计](outputs/kaiyu-core/coverage.json) · [同样本对照](outputs/kaiyu-core/baseline_comparison.json)
- **重要引用者。** 在候选中核实了 Jianfeng Gao 的 IEEE Fellow 身份、Dan Jurafsky 的 MacArthur Fellow 身份，并确认 Qwen Team、FunAudioLLM / CosyVoice 与已有候选论文的关系。[学者档案](outputs/kaiyu-core/important_people.json) · [团队档案](outputs/kaiyu-core/important_teams.json)
- **一个真实案例。** 系统在综述《Towards Scientific Intelligence: A Survey of LLM-based Scientific Agents》第 20 页找到作者用 “pioneers” 评价 ChemDFM 的段落。扩读后确认评价指向 ChemDFM 的化学领域专用语言模型贡献。证据编号为 `E-5ce06d5a5012`。[查看原文证据](outputs/kaiyu-core/explore.html#E-5ce06d5a5012) · [页面抽查记录](outputs/kaiyu-core/manual_audit.md)

本轮尚未核实方法采用或方法扩展。最新正式结果来自规则模式，已有的 DeepSeek 实跑属于较早的版本。当前 **19 项自动测试通过**，正式运行的 **20 条关系通过证据一致性检查**。专项评估的 8 条标注记录仍待人工签核，分类准确率、召回率和 F1 暂未计算。[一致性检查](outputs/kaiyu-core/validation.json) · [人工评估](outputs/kaiyu-core/evaluation.json)

## 从哪里开始看

先看 [最新中文报告](outputs/kaiyu-core/report.html)，再按证据编号打开 [证据探索页](outputs/kaiyu-core/explore.html) 或 [证据表](outputs/kaiyu-core/evidence.csv)。配置和复跑命令见 [README](README.md)，各轮实现变更及历史模型诊断见 [审计记录](AUDIT.md)。
