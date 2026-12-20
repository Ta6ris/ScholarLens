# ScholarLens 完整实现与使用指南

ScholarLens（Python 包与命令名 `citationscope`）是一个面向公开学术资料的影响力调研系统。它从学者主页和学术索引识别作品，筛选代表作，调查后续论文如何引用这些作品，再结合引用者身份、开源复用和产业公开资料生成可回查的报告。本文依据 GitHub `main` 提交 `59ae11a` 及本地工作台的样式修订，覆盖主流程、版本化实验、专项采集、工作台和评测。命令中的运行编号与路径是示例，全文省略具体调查数据和实验分数。

## 1. 入口与系统结构

| 任务 | 入口 | 主要输出 |
| --- | --- | --- |
| 从学者档案启动完整调查 | `citationscope` 或 `python -m citationscope.cli`。默认 `V6.7`，也支持 `legacy` 至 `V6.8` 的显式版本 | SQLite 检查点、结构化证据、中文报告 |
| 比较检索、选文与阅读策略 | `python -m citationscope.v7`、`v71`、`v72`、`v73` | 各组冻结名单、逐关系阅读、对照表 |
| 在限定目标和冻结输入上验证筛选及证据准入 | `python -m citationscope.v8` 搭配 `configs/v8*.json`，覆盖 V8.0–V8.9 | 独立实验目录、排序、事实与调查轨迹 |
| 按研究方向选一篇并运行 V8.9 | `python tools/choose_v89.py`，再调用 `citationscope.v8 read` | 排名、派生配置、选中作品的关系结果 |
| 补充代表作或学者整体的开源、社区和产业证据 | `citationscope.ecosystem_impact`、`citationscope.scholar_impact` | 专项案例、来源和模块覆盖 |
| 查阅产物、回看证据、操作本地任务 | `python -m citationscope.console` 或直接打开导出的 HTML | 本地交互工作台、离线报告与证据浏览 |
| 复算、评测或生成课程材料 | `citationscope.recovery`、`suite`、`evaluation` 及 `tools/` | 验证清单、比较报告、课程报告与演示材料 |

```mermaid
flowchart LR
    I[学者身份与调研范围] --> A[学者消歧与作品归并]
    A --> B[代表作打分、试查与选定]
    B --> C[图谱检索与主动检索]
    C --> D[候选排序或抽样与冻结]
    D --> E[全文获取、版本核验与引文定位]
    E --> F[用途分析与逐项证据准入]
    D --> G[引用者身份和作者独立性核查]
    F --> H[事实、标签与高价值证据]
    G --> H
    A --> J[学者整体影响采集]
    B --> K[代表作生态影响采集]
    H --> R[报告、证据工作台与评测]
    J --> R
    K --> R
```

`src/citationscope/` 包含流程与数据模型。`prompts/` 保存选文、检索、人物核验、关系阅读、主张复审和生态分类提示词。`configs/` 保存范围、预算和实验输入引用。`tests/` 覆盖系统与各版本。`evaluation/` 保存标注模板。`tools/` 包含冻结、对照、审计和交付材料脚本。`data/` 是本地运行状态和缓存，`outputs/` 保存结果。主要依赖是 HTTPX、Beautiful Soup、PyMuPDF、Pydantic、Typer 和 Markdown-it。工作台由 FastAPI 与 Uvicorn 提供服务，前端使用原生 JavaScript、CSS 和 SVG，PDF 页图由 PyMuPDF 生成。

## 2. 学术调查的方法

### 2.1 学者消歧与论文版本归并

1. **学者归属。** 解析官方主页及发表目录，以姓名、机构、ORCID、OpenAlex 作者标识和与主页作品重合情况交叉核对。索引中存在同名候选时保留比较记录。确认不了唯一作者时，可以从主页可追溯条目继续，交叉匹配公开题录。来源状态和候选归属理由随运行保存。
2. **题录汇集。** OpenAlex 提供作品、被引和作者图谱，Semantic Scholar 补充引用及论文信息，Crossref 补充 DOI 元数据，OpenCitations 提供引用关系，arXiv 提供预印本，Unpaywall 提供开放全文入口。主动检索工具还可按问题查询 DBLP、Europe PMC 和 Tavily。来源组合随运行入口变化，V8 实验固定使用配置规定的学术来源组合。
3. **区分作品和文档。** 作品优先按稳定标识归并。标题、作者、年份等信号用于带约束的匹配，冲突或歧义保留。新版 `entities.py` 管理跨版本 Work 归并与独立性。每份 PDF 有单独的 `Document`、来源 URL 和内容 SHA-256，每条原文证据继续指向自己的文档版本。引用关系用目标作品和引用作品的键标识。同一论文跨目标形成多条关系，统计时另计算去重论文数。 [学术来源](src/citationscope/scholarly.py) · [主动检索来源](src/citationscope/retrieval.py) · [数据模型](src/citationscope/models.py) · [作品归并](src/citationscope/entities.py)

### 2.2 代表作打分、试查与组合选择

`representative_shortlist` 对归并后的候选计算加权平均，归档每个分量和来源。分量包括对数归一化总被引、按发表年折算的年均引用、近几个完整年度的热度与增长、学科归一化引用百分位、主页归属及论文类型、摘要贡献信号和公开全文线索。可用分量决定归一化分母，缺总被引另有折减。`focus` 影响方向匹配。启用 `progress` 的主流程将公开可读性从学术分中移出，作为独立调查条件记录。

基础加权系数对应总被引 25、年均引 15、主页与论文类型 12、近年热度 10、近年增长 10、引用百分位 10、公开入口 10、摘要贡献 8。试查另构造学术、生态和证据维度，按 `0.45 × 多维分 + 0.55 × 试查证据分` 计算调查优先级，再用方向多样性和成熟作品对组合选择做增益。生态数据缺项不占多维分的分母。

