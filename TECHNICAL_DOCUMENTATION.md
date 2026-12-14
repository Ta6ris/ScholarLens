# CitationScope · ScholarLens 项目技术说明

CitationScope 是一个面向学者的引用影响调研工具。输入是学者姓名、机构、主页和调研范围。程序先确定代表作，再搜索引用这些作品的后续论文，最后进入能取得的公开全文，判断引用发生在哪里、承担什么用途、引用论文的作者或团队是谁。输出以中文报告和结构化证据为主，可以从结论追查到 PDF 版本、参考文献、页码和原句。

项目当前为 `0.2.0`，以 Python 3.11+ 命令行工具运行。Typer 提供命令入口，Pydantic 负责配置和数据校验，httpx 和 BeautifulSoup 分别处理网络响应与 HTML，PyMuPDF 解析 PDF，SQLite 保存运行状态，MarkdownIt 将报告转为 HTML。以下说明以当前代码和俞凯样本 `kaiyu-core`、`kaiyu-core-qwen` 为依据。 [依赖与入口](pyproject.toml) · [项目概览](PROJECT_OVERVIEW.md) · [三项重点](THREE_CORE_CAPABILITIES.md)

## 1. 项目结构和数据流

| 路径 | 职责 |
| --- | --- |
| `src/citationscope/` | 调研主程序，包括检索、排序、全文分析、身份核验、证据校验和导出 |
| `configs/` | 调研范围与公开身份来源清单，前者控制名额和预算，后者提供可核对的档案入口 |
| `prompts/` | 模型选代表作、模型判断引文用途的两份提示词，安装时随 Python 包分发 |
| `data/` | 本地 SQLite、原始网页和 PDF 字节归档，默认由 Git 忽略 |
| `outputs/<run-id>/` | 每次运行导出的报告、证据、统计和审计记录 |
| `tests/`、`evaluation/` | 自动回归测试、人工标注模板与评估说明 |
| `tools/`、`deliverables/` | 读取运行产物生成课程汇报材料的脚本，以及已有课件和报告 |

```mermaid
flowchart TD
    A[学者及调研配置] --> B[确认学者并合并论文元数据]
    B --> C[代表作排序和选取]
    C --> D[检索并抽样后续引用]
    C --> E[提取代表作贡献]
    D --> F[核验作者与团队]
    D --> G[为候选安排全文分析]
    F --> G
    G --> H[获取 PDF 并定位参考文献及正文锚点]
    H --> I[规则分类和按需扩读]
    E --> J[模型研判与证据校验]
    I -->|符合模型条件| J
    I --> K[关系证据与复核记录]
    J --> K
    F --> L[报告和结构化导出]
    K --> L
```

系统以一条 **引用关系** 为分析和统计单位。后续论文 B 同时引用代表作 A 和 C 时，B 可以共用同一份 PDF，但会产生两条需要各自核查的关系。`Paper` 保存规范化元数据，`Representative` 补充选取理由和贡献，`Citation` 表示候选关系，`Evidence` 汇总版本、参考文献匹配、原文片段和分类。`Finding` 是由某个片段支持的一项用途，`Identity` 单独记录引用论文署名和公开身份。关系编号 `E-…` 取目标论文键和引用论文键拼接后的 SHA-256 前 12 位，论文键优先使用 DOI，其次是 arXiv ID 和规范化标题。 [数据模型](src/citationscope/models.py)

## 2. 命令入口、配置与运行状态

`cli.py` 读取 JSON 配置为 `Scope`，读取环境变量和 `.env` 为 `Settings`。`preflight` 检查数据源可用情况，`discover` 建立代表作和引用候选，`analyze` 执行全文和身份分析，`report` 从已保存状态重新导出，`stats` 打印统计，`run` 连续完成发现、分析和导出。各阶段将结果写入同一运行编号对应的状态，重新执行时可跳过已有检查点。 [命令入口](src/citationscope/cli.py) · [配置模型](src/citationscope/models.py)

