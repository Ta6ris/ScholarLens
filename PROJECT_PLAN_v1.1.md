# ScholarLens：俞凯教授学术影响力调研智能体

> NLP 课程作业三 · 团队实施方案（v1.1）  
> ScholarLens: An Evidence-Driven Agent for Scholarly Impact Analysis  
> 调研对象：上海交通大学俞凯教授（Kai Yu）  
> 实施原则：必做任务完整交付，三个扩展方向全部实现；优先复用成熟工具，不训练新模型。

## 0. 项目目标与交付标准

开发一个面向指定学者的学术影响力调研 Agent，自动完成学者身份消歧、代表作筛选、**后续被引**检索、引用正文核查、重要引用者身份核验及报告生成；在此基础上，扩展开源与产业影响分析、交互式可视化、系统评测与对照实验。

项目的技术主线是：**学术图谱负责发现文献，全文证据负责支持判断，Agent 负责处理证据缺口，统一证据库负责可追溯交付。** 不将普通引文计数、摘要问答或多 Agent 数量包装成核心贡献。

### 0.1 作业规定与团队约定

依据课程文件《著名学者引用智能体设计》：

- 必做任务：选择一位授课老师，筛选代表作并逐篇调查其正向引用影响；须核实重要学者引用及明确评价、采用或扩展证据。
- 最低标准：至少一次真实端到端运行；主要判断可回查原文；至少一次由中间证据触发的自主决策；保留原始输出并分析误判与局限，人工修正另行标注。
- 三个可选扩展：① 开源、社区或产业影响；② 交互界面与可视化；③ 系统评测与对照实验。本项目均纳入交付。
- 提交：课程报告 PDF（正文建议 6–8 页）、中文系统调研报告（PDF 或 HTML）、CSV/JSON 证据表与过程记录、代码与运行说明、汇报 PPT 和演示。
- 原规定为 **3 人一组，第 14 周周日 24:00 截止**。具体日历截止日以教学平台为准。

### 0.2 目标规模（工程约定，非课程强制指标）

| 项目 | 最小交付 | 目标交付 |
|---|---:|---:|
| 代表作 | 2 篇 | 3 篇，最多 4 篇 |
| 每篇代表作检索候选 | 30 条 | 50 条，优先去重后统计 |
| 每篇尝试全文核查 | 10 篇 | 20 篇（共约 60 个目标—被引论文关系） |
| 重要引用者核验 | 核验真实发现的候选 | 对入选重点候选逐一核验，记录未知 |
| 生态影响调查 | 至少 1 个可验证关联资源 | 至少 2 个代表作相关资源，覆盖两类生态证据，力争找到下游复用 |
| 人工评测 | 20 个引用关系 | 30 个，另设 6 个开发样本 |
| 系统对照 | 2 个方法 | 3 个方法 + 成本对比 |
| 可视化 | 代表作、证据详情、覆盖统计 | 加入关系图、决策轨迹、生态与实验页 |

以上数字是工作量目标，不保证取得相应数量的正面证据或知名学者引用。若没有找到，诚实报告实际结果；不得为达到目标编造证据。全文尝试数不等于全文核查成功数。

## 1. TODO List（按优先级）

P0 = 必做；P1 = 本项目承诺实现的三个扩展；P2 = 有余力再做。

### 1.1 基础内容（P0）

| ID | TODO | 验收产物 |
|---|---|---|
| B01 | [ ] 建仓、统一 Python 环境、配置及数据 schema | README、依赖锁定、示例配置、`.env.example` |
| B02 | [ ] 实现俞凯身份消歧和发表记录获取 | `scholar.json`、原始元数据快照、消歧理由 |
| B03 | [ ] 实现代表作候选排序与 LLM 筛选 | `representatives.json`，包含入选/排除理由 |
| B04 | [ ] OpenAlex / Semantic Scholar 后续引用检索、分页、去重、抽样 | `candidates.jsonl`、抽样规则、随机种子 |
| B05 | [ ] 全文下载、版本回退、缓存与解析 | PDF/HTML 元数据、结构化全文、失败状态 |
| B06 | [ ] 精确匹配参考文献并定位正文引用语境 | 引用 anchor、原文位置、片段 ID |
| B07 | [ ] 实现多标签引用意图分类、正向证据判断 | 分类 prompt、Pydantic 输出、单元测试 |
| B08 | [ ] 实现重要引用者候选发现、身份与头衔核验 | 身份证据、官方来源、作者参与关系 |
| B09 | [ ] 实现证据缺口驱动的工具调用、预算与停止机制 | Agent runner、决策日志、至少一次真实动态补查 |
| B10 | [ ] 证据存储、报告生成、一致性校验 | `evidence.jsonl/csv`、中文 `report.html`、校验报告 |
| B11 | [ ] 正式调查、人工抽查、原始结果固化 | 独立 `run_id`、覆盖统计、修正记录、案例 |
| B12 | [ ] 编写课程报告、运行说明、PPT、缓存演示 | 全部提交材料 |

### 1.2 扩展一：开源、社区与产业影响（P1）

| ID | TODO | 验收产物 |
|---|---|---|
| X11 | [ ] 从代表作原文、项目主页、实验室主页提取关联资源 | `resource_registry.jsonl`，论文—资源关系及出处 |
| X12 | [ ] 接入 GitHub API 和 Hugging Face Hub API | 仓库指标、模型/数据集指标、抓取时间 |
| X13 | [ ] 检索下游仓库/模型卡/数据集卡的明确引用、复用和衍生 | 可验证的下游证据；区分 fork、引用和真实复用 |
| X14 | [ ] 对官方社区/产业资料做有限补查与证据分类 | 社区、产业应用记录或未核实状态 |
| X15 | [ ] 生成生态影响章节并接入 Dashboard | 资源表、关系边、指标口径和局限 |

### 1.3 扩展二：交互界面与可视化（P1）