选作有三条常规路径。配置试查时，从综合、被引、成熟与主页归属等排序中扩展试查池，对小批明确的引用行为、全文线索和公开资源做早期调查。未启用试查时可由模型在有限短名单中选文，程序检查返回的候选键、理由和数量。模型无法提供合格名单时，规则逐篇选取，并考虑方向覆盖和成熟作品。启用新版组合复查后，模型还能依据已有观察复核代表作组合、提出追加查询或记录留待调查的缺口。代表作贡献从摘要及可读材料中提取，随来源记录，供后续判定相关方法、模型或资源。旧工作流可通过 `representative_exclusions` 和 `representative_overrides` 提供人工排除或保留理由。新版 A 层需要自动确定代表作，固定名单通过 B 层传入。 [选文实现](src/citationscope/discovery.py) · [试查](src/citationscope/pilot.py) · [组合复查](src/citationscope/portfolio.py) · [贡献提取](src/citationscope/contributions.py)

### 2.3 后续引用检索、排序与抽样

- **引文图谱。** 从目标论文的入边取候选，检查年份、时间方向和版本，排除目标作自身并合并重复题录，保留来源和命中路径。早期、最新、高被引等切片在对应实验版本中独立记录。
- **主动检索。** 通过目标题名、别名、技术使用词或 Agent 提出的查询补查。工具返回结果、来源及空结果、部分成功、限流、鉴权、超时等明确状态。仅由搜索得到的记录作为待证实线索单列。进入证据库前还需绑定全文引文。V6.8 会把限量图谱候选和主动线索同时交给同一个选文 Agent。
- **抽样与冻结。** 常规规则分取高被引、有公开全文或研究方向相关的候选，剩余名额用固定种子抽样。有试查时可依据技术使用、作者与全文线索调度。`candidates_per_work` 控制每作调查名额，`all_candidates` 可保留全部候选，`fulltext_limit` 控制去重论文的全文尝试。冻结计划保存顺序与理由，重做应使用新运行编号。
- **证据预览。** V7/V8 在完整阅读之前，可将短引、章节、引文分组、邻句等组织为候选卡，按各版本规则或模型比较后冻结深读关系。检索命中、预览优先级和深读结论分别保存。 [引文筛选](src/citationscope/discovery.py) · [主动搜索](src/citationscope/active_search.py) · [V6.8](src/citationscope/v68.py) · [V7](src/citationscope/v7.py) · [V8](src/citationscope/v8.py)

### 2.4 全文获取、版本校验与引文定位

| 步骤 | 实现 |
| --- | --- |
| 获取公开文档 | 尝试已知 PDF 链接、arXiv、ACL Anthology、ISCA 和开放版本查询等路径。下载受大小、时限和请求预算约束。正文不足时可换用另一公开版本，HTML 阅读主要用于导航与补证。 |
| 校验与解析 | 比较首页题名和作品标识，排除错版。PyMuPDF 解析页、文本块、栏序和段落，识别参考文献、章节与表格。备用阅读顺序和重新解析用于定位补查。 |
| 匹配参考条目 | 优先利用 DOI、arXiv ID 或题名及作者，结合作者年份等信号。对同姓同年、多个匹配条目、预印本与正式版差异，保留冲突或按对应版本受控补证。 |
| 找到正文锚点 | 从参考条目追踪数字引用、编号区间、作者年份、明确绑定的模型别名和表格行。排除易误认的数字设置，记录组引、上下文、章节、页码和位置。 |
| 扩读或转复核 | 可按页、章节、表格、上下文或关键词扩大阅读。核心片段需绑定目标和文档。失败按缺全文、参考条目歧义、正文未定位、用途不明等缺口归档。 |

片段可查到 `span_id`、锚点、从 1 起算的 PDF 页码、段落或表格位置、原文和具体版本。较新的 V8 实验可补进符合规则的跨页句、邻句或命名使用证据，记录父锚点及来源关系。独立校验器可重新读取本地 PDF 核对文档、锚点、短引和报告计数。扫描 PDF、复杂版面和抽取顺序异常会影响覆盖。 [全文获取和解析](src/citationscope/fulltext.py) · [定位](src/citationscope/locator.py) · [补证](src/citationscope/binding.py) · [文档索引](src/citationscope/research_state.py) · [证据验收](src/citationscope/evidence_validator.py)

### 2.5 引用用途、事实准入与高价值判定

| 证据所述行为 | 判定依据 |
| --- | --- |
| 方法采用、方法扩展 | 识别引用论文作者的行为与目标贡献。扩展还需明确新增或改动的内容。沿用实验设置或把目标列为基线按相应行为记录。 |
| 明确正面评价、性能验证 | 优势、验证结果和受益对象须能归属到目标。后续方法超过目标的对照结果归于产生结果的方法。 |
| 基线比较、重训、组件测试 | 区分列入比较、重新训练目标和有控制的组件干预。表格可以支持有清晰目标与比较对象的比较类证据。 |
| 数据集及其他资源复用 | 确认实际使用的对象与动作。新版事实可进一步区分代码、模型、组件、协议、实际使用与联合评测。已采用数据和仅在基准上测试各有相应判定。 |
| 背景引用、负面引用、无法判断 | 区分背景提及、针对目标的明确批评和缺乏充分归属证据的情况。存在否定、假设、转述或组引时按原文范围审查。 |

`legacy` 可在无模型时运行保守规则，规则综合动作词、对象、章节和引用锚点。配置模型后按结构化提示比较目标贡献、引用动作和上下文，核对返回枚举、原文、位置和归属。新版自主读取把当前可见片段、调查工具、已保存事实和拒绝理由交给模型。模型决定下一步阅读、补证、提交或停止。程序检查可用动作、版本、逐字短引、主体、对象、受益人和作用范围，已合格主张即时入账。H4/H5 与 V3–V5 包含独立模型复核或完成性复审，V6 系列和 V7/V8 的单关系阅读以一个调查 Agent 配合程序校验和提交回执为主。支持证据相互矛盾时保留修订或待查问题。

旧报告使用九类 `Kind`（表中行为映射为方法采用、方法扩展、明确正面评价、性能验证、基线比较、数据集复用、负面引用、背景引用、无法判断），允许保留多个支持标签。`VERIFIED` 表示通过系统校验，`NEEDS_REVIEW` 表示现有材料仍需复核，`UNVERIFIABLE` 表示未取得可完成核查的全文。新版 `claims` 记录更细的事实和补充证据，按兼容规则投影为旧用途标签。V8.9 在完成分类之外另保留已入账的事实状态 `documented_use`，可用于查看有具体行为证据但整条关系尚未完成分类的情况。