俞凯配置从 2005 年起调查，选 3 篇代表作，每篇最多 15 条引用候选，全文阶段最多尝试 20 篇不同论文。元数据池参数为 35，学术 HTTP 预算为 380 次，模型预算为 45 次，作者追加查询预算为 18，随机种子为 42。配置允许指定结束年份、研究方向以及人工保留的代表作。一次命令有自己的 HTTP 和模型调用计数，全文计划和调研范围随运行编号保存。 [俞凯配置](configs/kai_yu.json) · [样本清单](outputs/kaiyu-core-qwen/manifest.json)

## 3. 学者消歧和论文元数据

1. **从主页取得归属线索。** BeautifulSoup 解析个人主页中的论文、链接、年份和公开档案信息。俞凯主页不可用时可尝试代码中登记的镜像入口。
2. **区分同名学者。** 查询 OpenAlex 的姓名和别名，结合机构或已配置的 ORCID 缩小范围，再检查候选作者的作品是否也列在主页。验证作品时先看高被引作品，必要时追加近期作品。无法唯一绑定时，保留候选和选择依据，并沿用有主页依据的论文归属。
3. **转换和补全记录。** 将 OpenAlex、Semantic Scholar 和 Crossref 的不同字段统一成 `Paper`。OpenAlex 的摘要以词和词位存储，程序按每个词的位置重组文本。主页论文可通过 Crossref 补全 DOI、作者和出版元数据。
4. **识别同一作品的版本。** 先比较 DOI、arXiv ID 和平台 ID，不同正式 DOI 会限制标题回退。缺少共同标识时，检查规范化标题是否一致，或短标题是否是长标题的完整前缀，且至少含六词、字符长度达到长标题的 80%。双方均有年份或作者时再检查年份差不超过三年、至少共享一个作者姓氏。合并后的记录继续保留来源和公开入口。

上述步骤为后续选文和全文校验建立统一的论文对象。样本中的学者候选和主页论文可以直接查看。 [学术数据适配](src/citationscope/scholarly.py) · [归一化及合并](src/citationscope/models.py) · [样本学者档案](outputs/kaiyu-core-qwen/scholar.json)

## 4. 代表作筛选与贡献提取

### 4.1 加权排序

`representative_shortlist()` 用标题和索引主题中的关键词判断研究方向，例如语音与音频、科学语言模型、对话系统。候选论文的基础分是可用分量的加权平均，即 `Σ(权重 × 分量值) / Σ(可用分量权重)`。排序文件保存各分量的值、指标来源、采集时间和选取原因。 [打分实现](src/citationscope/discovery.py)

| 分量 | 权重 | 算法 |
| --- | ---: | --- |
| 总被引 | 25 | 对次数取 `log1p`，除以同一候选池里的最大对数值 |
| 年均被引 | 15 | 总次数除以发表至调研结束的自然年数，包含首尾年。对结果取 `log1p`，除以 4 后上限为 1 |
| 近期活跃 | 10 | 使用最近三个完整年份中实际取得的年度记录，对平均次数作对数缩放 |
| 近期增长 | 10 | 至少两年有记录时，用最后与最早可用年份的次数计算 `(末年 − 首年) / max(1, 末年 + 首年)`，再映射到 0 至 1 |
| 同类被引百分位 | 10 | 使用学术索引提供的归一化百分位 |
| 主页与作品类型 | 12 | 主页有归属依据时分量较高，标题明确标为综述时乘以 `0.72` |
| 公开获取 | 10 | 有公开 PDF / arXiv 或可识别的 ACL、ISCA 入口时取 `1`，否则取 `0.3` |
| 摘要贡献提示 | 8 | 摘要中匹配 `we propose`、`this work presents` 等表达时取 `1`，有摘要但无匹配时取 `0.4` |

总被引缺失时将基础分乘 `0.70`。标题、主题或分类匹配配置中的研究重点时加 `0.15`。引用次数来自相应索引的采集快照，指标导出还可以查看 OpenAlex 的 FWCI。 [排序实现](src/citationscope/discovery.py) · [指标导出](src/citationscope/reporting.py) · [样本指标](outputs/kaiyu-core-qwen/impact_metrics.json)

### 4.2 选出最终名单