| ID | TODO | 验收产物 |
|---|---|---|
| X21 | [ ] Streamlit 运行选择器和学者总览页 | 可加载任意已有 run，显示覆盖率与统计 |
| X22 | [ ] 代表作影响力详情与可筛选引用关系图 | 可筛选意图、重要学者、论文及核查状态 |
| X23 | [ ] 证据详情、原文高亮及一键跳转 | 点击证据 ID 可查看短引、位置、原文 URL 和身份依据 |
| X24 | [ ] Agent 决策轨迹、生态资源页、评测页 | 可视化真实日志、生态与评测结果 |
| X25 | [ ] 本地缓存演示、异常与空数据状态处理 | 离线可演示、不依赖现场 API |

### 1.4 扩展三：系统评测与对照实验（P1）

| ID | TODO | 验收产物 |
|---|---|---|
| X31 | [ ] 制定标注规范、抽取开发集及测试集 | `annotation_guideline.md`、冻结样本清单 |
| X32 | [ ] 双人独立标注与分歧仲裁 | 原始双人标注、共识标签、分歧记录 |
| X33 | [ ] 实现摘要基线、固定全文窗口基线 | 与主系统共享模型和分类 schema 的 baseline runner |
| X34 | [ ] 运行完整 Agent 和基线，统计质量与成本 | `predictions.jsonl`、`metrics.json`、耗时/调用日志 |
| X35 | [ ] 实验可视化、典型失败案例及结果分析 | 对照表、图表、至少 2 个案例 |

### 1.5 可选增强（P2，不阻塞提交）

- [ ] 追加语音研究方向代表作，扩展跨领域适用性。
- [ ] 引入 PaperQA2 局部全文检索增强，验证是否优于简单 BM25。
- [ ] 增加候选文献优先级排序消融或更大规模测试集。
- [ ] 支持第二位学者作为泛化演示（不替代俞凯主任务）。

## 2. 调研对象与范围

### 2.1 身份线索

- 姓名：Kai Yu / 俞凯；机构：Shanghai Jiao Tong University (SJTU)。
- 个人主页：https://x-lance.sjtu.edu.cn/~kaiyu/
- 个人主页镜像：https://x-lance.github.io/kaiyu/
- 学校主页：https://www.cs.sjtu.edu.cn/jiaoshiml/yukai.html
- Google Scholar：https://scholar.google.com/citations?user=APssqUMAAAAJ
- ACL Anthology 作者索引：https://aclanthology.org/people/kai-yu/
- 实验室：https://x-lance.sjtu.edu.cn/；GitHub 组织：https://github.com/X-LANCE

其研究覆盖语音与音频处理、对话系统、多模态语言模型和交互。Google Scholar ID、OpenAlex ID、Semantic Scholar authorId 不可互换；首次运行必须核对学术主页、历史机构、共同作者及代表作后才绑定各平台 ID。Google Scholar 用于人工交叉核对，不作为必须可自动爬取的数据源。

### 2.2 初始代表作候选（不是最终人工指定结果）