**高价值证据。** B 类要求目标有明确正向评价、方法采用或方法扩展。通用导出要求关系已核验、有文档及参考条目，且出现可归属的独立正文锚点、原文短引、目标贡献和引用动作，并满足程序置信阈值。A 类继承 B 类要求，再核对重要引用者或团队身份及作者重合门槛。V7/V8 在逐关系结果中同时记录作者独立性与调查停止状态，评测可分口径复算。身份对应到署名位置，论文中的评价与行为归于作者集体。数据、协议的普通使用和比较有独立证据含义。A、B 论文数、关系数和证据数分别统计。 [引用分析](src/citationscope/analysis.py) · [主张准入](src/citationscope/claims.py) · [自主执行](src/citationscope/research_runtime.py) · [高价值判定](src/citationscope/high_value.py) · [V8.9 状态](src/citationscope/v89.py)

### 2.6 引用者、研究团队与独立性

先按论文署名和题录生成人员与机构索引，再核对 OpenAlex、ORCID、官方机构或团队页面、荣誉名录、稳定标识和已发表作品。`research_sources` 可以提供公开入口。重复署名和机构匹配用来调查，ORCID 自报内容可留作线索。团队关系需有官方页面、项目或技术报告与当前引用论文的绑定依据。公开身份、荣誉及其年份、论文作者位置和原文语义分别记录。共同作者的稳定标识、题录机构和首页署名用于独立性判断，同名未消歧时保留不确定性。

V8.1 起可查 ACL、ISCA 名录，后续补充 ELLIS 及版本约束的公开档案。V8.6 的独立身份审计要求名录快照完整、作者姓名和署名位置唯一、PDF 首页机构对应，并校验题录稳定标识或严格匹配的 DBLP 补证。荣誉晚于论文发表时记录时间差。后续实验在同一 PDF 上复用冻结的身份核验输入。 [通用身份核查](src/citationscope/identity.py) · [人物和团队档案](src/citationscope/research_profiles.py) · [人物调查](src/citationscope/person_research.py) · [V8.6](src/citationscope/v86.py)

## 3. 主 CLI 的安装与运行

在项目根目录执行。项目要求 Python 3.11 或更新版本。Windows Python 3.13 可先用 `requirements-win-py313.txt` 安装锁定依赖。已有本地 `.env` 时可直接编辑当前配置。

```powershell
py -3.13 -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -e ".[test,web]"
Copy-Item .env.example .env
python -m citationscope.cli --help
```

| 设置 | 用途 |
| --- | --- |
| `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL` | OpenAI-compatible Chat Completions。按服务商填写兼容地址，模型收到公开题录及论文片段。 |
| `OPENAI_REQUESTS_PER_MINUTE`、`MODEL_TIMEOUT`、`MODEL_RETRIES`、`DISABLE_THINKING` | 控制模型调用速率、超时、重试和服务商支持的推理开关。 |
| `OPENALEX_API_KEY`、`SEMANTIC_SCHOLAR_API_KEY`、`SCHOLARLY_EMAIL` | 学术来源访问。联系邮箱用于 Unpaywall 和 Crossref。 |
| `OPENALEX_REQUESTS_PER_MINUTE`、`SOURCE_WAIT_SECONDS` | 图谱限速、等待受限来源的时间。HTTP 客户端记录来源状态并共享适用的冷却。 |
| `HARNESS_VERSION`、`RESEARCH_LEVEL`、`RESEARCH_STEPS`、`RESEARCH_WORKERS` | 选择实现与单关系步数。`RESEARCH_LEVEL` 在 `legacy` 生效，其他主 CLI 版本启用研究级别 5。并发用于互相独立的关系。 |
| `HARNESS_DISABLE`、`CITATION_GRAPH_LIMIT` | 前者为 JSON 数组，可禁用对应版本支持的 `retrieval`、`progress`、`claims`、`people`、`entities` 机制。后者用于 V6.8 的每作图谱候选上限。 |
| `WEB_SEARCH_PROVIDER=tavily`、`TAVILY_API_KEY`、`GITHUB_TOKEN`、`HF_TOKEN` | 公开网页、GitHub、Hugging Face 采集。未配置的能力按相应模块规则回退或跳过。 |

范围 JSON 的身份字段包括 `scholar`、`scholar_zh`、`institution`、`institution_zh`、`homepage` 和 `orcid`。`from_year`、`to_year`、`focus` 设定范围，`representatives`、`pilot_works`、`pilot_size`、`metadata_pool`、`candidates_per_work` 和 `fulltext_limit` 控制选作、试查及调查规模。`seed` 用于可复现抽样，`http_budget`、`llm_budget` 和 `author_followups` 限制资源投入。可参照 `configs/quick.json`、`standard.json`、`deep.json` 或 `research-small.json`，为自己的学者填写明确身份。 [参数实现](src/citationscope/models.py) · [环境模板](.env.example) · [示例配置](configs/)

### 3.1 从零调查或分阶段运行

以下使用仓库内的范围配置演示。正式自主调查需要模型，预检用于确认公开来源可达性。所有全局参数置于子命令前。

```powershell
$env:HARNESS_VERSION = 'V6.7'
python -m citationscope.cli --config configs/kaiyu-v67-main.json --run-id study-preflight preflight
python -m citationscope.cli --config configs/kaiyu-v67-main.json --run-id study-example run
python -m citationscope.cli --run-id study-example stats
```

| 子命令 | 行为 |
| --- | --- |
| `preflight` | 检查主页和学术来源，保存预检结果。新版使用独立的预检编号。 |
| `run` | 发现、核查、导出，可用原编号续跑。 |
| `discover` | 消歧学者、选代表作并冻结引用候选，导出当前已知信息。 |
| `analyze` | 对已有运行的候选继续核查并更新报告。 |
| `report` | 读取本地 SQLite，重建当前报告和结构化导出。 |
| `stats` | 输出已保存的覆盖统计。 |

需要分阶段时，将 `run` 换为 `discover`，随后用同一编号执行 `analyze`，可再用 `report`。`--data-dir` 和 `--output-dir` 默认 `data`、`outputs`。`--cache-only` 让主 CLI 只使用本地学术与全文缓存，模型仍可能请求服务。新版运行把范围、模型、配置和代码签名与编号绑定，改模型、版本或采样条件时使用新编号。只有已有调查计划，且改动限于代码签名等受控字段时，可使用 `--resume-repaired-harness analyze` 并保留修订事件。 [CLI 实现](src/citationscope/cli.py)