可用模型在得分最高的前 12 篇候选内返回规定数量的候选键及理由。程序校验键属于名单、互不重复且每项有理由。模型未给出有效名单时，程序逐轮选当前得分最高的作品。每轮对尚未覆盖的明确研究方向加 `0.22`，若还未选入距调研结束至少八年的作品，对符合该条件的候选加 `0.10`。人工保留项通过 `representative_overrides` 指定候选键或 DOI 和理由，占用同一名额。 [名单实现](src/citationscope/discovery.py) · [模型选文提示词](prompts/representative_selection.md)

### 4.3 提取后续分析所需的贡献

优先读取学术索引归档摘要，缺失时尝试有题名或 arXiv 标识可核对的摘要页面，再尝试从已验证 PDF 的前五页提取摘要。程序切分摘要句子，优先保留前两条包含贡献表达的句子，否则保留摘要前两句，同时记录摘要出处和提取依据。后续判断方法采用或扩展时，可据此区分目标论文提出的方法和引用论文自身的动作。 [贡献提取实现](src/citationscope/contributions.py) · [提取结果](outputs/kaiyu-core-qwen/representative_contributions.json)

## 5. 后续引用检索、分层抽样与调度

**索引检索。** 对每篇代表作，OpenAlex 使用 `cites:<work_id>` 搜索引用它的作品，Semantic Scholar 查询该作品的 `/citations` 接口。索引覆盖不足时，可按 DOI 查 OpenCitations 的引用边并用 Crossref 或 OpenAlex 补元数据。过滤目标作自身、缺必要元数据或超出时段的记录，时间下界考虑目标作最早公开的 arXiv 版本。最终将同一引用论文的多个索引来源合并写入关系。 [引用检索实现](src/citationscope/scholarly.py) · [样本检索来源](outputs/kaiyu-core-qwen/citation_search.json)

**分层抽样。** 每篇代表作先从被引最高的候选中取约 40% 的名额，再在余下候选中按公开全文入口、同方向和被引数依次排序，取约 30%。剩余名额从按论文键排好序的余项中随机抽取，使用全局种子和目标论文键的哈希共同生成的种子。对于 15 条的满额样本，三组分别是 6、4、5 条。程序记录每条关系的入样理由，并在双方作者标识相同或姓名相同的情况下记录作者重合线索。 [分层抽样实现](src/citationscope/discovery.py) · [冻结候选](outputs/kaiyu-core-qwen/candidates.jsonl)

**全文调度。** `analysis.py` 从候选池安排有限的全文尝试。归档 PDF 或已知公开入口加 `2`，对同一代表作新增四年时间段、方向、文献类型分别加 `0.7`、`0.4`、`0.3`。已核实身份或团队和标题摘要中的技术动词分别加 `0.8`，与代表作同一明确方向加 `0.35`。已分析的每条关系对相应代表作减 `0.6`，以该代表作未定位比例乘 `0.8` 补偿定位缺口。选取过程更新得分并记录触发原因。同样本复算则沿用原有的分析顺序。 [调度实现](src/citationscope/analysis.py) · [初始优先级](outputs/kaiyu-core-qwen/candidate_priorities.json) · [决策轨迹](outputs/kaiyu-core-qwen/agent_decisions.jsonl)

单条关系由有限状态机处理。`FETCH` 复用或获取 PDF，获取失败进入 `ALTERNATE` 查替代公开版本。`LOCATE` 确认参考文献和正文位置，`CLASSIFY` 应用规则，必要时进入 `EXPAND` 扩读并按配置调用模型。`STOP` 将本次得到的文档、定位和判定一起落盘，失败原因也进入审计记录。 [关系分析实现](src/citationscope/analysis.py)

## 6. 引用者的学者与团队身份

| 层级 | 证据与判定方法 |
| --- | --- |
| 作者索引 | 扫描候选论文署名、机构、署名位置和 ORCID、OpenAlex ID、Semantic Scholar ID，关联作者出现过的引用关系 |
| 作者身份 | 批量查询 OpenAlex 公开档案，并按需要查 ORCID 的公开任职、Semantic Scholar 或 ACL Fellow 名单。对同名者结合机构及稳定 ID 核验，竞争身份仍无法区分时转人工复核 |
| 重要学者 | 对照档案入口中的姓名或别名、机构、稳定标识及提到荣誉或职位的原文。重复出现的作者可追加有限的 ORCID 荣誉查询，自填荣誉线索保留待核验状态 |
| 研究团队 | 检查配置中的官方项目页，要求页面链接到对应的 arXiv 论文。记录项目页摘要、存档及检索时间，汇总同一团队已确认论文中重复出现的合作者 |

