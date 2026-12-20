# CitationScope · ScholarLens

上海交通大学自然语言处理课程项目。以俞凯教授为首轮调查对象，筛选其代表作，检索发表后引用这些论文的文献，核查正文引用及作者公开身份，生成可回查的中文调研报告。

## 快速启动 Demo（V8.9）

在项目根目录（含 `pyproject.toml`）打开终端。需要 Python 3.11 或更高版本。浏览已有结果无需配置 API Key、下载 PDF 或重新运行实验。

**Windows PowerShell** 首次运行时执行全部三行，后续只需执行最后一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[web]"
.\.venv\Scripts\python.exe -m citationscope.console
```

**macOS / Linux** 同样只需首次创建环境并安装依赖。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[web]"
.venv/bin/python -m citationscope.console
```

保持终端运行，打开 [V8.9 三篇代表作调研总览](http://127.0.0.1:8765/?run=v89-full&view=home)。选择 StateNet、F5-TTS 或 META-GUI，查看 60 篇引用文献的检索过程、影响力图谱、原文证据和 Agent 决策轨迹。按 `Ctrl+C` 停止服务。

- 如果看不到 `v89-full`，请确认从项目根目录启动，并保留仓库中的 `outputs/v89-main-01/` 和 `outputs/v89-state-01/` 两个完整归档。
- 如果默认端口 8765 已被占用，可将启动命令中的 `-m citationscope.console` 替换为 `-m uvicorn citationscope.console:app --host 127.0.0.1 --port 8767`，再打开 [备用端口的 Demo](http://127.0.0.1:8767/?run=v89-full&view=home)。

## 新调查默认自动选择代表作（V9.0）

配置模型后，命令行和工作台新建任务共用 `discover → analyze → export` 流程。未设置 HARNESS_VERSION 时，新调查默认使用 V9.0。检查旧 .env 中是否仍显式指定旧版本。历史 Demo 的固定三篇仅供回放。

```powershell
.venv/Scripts/python -m citationscope.cli --config configs/auto.json --run-id auto-01 run
```

在学者范围配置中设置姓名、机构或主页、年份、名额和预算，无需提供论文标题。用 discover 代替 run 可只执行选作和引文检索。自动流程会消歧、合并发表版本、计算学术影响与近期增长等信号，按 pilot_works 选择试查或直接选作，然后复核代表作组合。使用相同编号续跑时复用已选作品，重新选作请换新编号。

查看 outputs/auto-01/ 下的 representative_ranking.json 获取评分与入选理由。investigation_candidates.jsonl 保存 V9.0 候选及轨迹，仅与已定位引用和规则判断一致的结果进入通用分类，候选不直接计入高价值结果。

后续版本保留自动发现作为正式入口，冻结代表作或固定 PDF 只用于显式配对实验。升级阅读器时运行 tests/test_v90.py 中的选作到报告集成测试。

## 研究与历史实验

[自主调研模式与小样本评测](RESEARCH_AGENT.md)

[V8.7 配对实验报告](outputs/v87-main-01/ScholarLens_V8_7_Analysis_Handoff.md) · [40 篇逐篇对照](outputs/v87-main-01/paired.csv) · [决策与原文](outputs/v87-main-01/chains.md)

按下方本地工作台说明启动后，打开 [V8.7 调研总览](http://127.0.0.1:8765/?run=v87-main-01&view=home)。选择 v87-main-01，通过代表作筛选查看冻结检索过程，通过图谱、证据和轨迹浏览调查结果。实验评测展示两版对照。无需模型调用或本地 PDF。复核备注独立存放，保留原始分类。实验入口为 `configs/v87.json`，与默认 CLI 版本分开。实验归档不含原始 PDF、数据库、账户配置和恢复检查点，离线重算完整审计需要原始 PDF 缓存。

[V7 选文与单 Agent 调查实验](V7_RUNBOOK.md) 提供独立的题录预检、固定池对照、正式自主入口和离线复盘命令。V7 复用 V6.7 关系阅读器，保留原命令行默认版本。

## 历史版本 V6.7

复现 V6.7 时显式设置 `HARNESS_VERSION=V6.7`。已配置的环境变量优先，旧版运行请显式指定原版本。主流程由单个 Agent 选择调查动作，程序核对原文、记录提交回执并生成已确认事实清单。以 `research_traces.jsonl` 中的 `confirmed` 和 `high_value_evidence.json` 为准，结束理由可能早于最后一次裁决。

完成下方安装并配置模型接口后，可用以下 PowerShell 命令从学者主页启动三篇代表作调查。配置文件开启 12 篇作品试查，计划每篇代表作取 15 条候选，最多核查 45 条。使用新的运行编号可隔离既有结果。

```powershell
$env:HARNESS_VERSION = "V6.7"
$env:OPENAI_MODEL = "deepseek-v4.1-flash-1017"
$env:RESEARCH_STEPS = "8"
$env:RESEARCH_WORKERS = "8"
$env:DISABLE_THINKING = "false"
python -m citationscope.cli --config configs/kaiyu-v67-main.json --run-id kaiyu-v67-example run
```

## V6.8 固定代表作验证

V6.8 复用 V6.7 的调查协议，由同一个 Agent 从引文图谱和主动检索结果中择优调查。每篇图谱默认最多 50 条，主动检索线索另计，最终调查名额由 `candidates_per_work` 控制。首次验证 `kaiyu-v68-main-3` 在调整默认上限前已冻结，每篇图谱 100 条，最多展示 80 条图谱候选，调查 15 条。修改参数时请使用新编号。

下面只从旧归档读取代表作元数据。B 层跳过选作，重新执行检索、筛选、身份核查、全文调查与导出。运行前先按上方命令设置模型和并发参数。

```powershell
$env:HARNESS_VERSION = "V6.8"
$env:CITATION_GRAPH_LIMIT = "50"
python -c "from citationscope.v6_audit import Path,read,save; save(Path('data/fixed-works.json'),dict(layer='B',works=[x['paper'] for x in read(Path('outputs/kaiyu-v67-main-3/representatives.json'))]))"
python -m citationscope.cli --config configs/kaiyu-v67-main.json --research-input data/fixed-works.json --run-id kaiyu-v68-example run
```

归档对比命令 `python tools/main67_audit.py --v68` 只读取 H5、V5、V6.7 和首次 V6.8 主实验结果，在 V6.8 目录生成 comparison。检索池命中、实际入选、入表、严格正向以及相同 PDF 配对分别统计。历史正向保留率不等于人工标注的召回率。

## 安装

需要 Python 3.11 或更高版本。PowerShell 示例：

```powershell
py -3.13 -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -e ".[test,web]"
Copy-Item .env.example .env
python -m pytest -q
```

使用 Windows 和 Python 3.13 复现实测依赖时，先运行 `python -m pip install -r requirements-win-py313.txt`，再安装本项目。对其他平台，使用 `pyproject.toml` 的依赖范围。无需激活环境时，可直接使用 `.venv/Scripts/citationscope.exe`。

在 `.env` 中填写 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL` 可启用 OpenAI-compatible Chat Completions。OpenAlex 和 Semantic Scholar 的 API Key 可选。`SCHOLARLY_EMAIL` 用于 Unpaywall 及 Crossref 的联系邮箱参数。配置项的样例见 [.env.example](.env.example)。

使用上海交大模型网关时，按 `API.md` 填写环境变量，并设置 `OPENAI_REQUESTS_PER_MINUTE=10`。模型网络请求与学术站点请求独立。`--cache-only` 将学术数据和全文限定为本地缓存，模型仍按配置调用。`API.md` 和 `.env` 已设置为本地忽略文件。

## 本地工作台与完整实验

在项目根目录启动 `python -m citationscope.console`，打开 [ScholarLens](http://127.0.0.1:8765/)。已有输出可直接浏览。完整 PDF 预览依赖本机 data 目录中的对应缓存，只带 outputs 时仍可查阅短引和原始链接。网站只监听本机，支持启动、暂停、继续由网站创建的任务。暂停会中止当前进程，恢复从已保存的关系继续，尚未归档的网络请求可能重发。命令行任务仅展示进度。

`configs/quick.json`、`standard.json`、`deep.json` 分别控制试查、候选、全文和请求预算。配置示例为 `OPENAI_MODEL=qwen4-max`、`DISABLE_THINKING=true` 和 `OPENAI_REQUESTS_PER_MINUTE=20`，密钥和兼容接口地址只在本机配置。限速和预算按进程计算，依次执行以下命令可避免多进程叠加。模型会接收公开论文元数据和原文片段，完整实验会产生 API 费用。

```powershell
python -m citationscope.cli --config configs/deep.json --run-id kaiyu-study run
python -m citationscope.recovery kaiyu-study --retry
python -m citationscope.suite kaiyu-study
python -m citationscope.console
```

- 重复相同的 run 命令可续跑。新学者请更换运行编号，并在配置中指定自己的身份来源。内置公开身份线索和部分资源入口针对俞凯。
- 深度配置从学术综合分、总被引、成熟作品与主页匹配三个排序中交替取 20 篇，每篇最多试查 8 条。试查使用语义判断，技术词为后备线索。正式调查选 5 篇，每篇最多 50 条，预先冻结核查顺序，最多核查 250 篇不同全文。评测隔离所有试查论文，正式调查保留试查线索并重新核验。历史输出保留当时配置和调度结果。
- 补证只针对当前引用与目标论文。核对 DOI、arXiv 编号、年份和引用动作，逐批扩读上下文。gap_plans.jsonl 记录补证动作，evidence_gaps.json 区分未取得全文、未匹配参考文献、未定位正文和用途不明。重要引用者与目标作者有重合或同名待确认时，只保留方法和评价证据。
- 用新的运行编号执行新调查，避免沿用历史检查点。recovery 保留样本，补查缺失全文并复核可疑定位。省略 --retry 时仅使用已有文献缓存，模型仍可联网。
- suite 运行选文留出对照、归档语义消融、固定已定位样本的 B0–B4 配对复核与故障测试。配对复核使用同一模型逐步加入上下文、贡献、版本补证和隐藏首轮标签的复核，输出合格率不代表正确率。--summarize 仅汇总已有结果，本地提供 tests/test_harness.py 时另执行故障测试。
- 开源与产业页区分平台计数、模型卡声明和公开服务。缺失数据不作零分处理，项目标签、托管服务不能证明实际用户数或部署规模。平台关联与下游证据分别在 ecosystem.json 和 adoption.json。

## 开源生态与产业专项采集

专项采集以运行中正式选定的代表作为范围，调查 GitHub Fork 及其改动、Issues 中的使用与集成讨论、Hugging Face 模型卡中的衍生关系，以及技术博客、公开托管 API 和企业应用文档。配置 `GITHUB_TOKEN` 可提高 GitHub 请求配额，`HF_TOKEN` 为可选。网页采集从 `.env` 读取 `WEB_SEARCH_PROVIDER=tavily` 和 `TAVILY_API_KEY`。配置现有模型接口可启用 Fork 改动、Issue 讨论和网页的语义分析。模型不可用时，GitHub 公开 Fork 关系和明确的模型卡衍生关系仍可按原文核查。

```powershell
python -m citationscope.ecosystem_impact kaiyu-v5-top5-all-20261217
python -m citationscope.ecosystem_impact kaiyu-v5-top5-all-20261217 --only github
python -m citationscope.ecosystem_impact kaiyu-v5-top5-all-20261217 --only huggingface
python -m citationscope.ecosystem_impact kaiyu-v5-top5-all-20261217 --only web --refresh
python -m citationscope.console
```

`python -m citationscope.web_search --check` 会发出一次 Tavily 搜索和一次正文提取，用于验证真实 API 连通性。普通测试使用 Mock 响应。

独立命令支持 `--cache-only` 和 `--config`。完整 `suite` 从该运行的调研配置读取 `"ecosystem_impact": {"enabled": true}`。在 [工作台](http://127.0.0.1:8765/?run=kaiyu-v5-top5-all-20261217&view=eco) 选择运行并查看「开源与产业」。结果写入 `outputs/<run_id>/ecosystem_impact.json`，包括案例、模块状态和错误记录。`verified` 表示有可回查的关系或行为证据，`candidate` 表示证据不足，`rejected` 表示已排除。普通 Fork 的已核验状态仅确认仓库关系。

预算配置、缓存期限、证据判定和已知覆盖边界见 [生态影响力说明](ECOSYSTEM_IMPACT.md)。

### 学者整体影响

工作台「开源与产业」可切换「代表作影响」和「学者整体影响」。后者从运行的学者身份和官方主页入手，核对团队账号和公开项目，按已确认作者 ID 补充论文目录，聚合跨作品引用，再用 Tavily 搜索产业和技术社区的公开证据。专项结果归档在同一 `ecosystem_impact.json` 的 `scholar_impact` 下，统计独立。OpenAlex、GitHub、Hugging Face 和 Tavily 共用项目已有的客户端和缓存。

~~~powershell
python -m citationscope.scholar_impact kaiyu-v5-top5-all-20261217
python -m citationscope.scholar_impact kaiyu-v5-top5-all-20261217 --only academic --cache-only
python -m citationscope.scholar_impact kaiyu-v5-top5-all-20261217 --only open_source
python -m citationscope.scholar_impact kaiyu-v5-top5-all-20261217 --only industry
~~~

默认最多处理 100 篇论文、每个已确认账号列出 30 项 GitHub/Hugging Face 资源，各深查 5 个。网页默认查询预算为 9 组，可配置至 10 组，每组最多 5 条，合并后默认深查 10 页。`--config` 接收独立预算 JSON，`--refresh` 刷新 HTTP 缓存。完整 `suite` 可通过调研配置中的 `"scholar_impact": {"enabled": true}` 启用。学术页面分别展示目录规模、纳入作品数量和有引用数据的作品数量。

分模块重跑时，完整结果替换对应快照，部分结果与历史证据合并，失败或跳过时沿用有效快照。GitHub 保存账号分页和仓库任务进度。`academic_selection` 默认为 `resume`，优先延续已入选论文，可设为 `balanced` 重新按被引量和主题、年份、类型覆盖选篇。网页优先为项目分配使用、集成、教程与复现查询，并补充学者和团队查询。`web_followup_queries` 默认最多安排 1 组线索追查，计入总预算。工作台列出引用关系、去重引用论文、模型衍生和实际采用各自的覆盖情况。[俞凯运行整改核验](SCHOLAR_IMPACT_REMEDIATION.md)

## 运行

```powershell
citationscope --config configs/kai_yu.json --run-id kaiyu-local preflight
citationscope --run-id kaiyu-local run
citationscope --run-id kaiyu-local stats
```

也可分别运行各阶段。设置不同运行编号可重新抽样或重新分类，历史记录保存在各自的运行编号下。

```powershell
citationscope --config configs/kai_yu.json --run-id kaiyu-local discover
citationscope --run-id kaiyu-local analyze
citationscope --run-id kaiyu-local report
```

全局选项 `--config`、`--run-id`、`--data-dir`、`--output-dir` 放在子命令前。相同运行编号沿用已保存调研范围，并跳过已保存的候选及证据检查点。HTTP 和模型调用预算按单次命令计，全文配额按同一运行中去重后的论文计。改用新运行编号可以用新模型再次分析，同时复用公开响应缓存。需要从网络重取所有原始数据时，可指定新的 `--data-dir`。

同样本复算和带反馈采样分别执行如下命令。二者均需要原运行的本地 SQLite 与 PDF 缓存。运行模型版前先配置环境变量。

```powershell
citationscope --run-id kaiyu-check --reuse-from kaiyu-release --same-sample --cache-only run
citationscope --run-id kaiyu-adaptive-check --reuse-from kaiyu-release --cache-only run
```

## 流程

1. `scholarly.py` 抓取主页，以机构、主页论文或配置的 ORCID 消歧，接入 OpenAlex、Crossref、Semantic Scholar、OpenCitations、arXiv 和 Unpaywall。
2. `discovery.py` 保存代表作排序与取舍，检索后续引用。通过 DOI、平台 ID 和规范化标题去重，分层挑选高被引、可获取及固定种子抽样候选。
3. `analysis.py` 按全文可获得性、不同年份与方向和已检验的定位缺口选择后续文献，在缺全文、歧义或上下文不足时换源或扩读。
4. `fulltext.py` 与 `locator.py` 通过 PyMuPDF 构建规范化参考文献与作者年份键，再在正文和表格中定位。独立身份核验在 `identity.py` 中运行。
5. `llm.py` 支持模型选文和九类引用用途分析。配置模型时超时、歧义或无法回查的输出转待复核。无密钥时运行保守规则。`evidence_validator.py` 重读已归档的 PDF，核对版本、位置、短引以及统计和报告链接。

默认 3 篇代表作，每篇最多 15 条候选，最多尝试 20 篇去重全文。单份公开 PDF 下载上限为 25 MiB，流式下载另有总时限。超过限制会尝试其他公开版本。三种状态分别对应有原文支撑的分类 `VERIFIED`、文档或身份线索需要人工判断 `NEEDS_REVIEW`、未取得可核查全文 `UNVERIFIABLE`。公开身份与引用意图分别核验，论文层面的分类由正文支撑。

## 首轮产物与复现

新选代表作的高价值影响调研见 [新样本报告](outputs/kaiyu-impact-verified/report.html) 和 [自适应补查](outputs/kaiyu-impact-adaptive/report.html)。A 类案例同时具有重要引用者身份和正文正向证据，B 类案例有明确评价、方法采用或方法扩展的正文证据。`high_value_evidence.json` 和 CSV 保存两个通道的原文依据及支持记录。覆盖表按独立引用论文统计交叉关系。

下面的配置从俞凯的公开论文重新排序，并通过 `representative_exclusions` 排除 F5-TTS、ChemDFM 和 The Hidden Information State Model 及其已知版本。可按相同方式填写其他作品的 DOI、arXiv ID、学术索引 ID 或论文键。

```powershell
citationscope --config configs/kaiyu_fresh_impact.json --run-id kaiyu-fresh-local run
```

本轮实验记录见 [高价值证据调研审计](HIGH_VALUE_IMPACT_AUDIT.md)。

正向学术影响专项运行见 [kaiyu-core](outputs/kaiyu-core/report.html)。新增的 `representative_contributions.json`、`important_people.json`、`important_teams.json`、`candidate_priorities.json` 分别记录代表作贡献、重要学者、团队和选文优先级。`historical_model_audit.json` 复查历史 DeepSeek 输出，`model_validation.jsonl` 保存启用模型后每条输出的校验结论。

俞凯档案线索位于 [kaiyu_public_sources.json](configs/kaiyu_public_sources.json)。清单只指定查询入口，核验依赖公开原文、署名及身份标识。新发现运行可在配置中的 `representative_overrides` 以论文 DOI 或候选标识指定人工保留项，值为保留理由。使用 `--same-sample` 的运行沿用原名单。

首轮基线为 [kaiyu-release](outputs/kaiyu-release/)，同样本规则复算为 [kaiyu-refined](outputs/kaiyu-refined/)，自适应规则运行是 [kaiyu-adaptive-cached](outputs/kaiyu-adaptive-cached/)，同样本模型复算为 [kaiyu-llm](outputs/kaiyu-llm/)。诊断与变更见 [审计](AUDIT.md)。提交包中的 HTML、CSV 和 JSON 可离线阅读，从公开 PDF 链接回查原文需要网络。全文缓存保存在 `data/blobs/`，默认由 Git 忽略。

| 文件 | 内容 |
| --- | --- |
| `report.md`、`report.html` | 中文报告、逐篇分析与典型案例 |
| `manifest.json`、`scholar.json` | 冻结输入、学者档案与消歧理由 |
| `representatives.csv`、`representatives.json`、`representative_ranking.json` | 代表作及候选取舍 |
| `candidates.jsonl`、`citation_search.json` | 后续引文边、检索源及样本冻结结果 |
| `evidence.csv`、`evidence.json`、`spans.jsonl` | 引用类型、原文、页码、上下文、版本及哈希 |
| `identity_evidence.csv`、`review_queue.csv` | 公开身份核验及待复核事项 |
| `raw_sources.jsonl`、`raw_metadata.jsonl.gz` | 请求结果与原始公开元数据快照 |
| `agent_decisions.jsonl`、`events.jsonl` | 状态机轨迹和完整运行事件 |
| `coverage.json`、`validation.json`、`revisions.jsonl` | 覆盖率、自动回查结果及人工改动记录 |
| `impact_metrics.json`、`ranking_recomputed.json` | 带快照时间的被引指标和新版候选排序 |
| `baseline_comparison.json` | 同一关系与 PDF 哈希的逐项覆盖比较 |
| `explore.html` | 从真实运行生成的引用关系网络与可筛选证据 |

自动校验可发现错页、错误编号及缓存内容变化。PDF 阅读顺序、引用歧义和分类语义仍需抽查。论文候选来自采样时可获得的学术索引，覆盖率的分母是冻结样本。正式运行使用的模型模式、调用状态和预算见 `events.jsonl` 及 `manifest.json`。

10 条冻结关系的人工标注模板与复算命令见 [evaluation](evaluation/README.md)。已有基线的页面抽查记录见 [manual_audit.md](outputs/kaiyu-release/manual_audit.md)。

旧版答辩材料位于 [deliverables](deliverables/)。安装 Pandoc 后可用 `python tools/make_course_materials.py outputs/kaiyu-refined --output data/refined-course-materials` 生成新版材料。

## V8.9 按方向自动选择一篇代表作

在项目根目录使用新输出目录。第一步默认调用一次项目模型，第二步启动正式引用调查，会消耗模型预算。

```powershell
.venv\Scripts\python.exe tools/choose_v89.py --focus "对话系统" --out outputs/my-focus
.venv\Scripts\python.exe -m citationscope.v8 read --config outputs/my-focus/config.json --out outputs/my-focus/read
```

省略 --focus 表示不限方向。支持对话系统、语音合成、多模态交互和英文词组匹配。--offline 仅对第一步生效。默认从 configs/kaiyu-publications（由 kaiyu-v67-main-3 提取） 读取俞凯的发表记录，可用 --source 指向同一学者的新版归档。只复用 paper 与 attribution，按 V8.9 年份过滤并合并版本。

ranking.json 按标题命中、摘要命中、未命中分层，方向为空时统一排序。层内采用基础学术评分，指定方向时对发表至少八年且最近三个完整年度有引用记录的作品加 0.10。模型从最高匹配层前 25 篇推荐一篇，加 0.05，理由见 model_reason。模型不可用或返回无效时回退到规则，mode 为 rules。无匹配时停止。选定后才按 DOI 匹配冻结库，找不到时保留排名并停止。config.json 的 works 保留原冻结清单，实际调查范围以 inputs 和 read/selection.json 的 targets 为准。