### 3.2 A、B、C 层与同样本复算

| 层级 | 固定输入 | 测量范围 |
| --- | --- | --- |
| A | 明确的学者范围 JSON | 从消歧、代表作选择、检索直到全文证据和导出。 |
| B | `{"layer":"B","works":[...]}`，其中 `works` 为冻结的 `Paper` 元数据 | 跳过选作，重新发现候选、调度和阅读。适用于测试 V6.8 联合选文。 |
| C | `{"layer":"C","works":[...],"pairs":[...]}` | 固定关系与 PDF，比对原文定位、Agent 阅读、主张和校验。每个 `pair` 含 `edge` 与 `document`，文档路径相对于输入 JSON，提供预期 SHA-256。可另带 `sources` 保存原始来源快照。 |

```powershell
$env:HARNESS_VERSION = 'V6.8'
python -m citationscope.cli --config configs/kaiyu-v67-main.json --research-input data/fixed-works.json --run-id study-b run

$env:HARNESS_VERSION = 'V5'
python -m citationscope.cli --config configs/kaiyu-v67-main.json --research-input data/fixed-documents.json --run-id study-c run
```

B 层可由旧归档 `representatives.json` 取出各行的 `paper` 生成 `works`，C 层另需配齐原始 PDF 和相应关系。C 层 Agent 以冻结原始材料重新证实文档和定位，按相同文档 SHA 配对。旧版同样本复算路径为 `HARNESS_VERSION=legacy` 或 `V0` 下的 `--reuse-from <旧编号> --same-sample`。省略 `--same-sample` 时复用发现快照并允许重新调度。新版固定样本用 `--research-input`。 [固定输入验证](src/citationscope/research_experiments.py) · [实验设计](RESEARCH_HARNESS.md)

## 4. Agent 方法与版本演进

### 4.1 主 CLI 内的各代方法

| 版本 | 实现变化与用途 |
| --- | --- |
| `legacy` / H0–H5 | `RESEARCH_LEVEL=0` 为固定流程，使用规则或模型分类并支持盲审。H1 让模型选择有限的选文、检索、人物与文档动作。H2 加入重建参考条目、比较著录和换版本。H3 加入竞争解释、方法与实验段落。H4 加入独立逐项复核、退回补查与保留有效主张。H5 强化评价对象、重训依据、重复动作与停止复审。 |
| V0 | 将 H5 作为版本化对照，可接入显式固定实验输入。 |
| V1 | 增加主动检索、来源健康、共享限速与受限来源重试。 |
| V2 | 增加关系级状态、已见证据、未决问题、动作指纹与进展管理。 |
| V3 | 增加多主张、独立复核和完成性审查，通过的主张即时入账。 |
| V4 | 增加人物双向调查，从候选作者及研究方向发现公开身份线索。 |
| V5 | 加入跨版本 Work 归并，以及稳定标识、署名和机构支持的独立性判断。 |
| V6 | 每条关系由单 Agent 决定如何阅读、提交或结束，程序独立校验每个事实。 |
| V6.1 | 加强关系内的工具协议、事实短标识与证据绑定，显式记录未完成或无法确认结果。 |
| V6.2 | 提供随进度变化的可执行动作和可见锚点，返回结构化拒绝理由。 |
| V6.3 | 对结束时被拒的提交提供一次可校验的纠正机会。 |
| V6.4 | 以原文的最小可归属单元校验引语，并提供逐锚点诊断。 |
| V6.5 | 原则上每个事实绑定一个可见主来源，可提供精确限定语。 |
| V6.6 | 分开验证动作与结果的上下文证据，辅助片段保留对应权限。 |
| V6.7 | 返回程序实际保存的结果回执并记录阅读历史，为本地 CLI 默认。 |
| V6.8 | 同一个选文 Agent 比较图谱与主动检索线索，增加受控的目标版本归并和锚点补查。 |

要运行旧 H 级别，先显式设置 `$env:HARNESS_VERSION='legacy'`，再指定 `$env:RESEARCH_LEVEL='0'` 至 `'5'`。旧运行说明中关于默认值的描述适用于当时版本。本地 CLI 的默认由 `cli.py` 决定，作为 Python 对象单独构建的 `Settings()` 则受其构造默认与 `.env` 影响。V6 固定 PDF 的历史配对入口 `python -m citationscope.v6_pair` 提供 `audit`、`dry-run`、`smoke`、`quick`、`resume`。`tools/run61.py` 提供 V6.1 的试跑与续跑，`replay61.py`、`results61.py`、`handoff61.py` 用于相应归档复盘。 [自主模式](RESEARCH_AGENT.md) · [主流程机制](RESEARCH_HARNESS.md) · [V6 配对](V6_RUNBOOK.md) · [V6.7](src/citationscope/v67.py)

### 4.2 V7 系列的固定组与自适应实验

V7 使用固定配置中的目标论文。E1 比较 M0 基础分层抽样、M1 规则排序和 M2 Agent 选文。E2 从同一 M2 首批开始，Fixed 按冻结顺序追加，Adaptive 可选追加阅读、补搜或停止。`auto` 从无强制首批开始。各组共享兼容的已完成物理阅读，以论文关系和文档版本为单位去重，并按首批、追加及并集分别度量。关系阅读沿用 V6.7 系协议，并限制可用动作、轮次、请求和可见证据。账本在请求发送前预扣，超时和显式重试纳入预算。

```powershell
python -m citationscope.v7 dry --out outputs/v7-local-new
python -m citationscope.v7 sources --out outputs/v7-local-new
python -m citationscope.v7 paired --out outputs/v7-local-new
python -m citationscope.v7 report --out outputs/v7-local-new
```

`dry` 可离线检查计划，`sources` 预检并准备来源，`smoke` 是小规模真模型试跑。中断后用同目录的 `resume`。`auto` 使用独立新目录。将模块名换为 `v71`、`v72` 或 `v73` 可进入相应版本。后两者需要既有 V7.1 冻结输入及本地 PDF，各版本自己的 `main()` 会设置目标表和实验模型。