配置清单给出查证入口。当前样本可将 Jianfeng Gao 与 Microsoft Research 发布的 IEEE Fellow 说明关联，将 Dan Jurafsky 与斯坦福档案中的 MacArthur Fellow 说明关联。团队样本包括 Qwen Team 的两篇 Omni 技术报告以及 FunAudioLLM / CosyVoice 的 CosyVoice 3。个人档案、团队和论文正文各自保存证据；作者的重要身份用于调研优先级，引用用途由第 8 节的正文判定产生。 [身份核验](src/citationscope/identity.py) · [人物和团队识别](src/citationscope/research_profiles.py) · [公开来源配置](configs/kaiyu_public_sources.json) · [重要学者](outputs/kaiyu-core-qwen/important_people.json) · [重要团队](outputs/kaiyu-core-qwen/important_teams.json)

## 7. 全文获取、参考文献匹配与正文锚点

### 7.1 PDF 版本获取和版面解析

优先复用既有归档，并验证文件哈希和论文版本。否则从元数据中的开放获取链接和 arXiv、ACL Anthology、OpenReview、ISCA 等入口尝试下载。可进一步使用 Unpaywall、OpenAlex 题名查找、arXiv 检索或公开落地页的 PDF 元数据。直接尝试与替代尝试共享同一链接去重表，每条关系最多记 8 个 PDF 链接尝试。下载后检查文件格式，解析首页前 16 个文本块，比较规范化标题或 DOI。回退条件要求标题前五词和第一作者姓氏命中，并覆盖至少 85% 的不同标题词。 [全文获取与版本校验](src/citationscope/fulltext.py)

PyMuPDF 提取页内文本块及边界框。程序依据文本块在页中线两侧的位置判别双栏，以跨栏的宽块划分横向阅读区，再在各区按列和纵向位置排序。章节标题由短标题、编号和排版线索共同识别，进入参考文献后保留区段标记，识别到附录可重新识别正文。文本统一 Unicode 并修复部分断行。块记录保留页码、章节、块号和坐标，随 PDF 哈希缓存。 [版面解析](src/citationscope/fulltext.py)

### 7.2 参考文献与正文的两步匹配

1. **确认参考文献条目。** 合并跨文本块的条目，分别识别数字编号和作者年份键。以 DOI、arXiv、题名匹配为依据，分值分别为 5、4、3。放宽匹配时，缩略题名可得 2 分，需要首作者姓氏相同、年份相差最多一年、题名前五词命中，且 `SequenceMatcher` 顺序匹配到的词至少占目标题名词数的 72%。最高分并列时保留歧义，作者年份键需区分 `2024c` 这类后缀并避免使用重复键。
2. **定位正文锚点。** 在辨认出的条目基础上查找数字标记（含连号和组引）、作者年份、DOI 或 arXiv ID。放宽匹配支持从已确认目标标题提取模型名。遇到表格时查看附近题注和数值行，识别性能对照表。初读提取标记附近的句子，复读可扩大到段落，并在满足物理邻接条件时连接相邻块。
3. **保存可回查位置。** `ReferenceMatch` 留存条目匹配方法和原文，`Excerpt` 留存页码、章节、引用标记、短引、上下文、正文或表格类型，以及是否属于组引。附录中符合条件的引文也可以进入证据。页码从 PDF 的第一页起算。

[定位算法](src/citationscope/locator.py) · [结构化片段样本](outputs/kaiyu-core-qwen/spans.jsonl)

## 8. 引用用途分类及 Qwen 的参与方式

### 8.1 规则分类

