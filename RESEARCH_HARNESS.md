# ScholarLens Research Harness 技术设计

基线为本地提交 `91ed65c`。仓库已有 H0–H5、主动检索、PDF 绑定、独立复核、停止复审和 SQLite 持久化。H5 主运行归档有 200 条候选关系、154 条全文、128 条定位、79 条用途核实。补充运行有 44 条关系，与主运行分开读取。主运行包含重复调查事件，停止分布须按关系取最终事件。旧运行的模型、配置和样本均有差异。历史产物用于诊断和独立回归，新版正式入口读取当前来源及实验固定输入。

```mermaid
flowchart LR
    Goal["学者身份与研究目标"] --> Portfolio["代表作与充分性核查"]
    Portfolio --> Search["模型提出问题并选择来源"]
    Search <--> Sources["来源目录、共享限速与待重试请求"]
    Search --> Leads["引文图谱与主动检索线索"]
    Leads --> Agent["模型选择补证、提交或停止"]
    Agent <--> State["关系状态、文档索引与证据片段"]
    Agent --> Review["独立主张复核与完成性审查"]
    Review -->|待补查问题| Agent
    Review --> Ledger["SQLite 主张及文档台账"]
    Ledger --> Works["Work 归并与作者独立性"]
    Works --> Export["报告、Demo 与独立评测"]
```

Agent 选研究问题、查询、来源、文档动作、主张和停止依据。Reviewer 检查当前论文的行为主体、所用贡献、替代解释、引文分解及遗漏。Harness 检查参数、来源状态、限速、动作重复、预算、原文及版本绑定，并独立管理已确认主张的持久化。轨迹保留工具观察、简短核查依据和复审意见。

## 机制

| 优先级 | 实现 |
|---|---|
| P0-1 主动检索 | 结构化状态覆盖成功、空、部分、限流、超时、鉴权、访问限制和解析错误。SQLite 按主机共享 pacing、冷却和成功率。受限请求可在就绪后二次补查。图谱池与主动线索分开，后者只有原文绑定或可靠参考文献匹配才能进入证据。 |
| P0-2 进展管理 | 关系隔离的 checkpoint 保存已见片段、假设、问题、复查反馈和动作。指纹规范化页码、查询词和章节。按章节保留引用片段并选择相关记忆，进展来自新来源、版本、片段及主张。 |
| P0-3 人物调查 | 从候选引用作者和方向搜索观察中发现作者或团队线索。已有 ACL 和 ORCID 路径继续可用。Brave 开启后可检索公开机构页面，并以官方引语、稳定标识及机构或署名作品消歧。新模式要求学者显式配置。可选的研究线索文件通过 `research_sources` 提供。 |
| P0-4 多主张 | 每个行为携带主体、对象、作用、评价、归属、支持及反证。模型可通过证据 ID 提交。独立 Reviewer 核查并提出具体遗漏，已通过主张即时持久化。新反证触发显式修订，保留旧主张和审查。旧 Finding 报告只投影兼容且达到严格归属要求的主张。 |
| P0-5 统一与独立性 | 按稳定标识或同内容且相符的题录归并 Work。逐条原文继续指向自己的 Document。同名仅为待核查线索。目标学者稳定标识独立于被引论文署名，已确认独立性要求作者标识可比较及机构证据。 |
| P1-1 代表作 | 把公开入口从学术排序中拆出。模型结合试调查观察、学术价值和证据缺口，可追加查询或调整组合。记录入选、备选与未解决项。 |
| P1-2 文档 | PDF 栏序、几何顺序及参考文献重建支持复查。索引提供页面、章节、表格和上下文。已知开放 HTML 用于读取线索，原文证据保留 PDF 的位置与哈希。 |
| P1-3 评测 | A/B/C 输入隔离，保留旧 H0–H5。运行保存配置、代码哈希、Prompt 哈希、样本、文档和调用记录。输出发现、覆盖、恢复和主张指标。离线 CSV 评测支持独立人工标签。 |

## 启动