| 版本 | 使用的方法 |
| --- | --- |
| V7 | 固定引文池、规则排序、候选卡、Agent 选文与固定量对照。 |
| V7.1 | 合并引文方向与别名的题录扩搜，单列检索线索，并对各路候选使用同一阅读和证据标准。 |
| V7.2 | 对冻结题录与 PDF 重新定位，预览提供锚点、紧邻下句和组引。明确共同主体和同段绑定时允许邻句补证，记录两个片段。 |
| V7.3 | 增加互补证据预览、目录与锚点导航、未读与被拒反馈，追踪展示及实际用于事实的锚点。 |

`report` 汇总本地归档。`tools/compare_v71.py`、`compare_v72.py --version V7.2` 或 `--version V7.3`、`audit_v73.py`、`v7_reference_audit.py` 是基于冻结输入的审计入口。部分脚本使用历史默认目录，具体依赖见运行手册。 [V7 系列手册](V7_RUNBOOK.md) · [V7 入口](src/citationscope/v7.py) · [V7 归档汇总](src/citationscope/v7_report.py)

### 4.3 V8.0–V8.9 的筛选与证据阅读

`citationscope.v8` 用固定作品表、学者、年份、来源组合、筛选预算、阅读名额和模型配置隔离实验。`select` 生成包含题录、排序与决策指纹的 `selection.json`。`read` 重新校验配置、选集、输入和代码签名，按冻结顺序深读。每条引用关系单独检查点，不同论文可并行执行。V8.6 起用预先冻结的选集与身份输入，因此入口拒绝重新 `select`。

| 版本 | 检索、筛选或深读方式 |
| --- | --- |
| V8.0 | 多路轮换检索池，先获取公开 PDF 并定位证据，模型分批评估证据潜力，再按优先级、渠道和身份线索组合排序。 |
| V8.1 | 增加图谱年代切片、arXiv 提及、荣誉名录线索和覆盖重排。身份核验交叉检查署名、稳定标识、机构和名录快照。 |
| V8.2 | 只读冻结预览的原始字段，丢弃旧排位和理由。稳定打乱卡片后，每个目标一次全池比较并冻结模型选出的 Top N。程序验证 ID、名额和重复项。 |
| V8.3 | 更换部分固定目标并重新收集预览材料，引入 ELLIS 线索与结束前的缺口反馈，保持同一关系的阅读决策连续。 |
| V8.4 | 全局比较同时输出带角色的目标贡献和选中理由。阅读阶段依据冻结贡献区分方法、数据、基准、任务和工具。 |
| V8.5 | 以受控条件恢复等价的作者年份重复条目与附录锚点，记录来源和恢复方式，并补充可核查的 ELLIS 名录线索。 |
| V8.6 | 在冻结选集和同 PDF 上执行单独的身份审计，支持受控题录补证和作者机构绑定。模型提出调查线索，程序核验后才授予身份状态。 |
| V8.7 | 原文定位补充合格邻句、有限跨页重组与后续命名使用，限制每类片段可支撑的主张。被拒提案区分已修正、明确撤回和仍有实质缺口。 |
| V8.8 | 在同一阅读器内细化对象和证据范围。将训练设置、基线与技术继承分开，分别检查数据实际使用、共同评测和可回绑定的短引。 |
| V8.9 | 沿用 V8.7 的阅读分支，对可无损搬移的 `joint`、`beneficiary`、`reason` 字段按事实层归位，保留冲突供校验。调整结束时对实质缺口与可选细节的处理，分别报告已保存事实与最终分类。 |

V8.0–V8.5 可用下列方式从新目录运行，选择相应 `configs/v8*.json`。配置引用的上游冻结目录、快照及本地 PDF 取决于版本。运行会调用模型，初期版本也可能访问学术来源。

```powershell
python -m citationscope.v8 select --config configs/v81.json --out outputs/v81-local-new
python -m citationscope.v8 read --config configs/v81.json --out outputs/v81-local-new
```

V8.6 可用 `python tools/identity_v86.py --config configs/v86.json --catalog <本地身份档案目录> --out <新实验目录>` 准备选集和身份，再用相同配置运行 `v8 read`。身份档案需包含 `public-profiles.json`、`bibliographic-links.json` 及原始快照。已有同一冻结选集时可用 `--reuse-leads`。

V8.7–V8.9 从已经冻结并核对哈希的 V8.6 输入中取配置所选目标，验证 PDF、关系、名单和身份。用 `tools/prepare_v87.py` 的 `prepare(config, output)` 生成新目录后再运行 `v8 read`。下面示例使用 V8.9。`tools/prepare_v87.py` 独立运行的默认输出是历史 V8.7 目录，复算用新路径。

```powershell
python -c "from pathlib import Path; from tools.prepare_v87 import prepare; prepare(Path('configs/v89.json'), Path('outputs/v89-local-new'))"
python -m citationscope.v8 read --config configs/v89.json --out outputs/v89-local-new
```

审计脚本 `tools/evaluate_v8.py`、`audit_v8.py`、`audit_identity_v81.py`、`compare_v82.py`、`audit_v85.py`、`audit_v86.py`、`audit_v87.py`、`audit_v88.py`、`audit_v89.py` 读取相应实验归档。旧版筛选覆盖评测在 `select` 后即可进行，深读后再做关系、原文、身份及同 SHA 配对。V8.9 的 `tools/state_v89.py` 首次在相应默认目录准备补充批次，目录已存在时切换为审计用途。 [V8 入口](src/citationscope/v8.py) · [V8.0 手册](V8_RUNBOOK.md) · [V8.1 手册](V81_RUNBOOK.md) · [V8.2 手册](V82_RUNBOOK.md) · [冻结输入工具](tools/prepare_v87.py) · [V8.9 审计](tools/audit_v89.py)

### 4.4 V8.9 按方向选一篇代表作

工具先从 `configs/kaiyu-publications/` 或 `--source` 指定的同学者归档读取已发表作品和归属，按年份过滤并归并版本。可使用对话系统、语音合成、多模态交互或英文词组，按标题命中、摘要命中与未命中排序。方向为空时统一按基础学术分排序。指定方向时，成熟且近年有引用记录的作品可获得持续影响加分，模型可为最高匹配层的短名单推荐一篇并加分。模型不可用、输出无效或指定 `--offline` 时使用规则。无方向匹配时停止。选定后才以 DOI 查找 V8.9 冻结库，缺冻结条目时保留排名并停止。配齐原始 PDF 后，才会生成可读配置和 `read/selection.json`。