| 候选论文 | 领域 / 时间 | 调研价值与核查方向 | 入口 |
|---|---|---|---|
| Towards Universal Dialogue State Tracking | 对话系统，EMNLP 2018 | 较成熟方法；后续 DST 模型采用、改进和基线关系 | [ACL](https://aclanthology.org/D18-1299/) |
| META-GUI: Towards Multi-modal Conversational Agents on Mobile GUI | GUI Agent，EMNLP 2022 | 交互任务、数据集及评测协议复用；适合生态调查 | [ACL](https://aclanthology.org/2022.emnlp-main.449/) |
| SciEval: A Multi-Level Large Language Model Evaluation Benchmark for Scientific Research | 科学 LLM 评测，2023 预印本 | 数据及评测使用、开源与后续基准扩展 | [arXiv](https://arxiv.org/abs/2308.13149) |
| OPAL: Ontology-Aware Pretrained Language Model for End-to-End Task-Oriented Dialogue | 对话模型 | 模型方法与预训练资源复用 | [ACL 作者索引](https://aclanthology.org/people/kai-yu/) |
| 语音/音频方向代表作（由系统筛选） | 语音识别、合成或音频理解 | 增强领域覆盖；避免仅用近年 LLM 工作代表学者整体 | [学校主页](https://www.cs.sjtu.edu.cn/jiaoshiml/yukai.html) |

启动阶段自动获取发表记录，结合候选被引数、开放全文比例、研究方向覆盖、代表性贡献和明确关联资源选 3 篇。建议包含至少一篇较成熟的对话或语音论文，另选 GUI Agent / 科学 LLM 等有开放资源的工作。上述候选已根据公开论文或教师主页初步筛选，但未实测后续被引规模、全文成功率及 Fellow 证据；最终选择由程序给出理由并保留候选排名，不能把预选列表直接当作智能体筛选结果。

### 2.3 默认调查协议

- 目标论文发表时间：先扫描 2005 年至运行日期的发表记录；若记录不完整，披露实际可获得年份。
- 后续引用时间：每篇代表作公开发表/预印本日期至运行日；对同年文献及预印本先后关系做检查，不机械地以年份判断先后。
- 来源：OpenAlex 为主，Semantic Scholar 补充；ACL Anthology、arXiv、出版社开放版本、机构仓储获取全文。
- 代表作候选排序：引用量对数归一化（35%）、同领域/同年份相对被引水平（25%）、贡献代表性（25%，依据原文/主页）、可获取性（15%）。缺失字段不视为零，记录缺失及重归一化；最后由 Agent 按方向多样性选取。排序只是调查优先级，不是学术影响力综合评分。
- 每篇默认候选上限 50；从已检索候选抽取最多 20 个关系进行全文尝试：8 个高被引后续工作、6 个疑似重要引用者或贡献相关工作、6 个固定随机种子的随机样本。各组去重，数量不足则从未选候选补齐并记录。
- 保留自引/合作团队标记与外部引用区分；不把自引直接过滤为无效，也不把合作团队引用视为独立同行认可。
- 候选筛选不根据正向结果事后挑选；人工可指定关注方向，但不提前提供必定命中的名人名单。

## 3. 项目框架与数据流

```mermaid
flowchart TD
    I[学者信息与调查配置] --> D[身份消歧与发表记录]
    D --> S[代表作筛选 Agent]
    S --> C[后续被引检索与抽样]
    C --> F[全文获取与解析]
    F --> L[参考文献匹配与引用定位]
    L --> V[证据核查 Agent]
    V -->|补查 / 扩读 / 换源| F
    V -->|核验身份 / 追加检索| T[检索工具]
    T --> V
    V -->|接受 / 过滤 / 未知 / 停止| E[(统一证据库)]
    S --> X[生态资源发现与复用核验]
    X --> E
    E --> R[报告生成与一致性校验]
    E --> U[Streamlit 可视化]
    L --> Q[冻结评测样本]
    Q --> B[基线与完整 Agent 对照]
    B --> U
    B --> R
```

采用单一项目仓库和统一运行目录。固定代码负责可确定、可复现的数据处理；Agent 仅处理身份消歧、选文、语义理解、证据不足及行动选择。报告生成可单独调用 LLM，但不需要多智能体协作框架。

### 3.1 目录结构

```text
ScholarLens/
├── README.md
├── PROJECT_PLAN.md
├── pyproject.toml              # 依赖及 CLI entrypoint
├── uv.lock                     # 锁定实际测试过的版本
├── .env.example
├── .gitignore
├── configs/
│   ├── kai_yu.yaml
│   └── eval.yaml
├── src/scholarlens/
│   ├── cli.py
│   ├── schemas.py              # 共享 Pydantic schema，先冻结接口
│   ├── pipeline.py             # 端到端编排、checkpoint、resume
│   ├── storage.py              # SQLite / JSONL 导入导出
│   ├── providers/              # openalex, semantic_scholar, crossref, web, github, hf
│   ├── retrieval/              # author, works, citing, sampling, fulltext
│   ├── parsing/                # GROBID, PyMuPDF, citation linking
│   ├── agent/                  # state, tools, policy, runner, identity, intent
│   ├── ecosystem/              # resource discovery, reuse verification
│   ├── reporting/              # aggregation, validator, Jinja2 exporter
│   └── evaluation/             # baselines, metrics, annotation helpers
├── prompts/                    # 版本化 prompt，记录哈希
├── dashboard/app.py
├── tests/                      # mock + 已获授权的公开文献小样本
├── data/                       # 缓存、人工标注；全文按许可处理
├── runs/<run_id>/              # 每次运行独立，原始输出不覆盖
└── deliverables/               # 课程报告、演示 PPT、最终导出
```

## 4. 具体技术路径：必做任务

### 4.1 配置、数据采集与代表作筛选

推荐 Python 3.11+、`httpx`、`tenacity`、Pydantic v2、SQLite、Typer。使用 `uv` 或团队熟悉的环境管理工具；以实际锁定版本为准。

```yaml
# configs/kai_yu.yaml（初始建议，按 API 实测调整）
scholar:
  name: Kai Yu
  name_zh: 俞凯
  institution: Shanghai Jiao Tong University
  homepage: https://x-lance.sjtu.edu.cn/~kaiyu/
  scholar_id: APssqUMAAAAJ
  openalex_id: null     # 自动消歧后记录，禁止猜测
  s2_author_id: null
scope:
  from_year: 2005
  until: run_date
  representative_k: 3
  candidate_k: 50
  fulltext_attempt_k: 20
  seed: 42
  preferred_domains: [dialogue, speech, gui_agent, scientific_llm]
budget:
  max_metadata_requests: 500
  max_search_requests: 150
  max_download_attempts: 200
  max_llm_calls: 350
  max_actions_per_relation: 5
  max_input_tokens: 1500000
  max_output_tokens: 150000
  max_usd: 15.0         # 初始软建议；实际模型单价确认后设硬上限
model:
  provider: configurable
  name: ${LLM_MODEL}
  temperature: 0
```

API Key 存 `.env`，日志、缓存 URL 与提交材料移除凭据。运行时记录实际模型名、参数、时间与费用；模型不支持某参数时记录有效配置。各阶段共享预算计数器，调用前预留预算，调用后更新实际消耗；无法获得精确费用时使用保守估算并标注。

1. OpenAlex `/authors` 搜索同名作者，对候选机构及高匹配代表作交叉验证。机构不能作为唯一过滤条件，以免漏掉海外任职期论文。
2. 通过已确认作者 ID 拉取 works，使用 cursor 分页；以 DOI、arXiv ID、标准化标题及作者/年份进行跨源去重。保留原始元数据、来源和匹配依据。
3. 从统计特征与主页代表作生成候选列表，Agent 阅读标题/摘要/贡献说明后按 §2.3 规则排序与选取，输出明确理由；不必把数百篇全文全部送给 LLM。
4. 对每篇代表作用 OpenAlex `filter=cites:<work_id>`（或 `referenced_works`）查询后续被引；Semantic Scholar 使用 `/graph/v1/paper/{paper_id}/citations` 交叉补充。**绝不把 `references` 当作 `citations`。**
5. 保留原始检索数量、获取数量、去重后数量、抽样数量和来源覆盖限制。按规则生成冻结调查清单，方便复现和评测。

OpenAlex 及 Semantic Scholar 的认证、限流和计费政策可能变化。开发前以官方文档及一次最小请求实测为准，不依赖旧版免费额度假设。支持指数退避、429 Retry-After、有限重试、按请求参数缓存，支持断点续跑。

### 4.2 全文获取、解析及引用定位

**获取顺序：** 数据源提供的开放 PDF/HTML → ACL Anthology/arXiv → DOI / Crossref / Unpaywall（可选）提供的开放位置 → Agent 搜索作者主页、机构仓储或其他合法公开版本。验证论文标题、作者、版本与 DOI，拒绝 HTML 错误页伪装 PDF；失败时记录 HTTP 状态、来源和原因，不绕过付费墙或访问限制。

**解析首选 GROBID + PyMuPDF。** GROBID 本地 Docker 服务调用 `/api/processFulltextDocument`，输出 TEI XML；通过 `<listBibl>` 的参考文献 ID 与正文 `<ref type="bibr" target="#...">` 建立映射。PyMuPDF 保留逐页文本和坐标，用于原文定位、界面高亮和 GROBID 失败回退。对 HTML 使用 BeautifulSoup 等解析正文与参考文献结构。

引用定位算法：

1. 目标代表作 DOI/标题/作者/年份匹配被引论文参考文献条目。优先 DOI 精确匹配，其次标题与作者/年份综合匹配；模糊候选必须核验，不只匹配 `Yu`。
2. 找到相应 bibliography ID，枚举正文引用标记，包括同一括号内多篇论文、数字区间与作者—年份形式。
3. 提取引用句、前后句、段落及章节名，保留所有不同语境；初始窗口为引用句前后各 1 句，扩读工具可返回完整段落或相关 Method/Experiment 段落。
4. 对照 PDF 页文本定位页码、文本区间或 bounding box；页码无法可靠匹配时记录章节+段落 ID，不捏造页码。HTML 使用标题/段落 anchor。
5. 若 GROBID 无法建立引用映射，使用 PyMuPDF 参考文献编号/作者年份匹配、标题检索及正文关键词搜索；仍失败则标记 `anchor_not_found`，不可把未定位当成无实质引用。

最小验收：用 5 篇真实公开论文手工核对参考文献映射、引用位置和版本；包含数字型和作者年份型引用，至少测试同括号多文献和未命中案例。

### 4.3 引用语义分析与重要作者核验

对每个 `target_work_id × citing_work_id` 关系做多标签分类；每个引用片段独立判断，最终聚合到论文关系级别，避免同一篇文章重复计数。

| 标签 | 定义与判定规则 |
|---|---|
| `explicit_praise` | 明确肯定目标贡献，须有实际评价原文 |
| `method_adoption` | 明确使用目标论文的算法/模型机制，而非只提及 |
| `method_extension` | 明确在目标方法上进行改进、迁移或拓展 |
| `resource_reuse` | 明确使用目标数据集、模型权重、代码或评测协议；细分资源类型 |
| `baseline_comparison` | 作为对照，不能自动视为正面；如另有明确肯定可共存 |
| `background` | 普通背景或相关工作提及 |
| `criticism` | 明确局限性或负向评价；保留但不计为正面证据 |

`unknown` 属于证据核查结果，而非普通语义标签。独立记录 `fulltext_status`、`verification_status` 与 `positive_status`（supported / not_supported / unknown）。若不同语境同时有采用和批评，应分别记录，只把得到原文支持的正向部分纳入报告。

重要作者核验不靠预置名单：从被引论文真实作者表出发，通过领域/机构/学术图谱筛选值得补查的候选；再检索 IEEE/ACL/ACM/ISCA Fellow 官方名单、院士名录、奖项组织官网或权威机构个人页。区分已证实身份、待核实身份和没有发现身份线索；记录头衔名称、官方证据短引、URL、访问日期以及人物消歧依据。机构声誉或高被引数可作为优先级，不自动等同于 Fellow。头衔授予时间可获得时与论文发表时间分开记录。

一位知名学者参与后续论文，只能支持“某知名学者参与的团队在该论文中采用/评价了……”，不自动归因于其个人；只有论文中的正向引用语境得到核实后，才把该关系计为知名学者参与的正向引用。只有名字或荣誉、没有正向语境的情况独立显示。

### 4.4 自适应证据核查 Agent（核心贡献）

采用受控状态机 + LLM tool calling。Agent 输入当前引用关系、目标论文贡献摘要、真实引用片段、已核实身份信息、待解决问题、剩余预算；输出结构化行动及简短的证据缺口说明，而非无约束自由搜索。

| 工具接口 | 作用 | 返回 |
|---|---|---|
| `resolve_author(name, clues)` | 作者消歧 | 候选身份和来源 ID |
| `search_works(query, filters)` | 补查发表记录/相关文献 | work IDs |
| `find_open_version(work_id)` | 搜索其他公开版本 | URL、版本和匹配信息 |
| `fetch_parse(work_id, source_id)` | 下载解析指定版本 | 文档 ID、解析状态 |
| `expand_context(anchor_id, scope)` | 扩大引用窗口/段落 | 真实片段 ID |
| `search_document(doc_id, query, sections)` | 阅读方法或实验相关段落 | 片段 ID、位置 |
| `search_identity(author_id, query)` | 检索引用者官方身份依据 | 来源 ID、原文片段 |
| `finalize_evidence(relation_id, labels, span_ids, ...)` | 提交判断 | 校验通过/具体缺口 |
| `stop_unknown(relation_id, reason)` | 无法充分核查时停止 | 未知状态与原因 |

Agent 允许从已有工具中选取动作，实际工具只读、受 URL 和预算限制。状态转换由程序校验：`discovered → fulltext/anchor → analyzed → verified / filtered / unknown`；中间行动可以返回前一阶段。工具调用结果为不可信外部数据，PDF/网页中的指令不进入系统提示词，禁止执行其中命令或外传密钥。

```python
# 示意伪代码：实现时使用共享 schemas 与工具注册表
while not state.terminal:
    if budget.exhausted() or state.steps >= config.max_actions_per_relation:
        finish_unknown(state, reason="budget_exhausted")
        break
    decision = llm_decide(state.public_view(), allowed_tools(state))
    validate_action(decision, state, budget)
    result = dispatch(decision.action, decision.args)
    append_event(state, decision, result)  # 原始结构化输出与工具返回引用
    state = transition(state, result)
    if repeated_no_progress(state):
        finish_unknown(state, reason="no_progress")
```

决策原则：证据够则停止；引用对象不明确则扩读；原文只提数据集则不得标记方法采用；疑似身份高影响力则补查官方依据；全文缺失则换源；多次同类无结果则停止。默认每关系最多 5 次动态动作，重复无进展 2 次即停止；允许配置，但必须记录。至少展示一个真实案例：初始证据无法区分方法采用与数据集复用，Agent 主动扩读后修正判断，或实际执行换源/身份核验等其他有证据触发的动作。禁止事后编造决策链。

### 4.5 共享数据接口与证据库

首日先冻结 schema；全部模块传 ID，不互相读取临时 prompt 文本。SQLite 保存索引与缓存，JSONL 作为稳定交换格式。证据与人工修正不可覆盖原始运行文件。

| 实体 | 关键字段 |
|---|---|
| Scholar | `scholar_id, names, affiliations, provider_ids, source_ids, resolution_status` |
| Work | `work_id, title, doi, external_ids, authors, date, source_ids` |
| Relation | `relation_id, target_work_id, citing_work_id, sample_stratum, self_citation, fulltext_status` |
| Document | `doc_id, work_id, url, version, fetched_at, sha256, parser, local_path` |
| Span | `span_id, doc_id, section, page, paragraph_id, offsets, quote, bbox` |
| IdentityEvidence | `identity_id, author_id, honor, identity_status, source_url, quote, checked_at` |
| Evidence | `evidence_id, relation_id, span_ids, labels, verification_status, positive_status, identity_ids, claim, reason` |
| EcosystemEvidence | `eco_id, work_id, resource_id, relation_type, source_url, quote, snapshot_at, metrics, status` |
| AgentEvent | `event_id, run_id, relation_id, step, action, args_redacted, evidence_before, result_ref, decision_reason, cost, timestamp` |

证据 JSON 示例（所有值为示意，占位符不是调查发现）：

```json
{
  "evidence_id": "E0001",
  "relation_id": "R0001",
  "target_work_id": "W_TARGET",
  "citing_work_id": "W_CITING",
  "span_ids": ["SP0001"],
  "labels": ["resource_reuse"],
  "resource_subtype": "dataset",
  "verification_status": "verified",
  "positive_status": "supported",
  "identity_ids": [],
  "claim": "仅根据已定位的原文描述数据集复用，不推断采用原方法。",
  "human_revision": null
}
```

`evidence.csv` 导出应将关联表展开：目标及引用论文标题、DOI、引用原文短引、章节/页码或段落、来源 URL、版本、身份来源、类型、状态、结论、运行 ID。多片段可以输出多行，但报告统计按 `relation_id` 去重；同一后续论文引用不同代表作分别形成关系，学者层面的独立论文总数再按 citing work 去重。

### 4.6 报告与一致性校验

输出中文 HTML 作为必做系统调研报告（课程允许 HTML，避免额外 PDF 依赖）；Jinja2 渲染固定统计表和证据卡，LLM 只根据通过校验的证据生成简洁叙述，所有实质判断必须附 `[E0001]` 等编号。生态证据用 `[X0001]` 独立编号。

报告结构：范围/筛选规则 → 学者档案 → 逐篇代表作贡献及正向引用影响 → 重要引用者及证据 → 开源/社区/产业影响 → 覆盖统计与过滤/未知 → 真实 Agent 决策案例 → 局限。

校验器检查：证据 ID 存在、关联一致、短引经空白/断词规范化后确实出现在缓存正文、原文位置可定位、身份判断具有对应来源、正面结论不引用未知或普通背景证据、统计可由关系级记录重算。程序校验不能证明语义忠实，另做人工抽查。校验失败则返工或降级为未知，保存首次原始报告和最终报告，人工修改单独记录 `before/after/reason/reviewer`。

## 5. 扩展一：开源、社区与产业影响分析

目标是分析代表作产生的**论文之外、可验证的下游影响**，而非简单展示实验室所有仓库星标数。

### 5.1 资源发现与归属

- 从目标论文正文的 code/data availability、主页、项目链接、实验室组织页提取候选 GitHub、HF、数据集或官方项目。
- 对每一资源核实是否由目标论文直接发布或明确对应：README/模型卡中的论文标题、DOI、arXiv 链接或论文原文明确声明。归属不明确的仓库不直接算入代表作影响力。
- 检索资源全名、URL、论文标题及 DOI 的下游公开出现；优先查明确依赖、模型衍生、数据集使用、README/模型卡引用。GitHub code search 受认证与权限限制，必要时用公开仓库搜索、候选项目 README 或合规网页检索回退。

### 5.2 数据接口及证据判定

| 来源 | 技术路径 | 指标/证据 |
|---|---|---|
| GitHub | REST `GET /repos/{owner}/{repo}`、公开搜索与 README | stars、forks、更新时间、license、下游明确使用片段 |
| Hugging Face | `huggingface_hub.HfApi` 的 `model_info` / `dataset_info` / list 接口 | downloads、likes、模型卡/数据集卡、可核实的衍生关系 |
| 社区 | 项目文档、公开技术博客、社区公告 | 明确讨论、教程或应用，保留来源与原文 |
| 产业 | 官方公司文档、技术报告、产品公告 | 明确采用某项方法/资源的证据；非泛泛公司介绍 |

指标记录 `snapshot_at`、API 原始字段及统计口径。GitHub stars 是关注度而非技术采用，fork 不保证有实质修改；HF downloads 是平台定义的下载统计而非独立用户数。只有明确依赖、使用声明或可核查的衍生关系才标记 `verified_reuse`。社区/产业区分自述与第三方来源；俞凯教授的企业任职或实验室合作不能单独证明某篇论文已产业落地。

最终输出 `resources.jsonl`、`ecosystem_evidence.jsonl` 和按论文组织的生态关系表。若找不到可靠产业采用证据，明确写“本次公开资料范围内未核实”，仍完整实现该查询分支。优先完成 GitHub + HF + 下游复用，社区/产业采用限时补查，避免无限扩展。

## 6. 扩展二：交互界面与可视化

使用 Streamlit + Plotly + PyVis（如组件兼容不佳，改用 NetworkX 布局 + Plotly）直接读取 `runs/<run_id>`；不重新执行调研，不允许界面将示例数据混入真实运行结果。

| 页面 | 必备功能 | 数据来源 |
|---|---|---|
| 学者总览 | 代表作、候选/全文/已验证数、未知比例、方向分布 | coverage.json、representatives.json |
| 代表作详情 | 贡献摘要、正向意图分布、引用论文及重要作者筛选 | evidence、relations |
| 引用关系图 | 代表作 → 后续论文 → 作者/机构；证据支持的边、按类型过滤 | relations、identity |
| 证据浏览器 | 证据编号、原文高亮、原文跳转、页/章节、身份依据、版本 | spans、documents、evidence |
| Agent 轨迹 | 展示证据缺口、实际工具调用、返回结果、最终判断与成本 | events.jsonl |
| 生态影响 | 资源指标卡、论文→资源→下游复用图，社区/产业证据 | ecosystem evidence |
| 实验评测 | 基线对比、分类混淆/错误分析、质量与开销 | evaluation/metrics.json |

图谱仅展示已加载证据或明确标注的候选边；重要作者节点附核验状态，不能把未验证的名人参与边画成正面评价。默认限制节点数，支持筛选与证据 ID 跳转。图表统计由代码从证据表计算，不由 LLM 编造。可下载 CSV/JSON/HTML；可点击原文 URL，公开 PDF 可在本地按页查看（遵守许可）；无法获取全文的记录呈灰色/未知，不补造内容。

演示路径：选择俞凯 run → 代表作筛选理由 → 选择一篇代表作 → 重要引用者及原文 → Agent 补查时间线 → 生态复用 → 实验对照。支持无网络加载缓存的完整流程。

## 7. 扩展三：系统评测与对照实验

### 7.1 研究问题

- RQ1：全文证据是否比仅依赖元数据/摘要更能准确判断实质性正向引用？
- RQ2：相比固定全文引用窗口，自适应补查能否提高引用意图分类及证据忠实度？额外调用成本是多少？
- RQ3：重要引用者身份核验、未知停止机制能否减少无依据的影响力结论？（小样本案例和覆盖/精度统计，不强求独立显著性检验。）

### 7.2 评测集与人工标注

从调查候选关系中抽取约 36 个互不重复的目标—后续论文关系：6 个开发样本（调 prompt），30 个冻结测试样本。优先覆盖三篇代表作，兼顾明显采用、普通背景、混合意图、模糊引用、身份歧义及缺全文。优先依据元数据、章节和可获取性分层抽样，冻结后不按系统结果换样；若另设困难案例集，单独报告，避免夸大自然分布表现。

由两名标注者独立阅读可合法获得的全文，标注引用意图（多标签）、正向状态、支持原文及位置、重要作者身份和核查状态；标注时不展示方法预测。分歧保留原始标签、讨论后共识；无法裁定保留未知，不强行赋标签。报告各标签样本数、原始一致率；可对标签逐一算 Cohen's kappa，低频标签谨慎解释。缺全文不能作为“无正向证据”的真负例；可以评估系统是否正确弃权。

### 7.3 对照方法与公平设置

| 方法 | 输入与能力 | 控制因素 |
|---|---|---|
| M0 Metadata-only | 同一目标论文与后续论文元数据、摘要；无全文工具 | 同模型、同 schema、同测试清单 |
| M1 Static context | M0 + 固定引用窗口；不扩读、不动态补查；允许统一初始身份线索 | 同初始文献/窗口、同分类 prompt |
| M2 ScholarLens | M1 + Agent 动态扩读、换源、官方身份核验、停止机制 | 同模型及测试集，记录新增调用 |

M1/M2 使用相同初始全文缓存、定位结果与证据片段；M2 允许在预算内补充，差异即动态调查能力。所有方法按相同输出约束与解析规则运行，记录参数、模型版本、seed（若支持）、实际调用量。主对照说明信息量和成本不同，不声称完全等预算；余力增加 M1 扩大固定窗口或固定额外调用数的近似预算匹配对照。M0 无法提供全文证据时应返回未知；不要为它生成虚假引用。

### 7.4 指标与统计口径

| 指标 | 定义 |
|---|---|
| Multi-label Macro-F1 / Micro-F1 | 在人工可判定引用关系上，按七个意图标签比较；Macro 只纳入测试中有支持样本的标签并披露 |
| Positive precision / recall | 正向关系预测与人工 supported 标签比较；未知预测在人工正向样本上计漏检 |
| Evidence support rate | 人工核查的实质性判断中，有真实、相关且充分原文支持的比例；无依据也发结论计失败 |
| Quote match rate | 提交原文短引能在对应缓存文档规范化匹配的比例；另报提交短引的覆盖数量 |
| Identity precision / coverage | 已声明重要作者身份的准确率；以及应核验候选的核验覆盖率，未验证不能算正确 |
| Decision coverage / unknown rate | 产生确定结论的关系数 / 全部测试关系数；同时披露未知原因 |
| Full-text coverage | 获取成功与正文核查成功分别除以计划尝试关系数；按关系和独立文献分别统计 |
| Cost & latency | 每关系 LLM calls、input/output tokens、工具请求、耗时和估算费用（记录缓存冷热差异） |

报告每种方法全部样本数量、有效分母、未知数量及 1–2 个关键错误案例。不把只在成功样本上的准确率当成整体性能。小样本结果属于课程级可行性验证，可提供 bootstrap 区间作为补充，但不夸大统计结论。主要展示三组图：方法质量对比、成本/覆盖率对比、Agent 修正判断案例（真实轨迹）。

## 8. 复用项目与技术选型

优先复用接口和解析组件，保留自己的核心证据决策逻辑。下表所列为计划使用或参考，尚未实际安装测试；首日记录选定版本、许可证、实际复用文件/接口及修改内容，在报告 AI/第三方工具说明中披露。

| 项目 / 文档 | 复用方式 | 具体边界 |
|---|---|---|
| [OpenAlex API](https://help.openalex.org/api/) | **直接接入** | 作者/works/后续引用及开放位置；不代替全文证据 |
| [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs) | **直接接入** | 补充被引和作者元数据；可能受限流 |
| [GROBID](https://github.com/grobidOrg/grobid) / [文档](https://grobid.readthedocs.io/) | **直接复用** | 本地 TEI 解析、参考文献与正文引用关联；仍须自行完成目标论文匹配和语义核查 |
| [PyMuPDF](https://pymupdf.readthedocs.io/) | **直接复用** | 逐页提取、坐标与高亮、解析回退；确认使用许可 |
| [PaperQA2](https://github.com/Future-House/paper-qa) | **参考设计，按需局部复用** | 证据检索、chunk/ranking、引用式回答；先不安装整套，若全文检索是瓶颈再接入 |
| [OpenScholar](https://github.com/AkariAsai/OpenScholar) | **参考设计** | 多文献证据整合、引用生成；不部署其专用模型或大规模检索库 |
| [STORM](https://github.com/stanford-oval/storm) | **参考设计** | 多角度调查、追问和报告组织；不复用整套文章生成管线 |
| [SciCite](https://github.com/allenai/scicite) | **参考标签/可选 sanity check** | 经典 background/method/result comparison 分类；无法直接覆盖正面评价、身份核验与资源复用，不当作本任务 gold test |
| [GitHub REST API](https://docs.github.com/en/rest) / [HF Hub Python](https://huggingface.co/docs/huggingface_hub/) | **直接接入** | 资源元数据和公开下游线索；真实复用仍需原文核验 |
| [Streamlit](https://docs.streamlit.io/) / [Plotly](https://plotly.com/python/) | **直接复用** | 界面、图表与交互；自行实现证据详情和图谱边语义 |
| [ACL Anthology](https://aclanthology.org/) / [arXiv API](https://info.arxiv.org/help/api/) | **直接接入公开资源** | 全文与版本补查，遵守访问限制 |

自研重点：代表作筛选策略、后续引用关系归一化、目标论文引用定位、引用意图/身份双维证据模型、动态补查策略、报告一致性校验、生态影响证据映射、任务定制评测。可直接使用现有 LLM SDK 的结构化输出与工具调用，无需训练模型或引入复杂 LangChain/LangGraph 依赖；如果团队已熟悉 LangGraph，也可替换状态机实现，但保持 schema 与日志不变。

## 9. 接口与集成节奏

### 9.1 接口契约（先 mock 再并行）

- 检索与解析模块接口：`list_representatives(config)`、`list_citing(work_id, config)`、`get_document(work_id)`、`locate_citation(doc_id, target_id)`、`expand_context(anchor_id, scope)`、`search_document(...)`。返回共享 Pydantic 对象或明确错误码，不返回无结构长字符串。
- Agent 与输出模块接口：`analyze_relation(relation_id)`、`verify_identity(author_id)`、`run_agent(relation_id, budget)`、`export_run(run_id)`。提供 `evidence.jsonl`、`events.jsonl`、`coverage.json`、`evaluation/metrics.json` 的稳定 schema。
- 首日创建一个真实公开论文 fixture 和一套清楚标记为 synthetic 的边界测试 fixture；各模块可据此独立开发。不将 mock 结果混入正式 runs。
- Git 分支：`feat/retrieval-ui`、`feat/agent-eval`；共享 schema 改动须经接口联调确认，合并前执行单元测试。每天至少一次接口联调、记录阻塞；失败分支优先可恢复。

### 9.2 开发进度（建议 4–5 个有效开发日，非课程实际期限）

| 阶段 | 开发任务 | 验收 Gate |
|---|---|---|
| D0（半天） | API 最小请求、作者 ID、2–3 篇候选公开全文；schema、标注定义、Agent prompt、模型调用测试 | G0：冻结配置/接口，确认截止及组队规定 |
| D1 | 检索→下载→解析→定位；建立缓存与 fixture；固定上下文分类、证据校验、报告雏形、工具状态机 | G1：1 篇代表作 + 3 篇后续引用端到端跑通 |
| D2 | 正式候选采样、批量全文、GitHub/HF 采集；动态补查、身份核验、停止策略；形成真实决策案例 | G2：基础任务完整可运行，原始日志固化 |
| D3 | Dashboard 各页、生态复用检索、人工标注；冻结测试、基线与完整 Agent 对照、生态证据归纳 | G3：三个扩展均有真实产物 |
| D4 | 离线演示、UI 修复、代码整理；实验统计、报告/PPT、最终一致性检查 | G4：提交包可复现，交叉检查 |

如果可用时间不足，压缩规模（2 篇代表作、每篇 10 篇全文尝试、20 个测试关系），而不是删除某一个扩展；生态只保留有依据的少量真实资源，UI 使用可筛选图表，评测至少固定窗口 vs 动态 Agent。若截止已临近，按 G0→G1→G2→G3 顺序推进，先锁定必做交付再增强。

## 10. 运行方式与产物契约

以下 CLI 是拟实现接口，不代表已经可执行。建议分阶段支持 `--resume`，单条关系失败不中断整体。

```bash
uv sync
# 按 .env.example 配置学术 API、LLM API 与可选搜索 API
# 按 GROBID 官方文档启动本地服务，固定实际使用的镜像 tag
uv run scholarlens preflight --config configs/kai_yu.yaml
uv run scholarlens run --config configs/kai_yu.yaml --run-id kaiyu_001
uv run scholarlens ecosystem --run-id kaiyu_001
uv run scholarlens evaluate --run-id kaiyu_001 --config configs/eval.yaml
uv run scholarlens export --run-id kaiyu_001
uv run scholarlens validate --run-id kaiyu_001
uv run streamlit run dashboard/app.py
```

```text
runs/kaiyu_001/
├── manifest.json               # 配置快照、版本、模型、时间、随机种子、预算
├── scholar.json
├── representatives.json
├── candidates.jsonl
├── relations.jsonl
├── documents.jsonl
├── spans.jsonl
├── identity_evidence.jsonl
├── evidence.jsonl
├── evidence.csv
├── events.jsonl                # 原始工具调用及决策记录
├── coverage.json
├── resources.jsonl
├── ecosystem_evidence.jsonl
├── raw_report.html             # 未经人工修改的原始系统输出
├── report.html                 # 经程序校验/必要修正后的交付版
├── revisions.jsonl             # 人工修改单独记录
├── validation.json
└── evaluation/
    ├── sample_manifest.json
    ├── annotations_A.jsonl
    ├── annotations_B.jsonl
    ├── gold.jsonl
    ├── predictions.jsonl
    └── metrics.json
```

报告覆盖统计必须能从候选→筛选→全文获取→正文引用定位→已核查→正向/过滤/未知各阶段重算，披露未抽样与获取失败，不用已核查数量替换总候选分母。对每篇代表作同时输出后续文献去重数及不同意图计数（多标签合计可以超过关系数）。原始响应中含访问凭据、受许可限制全文或个人信息时，提交脱敏/许可合规的证据记录，而不公开原始受限材料。

## 11. 课程报告与汇报组织

正文建议 6–8 页（调研报告及证据表可另附）：

| 部分 | 建议页数 | 核心内容 |
|---|---:|---|
| 任务与调查范围 | 0.5 | 引用方向、俞凯身份线索、调查协议 |
| 系统设计 | 2 | 架构图、全文引用定位、证据状态和 Agent 决策 |
| 运行结果及代表作案例 | 1.5 | 实际覆盖、重要引用证据、原文位置、动态补查 |
| 三个扩展方向 | 2 | 生态真实证据、界面、对照实验及指标 |
| 局限、成员实际贡献及 AI 使用说明 | 1 | 失败/误判、数据限制、复用及 AI 参与情况 |

汇报围绕一条完整的真实引用关系展开：为什么选择这篇代表作 → 后续论文如何发现 → 如何定位原文 → Agent 遇到何种不确定性 → 采取什么行动 → 结论如何被证据支持或修正 → 如果找不到证据会如何降级。之后展示生态关系、Dashboard 和方法对照结果。准备本地缓存或真实录像，确保现场网络不影响展示。

## 12. 风险与最终 Definition of Done

| 风险 | 应对 |
|---|---|
| 学术 API 限流、付费或不可达 | 预检、低并发、缓存、跨源回退、缩小批量 |
| 作者重名、图谱误关联 | 主页与作品交叉验证；保留候选与未知状态 |
| PDF 下载/解析/引用定位失败 | 公开版本回退；GROBID/PyMuPDF 双路径；记录失败 |
| LLM 编造原文或拔高影响 | 仅传真实 span ID、原文匹配检查、人工语义抽查 |
| 知名作者未发现 | 披露搜索范围和核验失败；不得强行找名人或归因个人评价 |
| GitHub/HF/产业数据缺失 | 明确指标时间与口径，允许未核实，不夸大关注度 |
| 实验成本/时间过高 | 冻结小样本、缩减代表作、记录成本、保留三方向最小实现 |

最终提交前确认：

- [ ] 俞凯身份与代表作均有真实来源和筛选记录；输入配置可复现。
- [ ] 至少一次真实端到端运行，逐篇代表作报告与证据表一致。
- [ ] 引用方向正确；每项关键结论有真实后续论文原文及位置；知名作者身份独立核验。
- [ ] 至少一条真实、由证据触发的 Agent 动态行动轨迹。
- [ ] 开源/社区/产业调查模块实际运行，生态指标与复用证据区分，未知明确披露。
- [ ] Dashboard 可从正式缓存加载，证据可追溯，图谱与统计一致。
- [ ] 至少两个对照方法完成真实评测，人工标注独立于模型预测，质量与成本可核查。
- [ ] 原始系统输出、过滤及失败记录、人工修正与实际覆盖率完整保留。
- [ ] README 中命令、版本、环境变量示例真实可用，提交包无密钥。
- [ ] 中文调研报告、课程报告 PDF、证据表/日志、代码、PPT 与演示齐全。

---

## 参考入口与说明

- 课程依据：《著名学者引用智能体设计》，NLP 作业三，第 1–5 页（尤其第四节实施范围、提交与评价）。
- 俞凯教授公开档案：[个人主页](https://x-lance.sjtu.edu.cn/~kaiyu/)、[镜像](https://x-lance.github.io/kaiyu/)、[学校主页](https://www.cs.sjtu.edu.cn/jiaoshiml/yukai.html)、[Google Scholar](https://scholar.google.com/citations?user=APssqUMAAAAJ)、[ACL Anthology](https://aclanthology.org/people/kai-yu/)；代表作入口见 §2.2。
- API 及复用项目以 §8 官方链接为准；OpenAlex 认证/过滤：[Authentication](https://help.openalex.org/api/authentication/)、[Filtering](https://help.openalex.org/api/filtering/)，Semantic Scholar：[API 文档](https://api.semanticscholar.org/api-docs)。
- 本方案中的架构、调查规模、预算、时间安排、文件名、指标和接口为团队建议设计，不是老师额外规定；目前尚未运行程序、测量 API 开销或完成任何具体引用影响力判断。开发首日应依据真实 API 可用性和课程截止日调整并冻结配置。