`rule_findings()` 先识别性能对照表，再在引文锚点附近检查字词模式、章节、语句长度和归属。实现使用显式正则，结合 `we use/adopt`、`we extend/adapt/build upon` 等动作词与近邻引用标记判断，并对否定、条件、假设、组引和比较语境施加约束。相关工作段中的介绍性措辞可支持背景引用。词语匹配须结合位置和对象，例如表格题注加目标模型数值行可支撑基线比较。 [规则实现](src/citationscope/analysis.py)

| 三项重点用途 | 判断依据 |
| --- | --- |
| 明确正面评价 | 原句将肯定性的描述直接归给目标论文的贡献，例如写明目标工作开创了某个研究方向 |
| 方法采用 | 引用论文作者报告自己把目标方法、算法或模型用于实际研究流程，原句可定位到所用对象 |
| 方法扩展 | 引用论文作者交代沿用的技术来源及自己进行的修改、适配或新增部分，原句支持这项继承与变化 |

标签枚举还覆盖基线比较、性能验证、数据集复用、负面引用、背景引用和无法判断。一条关系可以有多个标签，每个标签对应自己的支持片段。报告的三项正向证据统计只纳入表中三项。 [标签定义](src/citationscope/models.py) · [统计口径](src/citationscope/reporting.py)

### 8.2 模型何时介入

启用模型时，初读仍由规则处理，保留独立有依据的非正向判定。扩读后，只将仍需判断、含技术线索且符合正文与章节条件的片段提交模型，每次最多 8 段。输入包括目标论文贡献、引用论文本身的元数据和最多 5 段相关方法、实验或讨论上下文。上下文按目标模型别名命中、与引文同节和技术措辞得分选取。规则模式则对扩读后的片段继续运行规则。 [扩读与上下文排序](src/citationscope/analysis.py) · [引文分类提示词](prompts/citation_analysis.md)

`llm.py` 调用 OpenAI-compatible `/chat/completions`，有单独的次数预算、请求频率和超时处理，并保存请求结果与结构化响应。Qwen 是 `kaiyu-core-qwen` 运行选用的判断模型。它可从程序提供的原句中提出用途、理由、短引和位置；新发现运行也可用配置的模型参与代表作短名单选取。该次 Qwen 比较沿用原来的名单和全文样本。 [模型适配](src/citationscope/llm.py) · [运行清单](outputs/kaiyu-core-qwen/manifest.json)

### 8.3 如何接受模型结果

模型返回 `accept`、`review` 或 `expand` 形式的结构化响应。程序逐条检查标签和片段 ID，要求置信度至少 `0.75`、状态为 `VERIFIED` 且模型未标出歧义。短引必须逐字出现在规范化的原文片段内，并保留引用锚点。对三项正向用途还要求给出目标贡献和引用作者采取的动作，并核对页码和章节。表格片段只接受基线比较，组引时限制需要直接归属的用途。校验日志保存被拒绝的判定及原因。如果整条关系的分类都缺乏足够证据，关系进入待复核。 [逐条校验实现](src/citationscope/analysis.py) · [实际校验记录](outputs/kaiyu-core-qwen/model_validation.jsonl)

## 9. 缓存、断点续跑和证据验收

**请求和归档。** 学术请求走 `http.py`，按站点设置间隔，并对指定的临时错误有限重试，遇到限流或部分服务端错误时进入冷却。缓存键取清理凭据参数后的 URL 哈希，PDF 请求另加 `#pdf`。流式下载检查 PDF 签名和体积，PDF 上限 25 MiB，其他响应上限 10 MiB；接收数据期间检查 35 秒传输时限。成功响应以内容 SHA-256 写入 `data/blobs/`，事件保留来源、状态、文件位置和采集时间。 [请求实现](src/citationscope/http.py)

**数据持久化。** `Store` 在 `citationscope.sqlite3` 使用 WAL。`state` 保存范围、候选、调度和中间状态，`evidence` 保存每条关系和身份记录，`events` 保存运行轨迹，`cache` 将请求映射到归档。各运行的状态与证据按 `run-id` 区分，同一数据目录中的请求缓存可共享。`--reuse-from` 复用发现快照，`--same-sample` 加载源运行的全文计划，`--cache-only` 让学术请求使用本地缓存，模型接口仍按独立配置运行。 [存储实现](src/citationscope/store.py) · [复算入口](src/citationscope/cli.py)

