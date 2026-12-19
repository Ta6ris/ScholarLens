# 论文引用之外的影响力分析

ScholarLens 以目标学者的候选论文为入口，调查相关 GitHub 仓库、Hugging Face 模型与数据集，以及第三方模型卡、公开托管服务和下游研究团队。系统同时保留平台传播指标、下游文档中的复用声明和论文正文中的采用证据。三类来源各自回答资源传播有多广、公开文档声明做了什么、后续研究具体采用了什么。本文以俞凯调研的现有归档说明实现和覆盖范围。 [拓展需求](prompt_new.md)

## GitHub 和 Hugging Face 资源采集

| 来源 | 发现与关联 | 保存字段 |
| --- | --- | --- |
| GitHub | 从论文摘要提取仓库链接，并以已知论文的 arXiv ID 查询内置项目入口。缺少入口时按简短项目名搜索，最多读取两个候选仓库。README 中的 DOI、arXiv ID 或规范化后的完整长题名，以及论文摘要中的仓库链接，都可作为关联依据。 | 仓库链接、Stars、Forks、最近推送时间、关联依据、来源和采集时间字段。 |
| Hugging Face | 按项目名分别搜索 `models`、`datasets` 和 `spaces`，每类最多返回 20 条。读取平台元数据的 `tags`，保留能匹配 DOI、arXiv ID 或完整长题名的条目。 | 资源类型、账号和资源名、页面及 API 入口、关联依据、Downloads、Likes 和采集时间。 |

内置项目映射提供检索入口，资源仍须通过关联校验。GitHub 的计数来自仓库元数据接口，README 单独取回作为关联证据。HTTP 层保存请求记录和内容快照，缓存命中沿用原采集时间。单次快照适合描述该次 API 返回的计数，独立用户规模和历史走势需要额外数据。 [资源采集](src/citationscope/ecosystem.py) · [HTTP 归档](src/citationscope/http.py)

开启 `pilot_works` 的代表作试查会调用资源采集。`resource_signal()` 分别以 10,000 Stars 和 100,000 Downloads 为对数归一化的上限，取各资源可用得分中的最大值。没有可用计数时该维度为 `None`，计算多维分时跳过缺失项并重新归一化权重。生态信号在该多维分中的基础权重为 20，还会随其他维度一同提供给启用的 Agent 选文。导出的 `ecosystem.json` 保存目标论文和 `selected` 标记，允许同时查看正式代表作和试查作品。 [试查与评分](src/citationscope/pilot.py) · [Agent 选文](src/citationscope/inquiry.py) · [结果导出](src/citationscope/reporting.py)

## 下游复用和产业公开服务

`downstream.py` 从指定运行的本地 `representative_ranking` 读取已关联资源。它用 GitHub 仓库的所有者账号排除同名 Hugging Face 账号，再读取余下模型的原始 `README.md`，通过项目名和特定文本规则提取移植、微调、基础模型与量化声明。每条结果保留目标作品、资源、证据类型、原文、URL、采集时间和 SHA-256，写入 `adoption.json`。账号筛选只能排除同名账号，组织关系与代码实现仍需另行核查。当前规则主要覆盖 F5-TTS、ChemDFM 和 SLAM-Omni 等项目名。 [下游采集实现](src/citationscope/downstream.py)