```powershell
python tools/choose_v89.py --focus "对话系统" --out outputs/study-by-topic
python -m citationscope.v8 read --config outputs/study-by-topic/config.json --out outputs/study-by-topic/read
```

`--offline` 仅用于选作，不改变后续 `read` 的模型调用。原 `works` 保留冻结目标表，本次实际调查范围由生成配置的 `inputs` 与 `read/selection.json` 的 `targets` 决定。 [按方向选作工具](tools/choose_v89.py)

## 5. 开源、学术社区与产业影响

### 5.1 代表作资源关联与下游复用

主流程的 `ecosystem.py` 从论文摘要、项目名、已知资源入口发现 GitHub 仓库和 Hugging Face 模型、数据集、Spaces，以 README、论文标识、摘要链接或平台标签校验归属。平台的 Stars、Forks、Likes、下载量及快照时间独立保留。旧 `downstream.py` 额外核查明确的模型卡基础模型、微调、移植、量化声明和已知公开托管 API 文档。结果分别进入 `ecosystem.json` 和 `adoption.json`，其中 API 文档支持服务可用这一结论。 [平台关联](src/citationscope/ecosystem.py) · [旧版下游核查](src/citationscope/downstream.py)

正式代表作专项 `ecosystem_impact` 提供以下采集模块。

| 方法 | 如何校验和解释 |
| --- | --- |
| GitHub Fork | 先确认上游仓库及 Fork 关系，择优看 README 和默认分支 Compare，并结合模型区分移植、扩展、优化或复现。普通 Fork 仅表示仓库关系。 |
| GitHub Issues | 排除 PR，从 Issue 正文和有限评论中核对使用、集成、复现、扩展等行为，区分作者与外部开发者。 |
| Hugging Face 衍生 | 用已归属的基础模型、项目名和别名搜索模型卡，校验一个或多个 `base_model` 及其原文声明，保留衍生类型和发布者关系。 |
| 技术博客与产业网页 | Tavily 搜索并按 URL 合并候选，批量提取正文或回退直接读公开网页。模型按可回查原文区分实践教程、社区讨论、公开托管、企业采用、产品集成与生产部署等。 |

```powershell
python -m citationscope.ecosystem_impact study-example
python -m citationscope.ecosystem_impact study-example --only github
python -m citationscope.ecosystem_impact study-example --only huggingface
python -m citationscope.ecosystem_impact study-example --only web --refresh
```

`--config` 接收专项 JSON，配置各渠道候选与深查上限、缓存时效、HTTP/模型预算和项目别名。无模型时可继续核查明确的 Fork 关系和模型卡衍生。`python -m citationscope.web_search --check` 会做真实 Tavily 搜索和提取，用于检查连通性。 [代表作专项入口](src/citationscope/ecosystem_impact.py) · [预算与证据模型](src/citationscope/impact_common.py) · [GitHub Fork](src/citationscope/github_forks.py) · [GitHub Issues](src/citationscope/github_issues.py) · [Hugging Face](src/citationscope/hf_derivatives.py) · [网页采集](src/citationscope/web_impact_search.py)

### 5.2 学者整体影响

学者专项以运行的学者身份和官方主页为起点，构建含姓名别名、机构、学术标识、团队、已核验平台账号、候选账号和证据的 `ScholarProfile`。它有三部分。

1. **开源生态。** 从官方主页和团队链接查账号归属，按账号分页列出仓库、模型，校验直接链接或发布归属，再深查项目和外部复用。区分学者项目、团队项目、团队自有活动、外部 Fork、第三方采用和模型衍生。GitHub 保存分页和项目任务进度。
2. **学术社区。** 从可归属的发表目录及确认的作者标识补充作品，聚合跨作引用，分别统计目录规模、纳入作品、有引文数据的作品、关系数和去重引用论文数。`academic_selection=resume` 优先沿用历史入选项，`balanced` 结合被引量及主题、年份、类型覆盖重新选取。
3. **产业与技术社区。** 使用已核验项目、团队、学者和有公开关联依据的企业作为查询锚点，优先覆盖使用、集成、教程、复现及部署等场景。查询按锚点与动作分配预算，并可依据首轮线索定向追查。网页按 URL 归并并分配深查名额，使用 Tavily 单页快照、批量抽取和直接读取回退。

产业与社区分类先确认正文与目标关联，再校验结构化类别和可逐字回查的摘录。程序检查发布者、作者或平台账号与学者或团队的关系，区分第三方、一方来源与尚不确定的来源。企业行为需有具体行动、发布者与目标关联，支持对归属企业自述做单独核验。学者直接参与和关联企业自身的应用有不同范围。计划、假设、演示、普通提及与已部署分别判断，可记录明确停用的反证。搜索摘要用于择页，正式证据保留正文来源、摘录、采集日期、快照和哈希。 [学者专项入口](src/citationscope/scholar_impact.py) · [学术与产业实现](src/citationscope/scholar_community.py) · [搜索缓存](src/citationscope/web_search.py) · [产业提示词](prompts/scholar_industry.md)

```powershell
python -m citationscope.scholar_impact study-example
python -m citationscope.scholar_impact study-example --only academic --cache-only
python -m citationscope.scholar_impact study-example --only open_source
python -m citationscope.scholar_impact study-example --only industry
```

两套专项都支持 `--config`、`--data-dir`、`--output-dir`、`--refresh` 和 `--cache-only`。专项的缓存模式限制新增 HTTP 和模型请求，`--refresh` 用于刷新公开快照，两者互斥。`suite` 可根据运行配置中的 `ecosystem_impact.enabled` 或 `scholar_impact.enabled` 执行专项。结果共享 `ecosystem_impact.json`，学者专项位于 `scholar_impact`，各自统计。证据状态为 `verified`、`candidate` 或 `rejected`。最新尝试的模块状态与之前有效覆盖分开。学者专项完整结果替换对应模块快照，部分结果合并可回查记录，失败或跳过时保留有效历史。对应文件通过租约与原子写入更新。未覆盖的指标和平台快照值按原有状态呈现。 [专项归档](src/citationscope/ecosystem_impact.py) · [学者归档合并](src/citationscope/scholar_impact.py)