**导出前校验。** `evidence_validator.py` 检查关系是否来自冻结候选、标签与支持片段是否一致、来源和归档路径是否有效。它读取缓存 PDF，核对哈希和版本，再复查参考文献、正文标记、页码、章节和表格信息，并检查报告的证据链接和统计。`model_audit.py` 检查历史模型响应的结构与逐条证据条件，给出可复核的审计状态。 [证据校验](src/citationscope/evidence_validator.py) · [历史模型审计](src/citationscope/model_audit.py)

| 引用关系状态 | 含义 |
| --- | --- |
| `VERIFIED` | 当前判定有通过程序校验的支持证据 |
| `NEEDS_REVIEW` | 已取得全文，但参考条目、正文位置或引用用途仍有待人工判断之处 |
| `UNVERIFIABLE` | 当前运行未取得可核对的对应版本全文 |

阶段字段进一步区分 `fulltext_unavailable`、`reference_unresolved`、`reference_only`、`located_unknown`、`classified`。例如 `reference_only` 表示已认出参考文献条目，尚未定位正文锚点。 [阶段实现](src/citationscope/analysis.py) · [样本校验](outputs/kaiyu-core-qwen/validation.json)

## 10. 报告、交互浏览和评估

| 产物 | 阅读用途 |
| --- | --- |
| `report.md`、`report.html`、`explore.html` | 查看中文报告和逐条证据。浏览页可按代表作、用途和关键词筛选，再跳到证据或公开 PDF 指定页 |
| `representative_ranking.json`、`ranking_recomputed.json`、`representative_contributions.json` | 核对原选文理由、用归档指标重算的分项、贡献摘要及来源 |
| `evidence.csv`、`evidence.jsonl`、`spans.jsonl`、`documents.jsonl` | 核对每条关系的分类、原文位置和 PDF 哈希 |
| `candidate_author_index.json`、`important_people.json`、`important_teams.json`、`identity_evidence.csv` | 查看候选作者、重要人物、团队关联及其证据 |
| `review_queue.csv`、`model_validation.jsonl`、`agent_decisions.jsonl` | 复查待核实项、模型逐条验收和调度依据 |
| `coverage.json`、`validation.json`、`baseline_comparison.json` | 查看覆盖率、证据回查和同关系同版本的复算比较 |

中文报告由 `reporting.py` 依据结构化记录组装，再用 MarkdownIt 渲染 HTML。`explorer.py` 生成静态浏览页，筛选由浏览器中的 JavaScript 完成。`baseline_comparison.json` 按关系编号对齐两轮，标记同一 PDF 哈希，并在版本相同的子集上统计定位与核验变化。课程材料脚本可进一步读取导出，将结果整理为课程报告和幻灯片。 [报告导出](src/citationscope/reporting.py) · [浏览页实现](src/citationscope/explorer.py) · [课程材料脚本](tools/make_course_materials.py) · [样本报告](outputs/kaiyu-core-qwen/report.md)

`evaluation.py` 提供两套人工评估。定位评估要求同一预测片段命中人工标注页码和锚点，类别评估按引用关系及标签集合统计微平均 Precision、Recall、F1。正向影响补充评估分别处理引用用途、个人身份、团队关联，并用人工认可的页码和逐字短引核对正向证据。未完成独立标注的行不计入指标，分母为空时输出 `null`。 [评估实现](src/citationscope/evaluation.py) · [标注说明](evaluation/README.md)

## 11. 俞凯样本的实际结果

两轮冻结名单为 F5-TTS、ChemDFM、The Hidden Information State Model。每篇代表作取 15 条后续引用候选，全文预算内按三篇分别分析了 7、7、6 条关系。两轮对照的 20 条关系全部使用相同 PDF 哈希。 [代表作名单](outputs/kaiyu-core-qwen/representatives.json) · [同样本对照](outputs/kaiyu-core-qwen/baseline_comparison.json)

