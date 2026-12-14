# CitationScope 项目概览

CitationScope（ScholarLens）是上海交通大学自然语言处理课程项目，用于调查后续研究如何引用一位学者的代表作。以俞凯教授为首轮对象，系统从学者主页和公开学术索引收集论文，筛选代表作，再逐篇核查后续论文里的引用语境。调研单位是一对「代表作—后续论文」，同一对论文可以对应多处原文和多个用途标签。

## 项目结构

| 位置 | 职责 |
| --- | --- |
| `src/citationscope/cli.py`、`store.py` | 命令行入口与 SQLite 存储，管理运行编号、缓存和断点续跑 |
| `scholarly.py`、`discovery.py`、`identity.py` | 学术数据接入、目标学者消歧、代表作选择、后续引用检索和引用作者身份核验 |
| `fulltext.py`、`locator.py` | 公开 PDF 获取与版本校验、版面解析、参考文献匹配、正文和表格引用定位 |
| `analysis.py`、`llm.py` | 分配核查名额、触发补查、调用规则或模型判断引用用途 |
| `evidence_validator.py`、`reporting.py`、`explorer.py` | 回查证据、统计覆盖率并生成报告、引用关系网络和证据探索页 |
| `configs/`、`prompts/` | 学者与调研预算配置、代表作筛选及引用用途分析提示词 |
| `data/`、`outputs/` | 本地数据库和 PDF 缓存，以及按运行编号保存的报告、证据和日志 |
| `tests/`、`evaluation/` | 自动测试、人工标注模板及评估说明 |

## 调研流程与实现情况

1. **确定学者和代表作。** 用机构、主页论文及可用的 ORCID 识别学者。选文考虑总被引、近期引用趋势、研究方向和开放全文入口，支持年度趋势及数据源提供的归一化指标。引用者的公开身份单独留档。
2. **检索后续引用与获取全文。** 接入 OpenAlex、Semantic Scholar、Crossref 等来源，按 DOI、平台标识及规范化题名去重。俞凯配置选 3 篇代表作，每篇最多冻结 15 条候选，一轮最多尝试 20 篇去重全文。公开 PDF 入口失败时可尝试其他合法公开版本。
3. **从参考文献追到原文。** 用 PyMuPDF 提取 PDF 文本，通过 DOI、arXiv ID 或题名结合作者年份绑定参考条目，再定位正文引文标记或表格中的对照行。处理同作者同年后缀、组引、多栏和部分跨页断行。每条证据保存原文、上下文、页码、章节和 PDF 哈希。
4. **判断用途并处理歧义。** 支持无密钥规则模式和 OpenAI-compatible 模型模式，区分基准比较、背景引用、方法采用等九类用途。上下文不足时扩大阅读范围，引用锚点有歧义时追加匹配。自适应运行依据已有定位结果和样本分布调整核查顺序，并记录触发依据和动作。
5. **校验并输出。** 重新读取归档 PDF，核对论文版本、原文和位置，并校验报告引文编号与统计。证据区分已核实、待复核、全文不可核查三种状态，可导出为 Markdown、HTML、CSV 和 JSON。引用网络支持按代表作和用途筛选，点击论文可查看证据。

### 一条证据如何形成

以 **E-8b892f75cdb6** 为例。系统在《Qwen3-Omni Technical Report》的参考文献中用 arXiv ID `2410.06885` 匹配到 F5-TTS，并在 PDF 第 13 页第 5.2.1 节的表 13 定位到 `F5-TTS (Chen et al., 2024c) 1.56 | 1.83`。原文支持的结论是该论文把 F5-TTS 纳入零样本语音生成的基准对照。证据表保留了引用锚点、数值原文和完整 PDF 哈希。[证据探索页](outputs/kaiyu-refined/explore.html#E-8b892f75cdb6)

## 实现效果

三轮使用同样的代表作 **F5-TTS、ChemDFM 和 The Hidden Information State model**，沿用相同的 45 条候选关系和 20 篇归档 PDF。定位和核实均按「代表作—后续论文」关系计数。

| 运行 | 定位正文或表格引用 | 核实分类 | 待复核 |
| --- | ---: | ---: | ---: |
| 初版 | 11 | 2 | 18 |
| 新版规则模式 | 19 | 10 | 10 |
| 新版 DeepSeek 模式 | 19 | 1 | 19 |

新版规则模式核实了 **6 条基准比较和 4 条背景引用**。其余 10 条中，9 条已定位但用途待定，1 条尚未可靠匹配到参考条目。模型版共发出 41 次语义请求，其中 31 次返回可解析 JSON，10 次读取超时。模型对部分表格语境弃权，最终核实 1 条背景引用。

定位率由 **55% 提升到 95%**，反映同样本的核查覆盖变化。样本中尚未核实方法采用、扩展或明确正面评价。复杂表格、图片型 PDF 和多论文组引仍需人工判断。**16 项自动测试通过**，10 条冻结样本仍待人工签核，Precision、Recall 和 F1 暂未计算。[逐关系对比](outputs/kaiyu-refined/baseline_comparison.json) · [人工标注说明](evaluation/README.md)

## 查看与复现

可以先打开调研报告，再用证据 ID 对照原文、证据表和 Agent 决策。各轮结果按运行编号归档。[规则版报告](outputs/kaiyu-refined/report.html) · [模型版报告](outputs/kaiyu-llm/report.html) · [证据表](outputs/kaiyu-refined/evidence.csv) · [自适应决策日志](outputs/kaiyu-adaptive-cached/agent_decisions.jsonl)

安装项目后，如本地已有首轮 SQLite 和 PDF 缓存，可用新运行编号复算同一批论文。配置模型后，同一命令会按配置发起语义请求。[安装与运行说明](README.md)

```powershell
citationscope --run-id kaiyu-check --reuse-from kaiyu-release --same-sample --cache-only run
```