## 6. 缓存、续跑与工作台

### 6.1 本地存储与回查

| 位置或文件 | 内容 |
| --- | --- |
| `data/citationscope.sqlite3` | WAL 模式下按运行存配置、冻结范围、HTTP 与模型响应索引、证据、事件、运行租约和限速状态。 |
| `data/blobs/` | 内容寻址的原始响应和 PDF，用 SHA-256 校验。C 层为声明的固定来源与文档单独绑定缓存。 |
| `outputs/<run>/manifest.json`、`scholar.json`、`research_config.json` | 配置、学者档案和运行指纹。研究配置会记录模型、源码、提示词和输入签名。 |
| `representatives.*`、`representative_ranking.json`、`citation_search.json`、`candidates.jsonl` | 作品归属、打分、试查和选作理由，检索来源、候选关系和冻结顺序。 |
| `documents.jsonl`、`spans.jsonl`、`evidence.*` | 对应 PDF、页码、上下文、锚点、参考条目和用途判定。 |
| `identity_evidence.*`、`important_people.json`、`important_teams.json`、`high_value_evidence.*` | 可回查的署名身份和团队资料，以及 A/B 证据。 |
| `events.jsonl`、`agent_decisions.jsonl`、`research_traces.jsonl`、`impact_claims.jsonl` | 来源观察、工具动作、回执、停止原因和已确认主张。研究轨迹与主张文件取决于所用版本。 |
| `raw_sources.jsonl`、`raw_metadata.jsonl.gz`、`evidence_gaps.json`、`review_queue.csv`、`revisions.jsonl` | 来源与原始元数据快照、待补证内容、人工核查队列和历史修订。 |
| `coverage.json`、`validation.json`、`impact_metrics.json` | 冻结样本的覆盖、自动核验及注明来源与日期的影响指标。 |
| `report.md`、`report.html`、`explore.html` | 中文报告、可离线打开的 HTML 和引用证据探索视图。 |
| V7/V8 的 `selection.json`（V8）、`*-snapshot.json`、`relations/`、`requests.jsonl`、`freeze.json` | 保存冻结输入、逐关系记录、请求账本和版本配对所需指纹。该类目录结构随实验变化。 |

HTTP 客户端区分缓存命中和真实请求，保存公开快照、源状态，并共享适用的限速与冷却。模型客户端记录请求结果，按端点、模型、提示词和请求体复用有效响应。关系检查点保留已确认结果与未决项。正常中断后用原入口和同编号继续。主流程 `python -m citationscope.recovery study-example --retry` 适用于已完成分析后的同样本迟到全文与定位复核。省略 `--retry` 时，学术文档只用本地缓存，模型仍可能请求服务。复核保留原样本并归档替换前的证据。报告重导出可用 `report`。 [存储层](src/citationscope/store.py) · [HTTP 客户端](src/citationscope/http.py) · [模型客户端](src/citationscope/llm.py) · [补查](src/citationscope/recovery.py) · [导出](src/citationscope/reporting.py)

### 6.2 本地工作台

```powershell
python -m citationscope.console
```

打开 `http://127.0.0.1:8765/`，用运行下拉框或 `?run=<运行编号>&view=<视图>` 切换归档。导航分为调研工作台（`home` 调研总览、`rank` 代表作筛选、`evidence` 证据浏览）、影响力分析（`graph` 影响力图谱、`eco` 开源与产业）和智能体（`replay` 调查回放、`eval` 实验评测）。`new` 为独立的发起调研入口。移动端通过顶部按钮展开导航，发起按钮的悬停文字保留深色，展开面板使用中性阴影。 [页面结构](src/citationscope/static/index.html) · [导航和路由](src/citationscope/static/console.js) · [工作台样式](src/citationscope/static/style.css)

| 页面 | 操作与口径 |
| --- | --- |
| 调研总览 | 查看覆盖漏斗、引用用途分布和代表作影响力对比矩阵。矩阵行对应代表作，列包括高价值论文、正面评价、方法采用与扩展、基线比较、数据集复用、背景引用和知名学者。点击非空单元格筛选同页证据列表。论文可占多个用途列，学者列按 `person_id` 去重。 |
| 证据浏览 | 按作品、用途、核验状态或关键词查找引用关系。详情用 `evidence_id` 关联短引、上下文、分类、身份、复核说明和轨迹。关系详情与原文定位均可查看对应页。 |
| 影响力图谱 | 切换论文关系、知名学者网络或贡献传播，后两项用于冻结归档。打开特定图谱可指定 `view=graph&board=papers`、`board=people` 或 `board=flow`。节点详情可跳转原文，具备轨迹的冻结记录可继续查看调查回放。 |
| 开源与产业 | 在代表作影响与学者整体影响之间切换，由专项归档提供案例、来源与统计。 |
| 调查回放 | 先选代表作和引用论文，再用上一步、下一步、进度条或播放按钮按归档顺序查看。每步显示调查问题、工具与片段、提交回执和校验反馈，右侧优先定位本步新增片段。页面要求冻结归档具有逐步日志和片段索引。 |
| 发起调研 | 从 `quick`、`standard` 或 `deep` 模板生成范围。填写学者、机构、主页、起始年和调查量。正式全文预算至少为代表作数量。 |

### 6.3 影响图谱、回放和 PDF 定位的实现