| 指标 | `kaiyu-core` 规则版 | `kaiyu-core-qwen` 模型版 |
| --- | ---: | ---: |
| 冻结候选关系 | 45 | 45 |
| 实际分析关系 / 取得 PDF | 20 / 20 | 20 / 20 |
| 定位到正文或表格 | 19 | 19 |
| 通过分类验证 / 待复核 | 11 / 9 | 11 / 9 |
| 基线比较 / 背景引用 / 明确正面评价 | 6 / 4 / 1 | 5 / 5 / 1 |
| 经核验的方法采用 / 方法扩展 | 0 / 0 | 0 / 0 |

模型版的候选全文覆盖为 `20/45 ≈ 44.4%`，已取得 PDF 的正文或表格定位率为 `19/20 = 95%`。其中正文定位 15 条，表格定位 5 条，有一条同时进入两个统计。Qwen 发起 3 次请求，均解析成功，有 2 项模型判定通过逐条校验。 [规则版统计](outputs/kaiyu-core/coverage.json) · [模型版统计](outputs/kaiyu-core-qwen/coverage.json) · [模型验收记录](outputs/kaiyu-core-qwen/model_validation.jsonl)

- **明确正面评价。** 在 *Towards Scientific Intelligence: A Survey of LLM-based Scientific Agents* 的 PDF 第 20 页，原句以 “ChemDFM (Zhao et al., 2025) pioneers …” 明确描述 ChemDFM 的开创性贡献。关系 `E-5ce06d5a5012` 在规则版和模型版均被验证，模型版保留了通过校验的评价短引。 [案例原文与页码](outputs/kaiyu-core-qwen/report.md#E-5ce06d5a5012)
- **方法采用候选。** CosyVoice 3 的 DiT 片段含有组引 `[25,44]`。模型提出方法采用，程序因归属无法单独确定而记录 `invalid_attribution`。关系 `E-934af4fff9c7` 仍有独立的基线比较证据通过。 [案例报告](outputs/kaiyu-core-qwen/report.md#E-934af4fff9c7) · [驳回记录](outputs/kaiyu-core-qwen/model_validation.jsonl)
- **核验总量相同，明细有所变化。** 模型版增加一条背景引用 `E-fb0ce13dc59b`，规则版由扩读得到的 Spark-TTS 基线比较 `E-d9a8818c016b` 在模型版进入待复核。两种模式在初读后执行的扩读分类路径不同。 [逐关系比较](outputs/kaiyu-core-qwen/baseline_comparison.json)

样本中的定位率和验证数衡量的是当前流程的覆盖与证据通过情况。补充人工评估的 8 条记录尚待人工标注，因此尚无这组样本的人工准确率、召回率或 F1。已取得全文也可能因参考文献归属或上下文歧义而无法确认用途。当前 PDF 解析依赖可提取的文本层，纯图片扫描件和部分复杂版面会限制定位。 [评估状态](outputs/kaiyu-core/evaluation.json) · [PDF 解析](src/citationscope/fulltext.py)

## 12. 本地运行与复查入口

在项目根目录安装依赖并准备运行环境后，可以启动一次新调研，或使用已有 SQLite 和 PDF 归档复算同样本。模型配置字段以 `.env.example` 为准。新调研需要访问学术数据源，复算的 `--cache-only` 作用于学术请求。 [安装说明](README.md) · [环境变量示例](.env.example)

```powershell
citationscope --config configs/kai_yu.json --run-id kaiyu-local run
citationscope --run-id kaiyu-local stats

citationscope --run-id kaiyu-replay --reuse-from kaiyu-core --same-sample --cache-only run
python -m citationscope.evaluation outputs/kaiyu-core evaluation/kaiyu_impact_annotations.csv --impact
python -m pytest -q
```

自动测试覆盖论文记录归一化、抽样、PDF 与引用定位、正向结论归属、结构化模型校验及身份相关回归。调查结果可先从 `report.md` 找到证据编号，再用 `evidence.jsonl` 和 `documents.jsonl` 核对短引、页码与版本。需要解释待复核原因时，按编号查看 `review_queue.csv`、`agent_decisions.jsonl` 或 `model_validation.jsonl`。 [基础测试](tests/test_citation_scope.py) · [分析回归](tests/test_analysis_regressions.py) · [影响与身份测试](tests/test_research_impact.py)