产业服务使用定向的公开文档核查。发现 F5-TTS 的仓库入口后，系统读取 fal 的 API 文档，检查模型标识和 `fal.subscribe` 调用示例，将结果登记为「公开托管 API · 未核实客户使用」。采集只读取文档。现有记录支持服务公开提供这一结论，客户使用、生产部署和商业规模仍缺少证据。 [公开 API 文档](https://fal.ai/models/fal-ai/f5-tts/api)

Web 工作台的「开源与产业」从 `ecosystem.json` 和 `adoption.json` 展示资源、计数、关联依据及复用原文。「影响力图谱」可按作品查看论文、关联资源和已核验的引用者节点。将下方的 `your-pilot-run-id` 替换为已有试查运行的编号，在项目根目录采集下游证据并启动工作台。`suite` 的完整模式也会调用下游采集。 [页面实现](src/citationscope/static/console.js) · [实验入口](src/citationscope/suite.py) · [本地工作台](http://127.0.0.1:8765/)

```powershell
.venv/Scripts/python.exe -m citationscope.downstream your-pilot-run-id
.venv/Scripts/python.exe -m citationscope.console
```

## 学术社区与产业研究团队

项目通过后续论文的署名和公开档案调查学术社区影响。人物侧核对稳定作者 ID、署名、机构及官网或正式名录，保留荣誉原文和来源，同名冲突进入待复核。ORCID 自报荣誉作为待复核线索。团队侧从配置提供的项目页出发，核对对应论文的 arXiv ID。若项目页未直接给出论文 ID，则检查是否链接指定的官方技术报告，并校验报告版本。核实的档案以 `evidence_id` 关联具体引用关系，可用于候选优先级和高价值证据判定。团队发文归属和论文具体采用行为各有对应依据。 [公开档案实现](src/citationscope/research_profiles.py) · [来源配置](configs/kaiyu_public_sources.json) · [高价值证据判定](src/citationscope/high_value.py)

针对后续论文，V5 把模型、代码、数据集、组件和评测协议复用表示为不同的结构化主张。准入检查要求主张能绑定到目标论文引用锚点，短引能回查到对应片段，动作主体、复用对象及组合引用归属符合规则。主张通过复审后保留在 `impact_claims.jsonl`，可按引用关系追溯页码、短引和证据片段。论文中声明采用代码与仓库实际依赖、提交历史仍属于不同证据来源。 [主张校验](src/citationscope/claims.py) · [复审与记录](src/citationscope/research_runtime.py)

## 俞凯调研中的实际产物

| 实验归档 | 实际观察 |
| --- | --- |
| `kaiyu-deepseek-h5` 的平台资源 | 含试查作品共 27 项，分别为 6 个 GitHub 仓库、12 个 Hugging Face 模型和 9 个数据集。2026-12-15 归档中，`SWivid/F5-TTS` 仓库为 15,757 Stars、2,312 Forks，Hugging Face 同名模型的 Downloads 字段为 1,040,011。SciEval 和 META-GUI 数据集也有快照，均标记为试查作品。 [资源明细](outputs/kaiyu-deepseek-h5/ecosystem.json) |
| `kaiyu-deepseek-h5` 的下游证据 | 共 8 条，分别为 fal 托管 API 文档 1 条、F5-TTS 的 MLX 移植声明 1 条、希腊语微调声明 1 条、匈牙利语和土耳其语基础模型声明 2 条，以及 ChemDFM 的量化声明 3 条。 [下游证据](outputs/kaiyu-deepseek-h5/adoption.json) |
| `kaiyu-deepseek-h5` 的公开档案 | 人物档案有核验通过的 Jianfeng Gao 署名及公开荣誉记录。团队档案有 3 条已核验的团队与论文关联，覆盖 Qwen 团队的 Qwen3-Omni、Qwen2.5-Omni 两篇技术报告，以及 FunAudioLLM 的 CosyVoice 3 论文。 [人物档案](outputs/kaiyu-deepseek-h5/important_people.json) · [团队档案](outputs/kaiyu-deepseek-h5/important_teams.json) |
| `kaiyu-v5-top5-all-20261217` 的正文主张 | 固定前五篇代表作，处理全部 428 条候选。归档的 228 条系统核验主张中，模型复用标签 6 条、协议复用 5 条、数据集复用 4 条、组件复用 2 条，代码复用 0 条。计数单位是主张。此运行直接使用固定代表作，未重做生态试查，也未导出 `ecosystem.json` 或 `adoption.json`。 [运行指标](outputs/kaiyu-v5-top5-all-20261217/research_evaluation.json) · [逐项主张](outputs/kaiyu-v5-top5-all-20261217/impact_claims.jsonl) |

例如，*Continuous Audio Language Models* 第 9 页写明在 LibriSpeech `test-clean` 上沿用 F5-TTS 的评测协议，对应主张 `C-44dc704d3a43f0c3cb09`。复用标签仍需人工核查。抽查发现，*TTSDS2* 的两条 `DATASET_REUSE` 主张均以 F5-TTS 与其他系统的横向评测结果为短引，动作描述涉及后续论文新建的数据集。现有片段支持 F5-TTS 被纳入评测，无法据此确认 F5-TTS 自身数据集被复用。 [逐项主张与短引](outputs/kaiyu-v5-top5-all-20261217/impact_claims.jsonl)

## 专项采集

专项采集使用 `python -m citationscope.ecosystem_impact <run_id>`。支持 `--only github`、`--only huggingface`、`--only web`、`--refresh` 和 `--cache-only`。按正式代表作读取已归档的资源，缺少平台资源时按论文标识补查。启用完整 `suite` 自动采集，可在调研配置中加入 `"ecosystem_impact": {"enabled": true}`。独立命令的 `--config` 直接读取该配置对象。 [运行入口](src/citationscope/ecosystem_impact.py) · [默认参数](src/citationscope/impact_common.py)

| 模块 | 方法与默认预算 |
| --- | --- |
| GitHub Fork | 每篇作品最多取 30 个 Fork，深查 5 个。读取 Fork 归属、README 和默认分支的 Compare 结果。仓库关系与移植、扩展、优化或复现分别核验。 |
| GitHub Issues | 每篇作品最多读取 50 条候选，排除 PR。每篇作品深查最多 5 个讨论，每个读取最多 5 条评论，优先检查外部开发者的具体使用描述。 |
| Hugging Face 衍生模型 | 每篇作品最多选 3 个关联基础模型。按基础模型 ID、项目名和别名搜索，每查询最多 30 条，每个基础模型最多核查 10 张模型卡。精确校验 `base_model`，并兼容列表和 README 声明。 |
| 技术博客与产业案例 | 每篇作品最多发出 4 组 Tavily 查询，每组取 5 条。URL 规范化后最多读取 8 个正文，优先使用批量提取，对失败页回退至直接读取。分类时验证原文。公开托管、企业采用和生产部署分别取证。 |

`GITHUB_TOKEN` 和 `HF_TOKEN` 可选。网页采集读取 `WEB_SEARCH_PROVIDER=tavily` 和 `TAVILY_API_KEY`，缺少 Tavily 密钥时跳过网页搜索。模型接口用于语义分类，未配置时保留可独立核验的仓库关系与模型卡证据。GitHub 及搜索结果快照默认缓存 3 天，模型元数据、模型卡和网页正文缓存 7 天。结果归档到 `ecosystem_impact.json`，保留发现路径、来源、原文和核验状态。工作台支持按来源、类型、状态和代表作筛选。 [环境变量模板](.env.example) · [Tavily 接入](src/citationscope/web_search.py)

采样范围受 API 配额、公开页面可访问性和搜索索引限制。Fork 检查覆盖第一层关系，模型卡和社区自述属于公开声明。客户规模、完整代码依赖和跨平台用户去重仍缺少相应数据。下载量、Stars 和 Forks 以平台字段独立呈现。

网页搜索结果的标题、URL、摘要和相关性分数用于筛选候选。提取正文另存为可回查快照，并记录对应的网页 URL 与采集时间。已知发布日期单独保存，缺失时留空。可用 `python -m citationscope.web_search --check` 验证搜索及正文提取连通性。 [专项实测产物](outputs/kaiyu-v5-top5-all-20261217/ecosystem_impact.json)

前五篇代表作的 Tavily 实测得到 84 条网页线索，选取 40 条核查，其中 33 条通过 Tavily 提取正文。`qwen3.7-plus` 共复核 34 个页面，最终核验 1 条 ChemDFM 技术教程，保留 16 条待核验线索，排除 23 条仅提及目标的案例。企业采用和公开托管各有 1 条待核验线索，生产部署核验为 0。 [网页案例与证据](outputs/kaiyu-v5-top5-all-20261217/ecosystem_impact.json)