- **论文关系。** 以选中代表作为起点，按主要证据类型分组，默认展示有归档高价值证据或已核验学者关联的论文，可切换全部引用。浏览器先按稳定标识归并论文，缺少标识时可用题名与年份受控匹配。保留同一节点对应的关系入口和其他用途。
- **知名学者网络。** 以目标作品和已核验引用者为两侧，按人与引用论文关系去重。连线粗细表示该作品下关联的论文数量。点击作品缩小关注范围，点击学者可看署名论文、机构与身份来源。引用评价归于论文作者集体。
- **贡献传播。** 将归档高价值证据构成「原始贡献 → 引用用途 → 后续工作」三列。每条流带对应某篇引用论文的一种已确认用途。技术主题由人工从原文归纳，按片段 ID 显示，缺主题映射时归入「其他贡献」。点击流带或节点可查短引与原文。
- **回放与预览。** 冻结关系适配器提供逐轮步骤和原文片段索引。浏览器把当前作品、证据与图谱、回放状态关联。`POST /api/preview/{digest}` 收到 PDF 页码和短引后，用 PyMuPDF 取得词坐标，规范化文字并寻找完整匹配或合格的部分匹配，按行合并坐标并渲染高亮页图。满足条件时附带下一页。界面区分精确匹配、部分匹配和仅定位到页。缺少本地 PDF 或预览失败时，使用归档短引及可用的公开全文链接。 [图谱与回放](src/citationscope/static/boards.js) · [证据列表与阅读器](src/citationscope/static/console.js) · [PDF 渲染](src/citationscope/console_preview.py)

### 6.4 工作台接口与归档兼容

| 接口 | 用途 |
| --- | --- |
| `GET /api/runs` | 从本地目录列出可展示的运行与配置模板。已有冻结的 V8.9 主批次和补充批次时，提供合并查看入口 `v89-full`。 |
| `GET /api/result/{run}` | 从允许的文件中读取主 CLI 导出或适配冻结关系。对有 `coverage.json` 且 `scope.json` 标记为 `9.2` 或 `9.3` 的展示归档，可读取 JSON 格式的 `agent`、`research_traces`、`impact_claims`，并按证据编号附上 `review_notes.json` 的独立复核备注。调查版本的入口见第 4 节。 |
| `GET` 或 `HEAD /api/pdf/{digest}` | 先按文档 SHA-256 查 `data/blobs/`，再查各归档的 `cache/blobs/`。客户端可通过带页码的链接打开本地 PDF。 |
| `GET /api/live` | 读取本地 SQLite 的任务进度。网页在发起调研后更新该任务状态，服务可识别外部 CLI 运行。 |
| `POST /api/start`、`POST /api/control/{run}/{action}` | 启动或控制工作台创建的 CLI 子进程。暂停结束当前进程，继续使用相同运行编号和检查点。启动时校验正式全文预算。 |

[接口实现](src/citationscope/console.py) · [冻结归档适配](src/citationscope/console_archive.py)

## 7. 评测、复盘与课程交付

| 方法 | 输入与口径 |
| --- | --- |
| 覆盖和自动校验 | 以冻结候选、全文尝试、取得全文、正文定位、用途中已验证和高价值证据等分别计数。核验 PDF 版本、引语页码、锚点、短引、关联与报告统计。报告中保留来源缺口与停止原因。 |
| 人工标注 | `evaluation/` 的模板支持引用位置、用途和身份证据。定位需在同一片段符合页码与锚点。多标签用途按关系算 micro precision、recall、F1，正向证据和个人、团队另走 `--impact`。只纳入签核样本，缺人工标注的指标为空。 |
| 参考案例命中 | `reference_eval` 和版本审计使用指定参考案例检查核心行为。冻结的历史正向保留率和参考命中率用于诊断，人工召回率取决于人工标注分母。 |
| 选作留出对照 | `holdout` 比较 S0 被引量、S1 学术综合、S2 多维、S3 试查与组合。对入围作品提供同等调查机会，测试关系隔离全部试查论文。 |
| 语义消融 | `ablation` 在固定已定位片段上比较规则、模型仅读引用句、加上下文、加目标摘要，再比较复核替换与补缺。该脚本的 H0–H4 组名表示消融条件。 |
| B0–B4 同样本配对 | `paired` 用同模型逐步增加引用上下文、目标贡献、版本与补证材料、隐藏首轮标签的复核。在同一批关系报告合格输出、差异和缺口。 |
| 版本对比与机制消融 | A 层测整体，B 层看固定作品后的发现与筛选，C 层看固定文档阅读。按相同关系和文档哈希对照，报告检索池、入选、定位、事实和严格正向的变化。可用 `HARNESS_DISABLE` 关闭对应机制。 |
| 故障与回归 | pytest 使用本地样例和模拟响应检查错版、引文歧义、格式错误、限流、超时、预算、重复动作、状态恢复及归档合并等逻辑。 |

```powershell
python -m pytest -q
python -m citationscope.evaluation outputs/study-example evaluation/local-annotations.csv
python -m citationscope.evaluation outputs/study-example evaluation/local-impact.csv --impact
python -m citationscope.reference_eval outputs/study-example
python -m citationscope.research_experiments outputs/study-c-a/research_evaluation.json outputs/study-c-b/research_evaluation.json
python -m citationscope.suite study-example --summarize
```

示例中的人工 CSV 可按 `evaluation/README.md` 从模板制作，`research_experiments` 也可用 `--human-scores` 加入独立签核表。`suite` 的完整模式会调用模型并重算下游证据、留出、消融和配对，依赖相应的历史对照归档、已完成调查及本地缓存。`--summarize` 要求已有 `holdout.json`、`ablation.json` 和主调查完成记录，存在 `tests/test_harness.py` 时运行故障测试。`micro_eval --offline` 是依赖指定历史归档、模型配置及本地缓存的固定文档诊断。`cached_pairs` 与 `resume_missing` 为历史特定运行的补汇总和缺项恢复。 [标注方法](evaluation/README.md) · [评测入口](src/citationscope/evaluation.py) · [运行对比](src/citationscope/research_experiments.py) · [完整实验入口](src/citationscope/suite.py)

离线交付可直接读取 `report.html`、`explore.html`、CSV 和 JSON。打开公开原文视来源可访问情况而定，完整离线证据重算需要对应 PDF 和原始快照。课程材料可用 `python tools/make_course_materials.py outputs/study-example --output data/course-materials` 从常规调研归档生成，脚本用 PyMuPDF 生成报告 PDF，用 Pandoc 生成演示文件。现有脚本的标题和汇报文案沿用首轮课程主题。已有材料位于 `deliverables/`。 [课程材料脚本](tools/make_course_materials.py)

本次文档核对还执行了项目全量测试。既有失败在 `test_selection_audit_and_manual_choice`，测试要求两个排除条目分别留在排名审计中，现有实现先将同一作品版本归并，再输出一个排除条目。 [相关用例](tests/test_research_impact.py) · [选文归并实现](src/citationscope/discovery.py)