`RESEARCH_LEVEL=0..5` 使用旧入口。`HARNESS_VERSION=V0` 使用 H5 基线。`V1` 增加检索和来源健康，`V2` 增加状态与进展，`V3` 增加多主张及完成性复审，`V4` 增加人物双向调查，`V5` 增加 Work 和独立性。消融使用 `HARNESS_DISABLE` 的 JSON 字符串数组，例如 `["claims"]`。关闭 `progress` 时，证据 ID、重复动作安全约束和持久化仍服务于多主张功能，模型上下文关闭进展、假设及相关记忆。串并行用相同证据约束，`RESEARCH_WORKERS` 缺省为 1。模型和 HTTP 预算在本次启动的 worker 中共享。模型鉴权或余额错误暂停本次 worker，网关凭据共享暂停窗口为 300 秒。

配置 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL`。用 `OPENALEX_API_KEY` 启用账户请求，并按账户限制调整 `OPENALEX_REQUESTS_PER_MINUTE`。事件记录来源返回的限额头和状态。Brave 需要 `BRAVE_SEARCH_API_KEY`。公共 API 的限流及账户额度以服务商实际回应为准。

A 层配置填写 `scholar`，并可填写 `institution`、`homepage`、`orcid` 和 `focus` 等身份和范围字段。配置无需提供参考作品。示例假设 `my-scholar.json` 已保存研究范围。

```powershell
$env:HARNESS_VERSION='V5'
$env:OPENAI_MODEL='deepseek-v4.1-flash-1214'
.venv/Scripts/python.exe -m citationscope.cli --config my-scholar.json --run-id scholar-v5-a run
```

B 层 JSON 包含 `layer: "B"` 和 `works`，后者是冻结的 Paper 列表。C 层包含 `layer: "C"`、`works`、`pairs`。每个 pair 有 `edge`（Citation）和 `document`（Document）。`document.file` 使用相对于输入文件目录的路径，需提供 SHA256。C 层可选 `sources` 列表提供冻结来源快照，每条含 `request_url`、`response_url`、`file`、`sha256`、`fetched_at` 和可选 `pdf`。C 层取同批固定 PDF，只访问本运行冻结的来源快照。B/C 输入不含语义标签、引用句位置或旧运行判断。

```powershell
$env:HARNESS_VERSION='V0'
.venv/Scripts/python.exe -m citationscope.cli --config my-scholar.json --research-input study-c.json --run-id scholar-v0-c run
$env:HARNESS_VERSION='V5'
.venv/Scripts/python.exe -m citationscope.cli --config my-scholar.json --research-input study-c.json --run-id scholar-v5-c run
.venv/Scripts/python.exe -m citationscope.research_experiments outputs/scholar-v0-c/research_evaluation.json outputs/scholar-v5-c/research_evaluation.json
```

用相同编号及配置恢复。完整运行的导出路径为 `outputs/<run-id>/`。用 `--human-scores` 把独立标注留出集传给离线评测命令。CSV 列为 `metric,case_id,numerator,reviewer`，按每项指标预先选定分母样本，`numerator` 取 0 或 1。现有参考答案可通过 `reference_eval` 在正式运行完成后检查。

## 验证与边界

S2 和 OpenAlex 的匿名探测返回 429。arXiv 与 Crossref 返回公开候选，其中 arXiv 命中查询目标，同时混入相似题名，Crossref 的前几条也有同名或近名噪声。DBLP 由访问挑战阻断。Europe PMC 的一次直连探测返回 200 JSON，工具复查超时。Brave 缺少 Key。OpenAlex 未验证当前账户余额。

真实缓存回归约束测试读取 H5 归档对应的两个 PDF。E-0191dccb8cf5 重现 2 个绑定片段并完成上下文读取。E-043309e246e8 重建后匹配参考条目，仍缺少正文片段。两条均通过文档回查。离线脚本执行工具，真实模型调用为 0。阶段性发现率、相关性、语义精度和身份准确率还需同模型盲测。

跨学者的固定版本冒烟测试使用 TinyBERT 对 BERT 的引用作为留出输入。arXiv 下载一次超时，ACL Anthology 正式版下载一次成功。正式版匹配参考条目，定位 4 个正文片段并通过回查。脚本执行上下文读取和停止，模型请求为 0。

同一 PDF 在未取得作者或题录匹配时会继续保留歧义。共享机构只提供团队关系线索。扫描 PDF 需要进一步验证 OCR。身份页面的部署和授权受各数据源限制。跨版本片段只在各自文档的索引中使用。多篇 PDF 的完整运行、长期故障恢复及不同学科泛化需要独立实验。
