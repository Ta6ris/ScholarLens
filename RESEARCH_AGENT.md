# ScholarLens 自主调研模式

## 启用与恢复

在项目根目录使用原有虚拟环境，配置 .env 中的模型服务。默认 RESEARCH_LEVEL=0 保留旧流程。新模式按独立运行编号记录模型、级别和调查步数，避免和旧任务混用。下面的 PowerShell 示例会执行小规模检索并调用模型。

```powershell
$env:OPENAI_MODEL = "deepseek-v4.1-flash-1214"
$env:RESEARCH_LEVEL = "5"
$env:RESEARCH_STEPS = "9"
.\.venv\Scripts\python.exe -m citationscope.cli --config configs/research-small.json --run-id research-small-01 run
```

同一配置和运行编号再次执行可复用已成功的模型响应、文档和已完成关系。任务配置的 llm_budget 是每次启动允许发出的请求数，包含复核和重试。工具失败会保留现场。自主模式串行调查，保持冻结顺序。遇到多次模型故障时先检查服务可用性。

## 对照级别

| RESEARCH_LEVEL | 新增能力 |
|---|---|
| 0 | 原有固定流程与盲审 |
| 1 | 自主选文、检索、作者线索选择及论文阅读、提交、停止 |
| 2 | 重建参考条目、比较重复著录、寻找其他公开版本 |
| 3 | 显式竞争解释检查及方法、实验相关段落 |
| 4 | 独立上下文的逐项复核、退回补查和保留已通过主张 |
| 5 | 评价对象与重训依据校验、重复动作保护、提前停止复审 |

所有级别均保留原文和引文锚点校验。模型自主选择有限工具集中的动作。全文搜索结果仅供调查，只有绑定到目标文献的片段才能提交。检索新论文使用 OpenAlex 和 Semantic Scholar，检索结果的元数据本身不能证明存在引用。作者核查覆盖已有机构资料、ACL Fellow 名录和 ORCID，ORCID 自报荣誉保留为待核查线索。没有开放任意网页访问。代表作试查仍使用有限抽样。未确认身份时可按学者主页论文核对同名候选。

## 文件

- research_config.json、inquiries.jsonl 和 author_inquiries.json 保存运行口径、选文、查询和作者调查线索。
- research_traces.jsonl 保留关系的初始缺口、工具观察、审核问题与停止原因。模型异常与材料不足分开记录。
- impact_claims.jsonl 保留通过核查的主张，含主体、对象、角色、竞争性解释、原文、页码、PDF 哈希和作者重合线索。基线重训另附相邻句依据。
- high_value_evidence.json 继续统计严格正向证据。实验复用、评测集使用和个人赞誉不可互相替代。置信字段为流程等级，不能解释为校准后的准确率。

## 小样本诊断

以下第一条只读已导出文件，对照 13 条参考案例。第二条使用本地四篇 PDF 与已有缓存，零 API 请求。去掉 --offline 将允许固定四篇最多 24 次模型请求，需要原始本地 PDF 缓存。可通过 --level 指定对照级别，或用 --case 加单个关系编号限定一篇。

```powershell
.\.venv\Scripts\python.exe -m citationscope.reference_eval outputs/kaiyu-qwen-study
.\.venv\Scripts\python.exe -m citationscope.micro_eval --offline
```

参考案例仅在评测器中使用。逐案按目标 DOI 和标准化引用论文标题匹配，改题或其他版本可能漏匹配。E10 单列共同作者对照。core_hit 是指定核心行为的诊断指标，不代表全部细节正确。四篇固定文档检查不评估选文和从零检索。H0 的普通基线分类没有重训子角色，需额外人工核查。

### 2026-12-17 开发回归

使用 deepseek-v4.1-flash-1214 调试并复用缓存，H5 每篇最多六步。最终版本离线重放得到以下结果。

| 案例 | 修复路径 | 核心行为 |
|---|---|---|
| CoCo-Agent | 比对重复参考条目 | 沿用数据划分 |
| 科学持续预训练 | 比对后重建条目 | 采用科学评测基准 |
| AutoDroid | 检查相邻句和独立复核 | 实际重训基线 |
| 化学教育研究 | 阅读方法、核实数据来源、复审停止决定 | 肯定工具价值，排除当前实验复用 |

四篇均用于开发调试。未运行完整调研、全量对照或跨学者盲测，不能用这四篇推算总体效果。
