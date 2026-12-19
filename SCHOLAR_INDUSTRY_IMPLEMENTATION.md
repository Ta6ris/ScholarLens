# 「产业与技术社区」实现与当前结果

范围为「开源与产业 → 学者整体影响 → 产业与技术社区」。核对对象为上海交通大学俞凯（Kai Yu），运行编号 `kaiyu-v5-top5-all-20261217`。正式归档没有 `verified` 产业或技术社区记录。文中的两次结果分别来自正式归档和整改后的隔离缓存复跑。[正式归档](outputs/kaiyu-v5-top5-all-20261217/ecosystem_impact.json#L6590) · [隔离复跑](.venv/scholar-remediation/phase3/kaiyu-v5-top5-all-20261217/ecosystem_impact.json#L10765)

## 1. 运行入口与输入

```powershell
.venv/Scripts/python.exe -m citationscope.scholar_impact kaiyu-v5-top5-all-20261217 --only industry
```

该入口读取运行的 `manifest.json`、学者档案及既有 `ecosystem_impact.json`，构建 `ScholarProfile`。`--only industry` 使用归档中已有的开源成果生成项目搜索词。运行三个学者模块时，产业模块同时读取同轮开源模块采集并合并后的项目。SQLite 在 `scholar-impact/<run_id>` 下记录专项事件，正式案例归入 `scholar_impact.cases`，其中 `category=industry`、`source_type=scholar_web`。代表作网页采集使用独立的代码入口及归档字段。[学者专项运行](src/citationscope/scholar_impact.py#L665) · [代表作网页采集](src/citationscope/web_impact_search.py#L96)

默认最多 6 组查询，每组 5 条结果，合并后深查 8 页。`web_followup_queries` 默认预留 1 组追查，计入 6 组总额。学者专项三个模块共享 `http_budget=900`、`llm_budget=120`，产业模块分别记录本次实际调用数。缺少 `TAVILY_API_KEY` 时模块标记 `skipped`。`--cache-only` 禁止发起新 HTTP 和模型请求，Tavily 客户端仍先检查凭证配置，模型缓存也依赖已启用的模型配置。`--refresh` 和 `--cache-only` 互斥。[预算配置](src/citationscope/scholar_impact.py#L30) · [设置](src/citationscope/models.py#L43) · [CLI](src/citationscope/scholar_impact.py#L775)

## 2. 搜索词与网页样本

| 搜索对象 | 生成规则 |
| --- | --- |
| 学者姓名与机构 | 取首个姓名别名、首个机构，配合 `industry OR company OR collaboration`，保留身份限定。 |
| 团队与平台组织 | 使用已核验团队名称或括号中的缩写，以及已核验、归属团队的平台组织账号。按照标准化名称去重。`OpenDFM` 来自已核验平台组织。 |
| 开源项目 | 取已核验的 `SCHOLAR_PROJECT`、`LAB_PROJECT` 记录，有项目标识才进入候选。优先官网明确关联、GitHub 项目及社区指标较高者，再按组织与模型平台分配搜索机会。项目名去除部分版本后缀后用于系列去重，同组织同系列的 HF 模型可并入 GitHub 项目的查询。 |
| 第二轮追查 | 当第一轮命中标题或摘要同时出现团队或项目名与部署、集成、实施词时，生成定向查询。按查询文本和锚点去重，存下触发追查的 URL。没有可追查线索时，剩余名额给其他已确认锚点。 |

`industry()` 通过共享的 Tavily 客户端 POST `/search`，使用 `basic` 模式，请求参数关闭结果全文和生成式回答。结果保留标题、URL、摘要以及可用的相关度和发布日期。URL 规范化后汇总，记录每页命中的查询和锚点，保留其最靠前的搜索名次。按优先顺序择页时，依次考虑新锚点覆盖、域名已入选次数、名称命中、Tavily 相关度、搜索名次和命中名称数量。认证失败、限流或访问拒绝会提前停止后续查询组。[锚点生成](src/citationscope/scholar_community.py#L504) · [追查和网页选择](src/citationscope/scholar_community.py#L563) · [Tavily Search](src/citationscope/web_search.py#L57)

## 3. 正文提取与缓存

1. 先按 URL 查找当前运行的 `web_extract_snapshot`。单页正文 SHA-256 和原始 Tavily 响应 SHA-256 均须通过校验，并核对该 URL 在原响应中的正文与保存内容一致。这样即使深查列表改变，之前的单页正文也可复用。联网模式下正文缓存默认 7 天，查询缓存默认 3 天。`--refresh` 跳过单页复用。Tavily 批量请求的缓存键包含排序后的请求体。[单页复用和批量提取](src/citationscope/web_search.py#L89) · [HTTP 缓存键](src/citationscope/http.py#L86)
2. 对仍缺正文的页面调用 Tavily POST `/extract`，使用 `basic` 模式和 `markdown` 格式。正文不足 100 字符或未取到时回退到直接读取网页。HTML 解析先提取 Open Graph、JSON-LD 和可用日期，再去掉脚本、导航、页脚等区域，从 `article`、`main` 或 `body` 提取文本。网络请求使用公共地址检查和共享 HTTP 预算，直接读取不执行页面的 JavaScript。[正文回退](src/citationscope/scholar_community.py#L703) · [HTML 提取](src/citationscope/web_impact_search.py#L51) · [公开地址检查](src/citationscope/web_impact_search.py#L32)
3. 模型最多看到前 8,000 个字符，正文至少 100 字符才进入关联检查。正文须出现已核验团队全名、已确认项目全名，或同时出现机构等身份上下文和学者或团队名称。候选排序使用的标题与摘要只作检索线索，证据摘录从正文取得。[正文与关联检查](src/citationscope/scholar_community.py#L711)

## 4. 模型分类和证据准入

`classify_web()` 向配置的 Chat Completions 模型传入学者、别名、机构、团队、项目、发布方和一份 ID 为 `article` 的正文。返回字段为 `impact_type`、`document_id`、`evidence_text`、`publisher_type`、`summary`、`use_case`。模型响应缓存按端点和请求体计算，模型名、提示词或正文变化都可能产生新缓存键。[分类实现](src/citationscope/scholar_community.py#L610) · [提示词](prompts/scholar_industry.md) · [模型缓存](src/citationscope/llm.py#L48)

- 程序逐项检查 JSON 对象、分类枚举、`document_id` 和摘录。摘录需为 12–800 字符的连续原文。`exact_excerpt()` 匹配时容许空白差异并忽略大小写，归档保存从正文实际匹配到的原文本。首次摘录无法定位且处于联网模式时，发送一次不超过 3,000 字符的片段进行修复，保持原影响类型。修复请求计入模型预算。[分类及摘录复核](src/citationscope/scholar_community.py#L610) · [摘录匹配](src/citationscope/impact_common.py#L117)
- 通过摘录校验后，仍须把摘录绑定到真实目标。项目短名需要团队、组织名或正文中的项目全名支持。摘录包含学者姓名时，正文还须包含机构或团队上下文。程序再对原文运行行为词检查。四类企业行为还要求正文元数据提供明确发布方、模型将其判为 `company`、发布方未命中学者或团队名称，并且摘录出现发布方自述和具体动作，避开计划、假设、演示或否定表述。发布方缺失时可直接读取页面元数据补查。[行为与发布方核验](src/citationscope/scholar_community.py#L736)

| 类型 | 单条记录支持的含义 |
| --- | --- |
| `INDUSTRY_COLLABORATION` | 企业公开披露合作或联合研发。 |
| `INDUSTRIAL_ADOPTION` | 企业自述在自身产品、服务或业务中使用相关技术。 |
| `PRODUCT_INTEGRATION` | 企业自述将相关技术接入产品或服务。 |
| `PRODUCTION_DEPLOYMENT` | 企业自述用于生产环境，原文有相应部署或生产语境。 |
| `TECHNICAL_COMMUNITY_USE` | 外部发布方描述具体使用或复现，校验发布方和假设措辞。 |
| `COMMUNITY_DISCUSSION` | 原文讨论技术的实现、评测、推理或局限。 |
| `PUBLIC_HOSTED_SERVICE` | 公开提供 API、端点或托管服务。该类型只记录服务可用。 |
| `MENTION_ONLY` | 普通提及。没有通过模型和摘录校验时也使用这个默认类型，最终含义需结合状态与错误码判断。 |

## 5. 判定、归档与工作台

- `verified` 需要通过归属、行为及对应类别的发布方约束，并提供证据 URL、摘录、快照路径和 SHA-256。`candidate` 保留搜索线索与核验失败原因。`rejected` 包括有摘录的普通提及，或者同一发布方对同一来源和类型提供明确停止使用的反证。后者在合并时记录旧快照和判定变化。案例同时记录搜索锚点、查询、摘要、采集时间、正文来源及关联项目。[状态及详情](src/citationscope/scholar_community.py#L778) · [证据字段校验](src/citationscope/impact_common.py#L39) · [快照合并](src/citationscope/scholar_impact.py#L600)
- 执行诊断按阶段拆分。`errors` 记录失败原因、来源及必要上下文，例如 `tavily_extract_failed`、`direct_fetch_failed`、`anchor_not_found`、`invalid_json`、`invalid_document_id`、`invalid_impact_type`、`quote_too_short`、`quote_not_found`、`publisher_not_supported` 和 `action_not_supported`。`attempt_statistics` 只记录最近一次尝试，`statistics` 可以沿用上一轮有效覆盖数据。模块部分完成时合并案例，失败或跳过时保留历史，完整结果才替换模块快照。写入经租约保护、同目录临时文件和原子替换。[归档更新](src/citationscope/scholar_impact.py#L641) · [原子写入](src/citationscope/ecosystem_impact.py#L59)
- 工作台的网页漏斗取最近一次尝试的数据，依次显示候选、深查、正文、关联、有效分类、原文匹配和核实案例。模型解析与有效分类属于不同计数。产品集成、产业应用、生产部署按各自的 `verified` 类型和规范化 URL 统计。模块部分完成且没有相应已确认记录时，指标为 `null`，显示「暂无数据」。已确认的合作、讨论或托管服务在案例列表中以相应类型展示。「代表性案例」只选有可回查原文的已确认记录，当前产业维度无入选项。[统计口径](src/citationscope/scholar_impact.py#L538) · [工作台漏斗](src/citationscope/static/ecosystem-panel.js#L630) · [代表性案例](src/citationscope/static/ecosystem-panel.js#L363)

## 6. 当前样本在哪些环节中断

| 指标 | 正式归档 | 整改后的隔离缓存复跑 |
| --- | ---: | ---: |
| 查询组 | 6 | 6，3 组有缓存结果 |
| 去重候选网页 | 25 | 15 |
| 深查网页 | 8 | 8 |
| Tavily 提取或单页快照复用成功 | 7 | 3，均为单页复用 |
| 含备用读取在内取得正文 | 8 | 4 |
| 完成分类并匹配原文摘录 | 2，均为普通提及 | 本轮未进入模型核验 |
| 新确认的产业与技术社区案例 | 0 | 0 |
| 归档中的候选／排除记录 | 6／2 | 10／2，含历史记录 |

**正式归档。** 查询主要围绕俞凯与上海交通大学、`X-LANCE` 和 `X-LANCE/SLAM-LLM`。8 页均取得正文，但 6 页留下旧版汇总错误 `model_output_or_quote_invalid`，该错误无法从 JSON 逐页区分是模型分类、文档标识还是摘录失败。通过校验的两页是人物介绍类来源，仅支持普通提及。最后一次正式导出记录 0 次新模型请求。SQLite 的历史专项事件中，`scholar_industry` 有 14 条 `qwen3.7-plus` 响应成功解析事件，事件次数包含此前多次执行。[正式产业模块归档](outputs/kaiyu-v5-top5-all-20261217/ecosystem_impact.json#L6590) · [模型事件](src/citationscope/llm.py#L191)

**隔离复跑。** `Kai Yu`、`X-LANCE` 和 `X-LANCE/SLAM-LLM` 的首轮查询各命中 5 条缓存结果。`OpenDFM`、`OpenDFM/ChemDFM` 和 `SLAM-LLM` 的定向追查缺少缓存，归档中的 `SOURCE_UNAVAILABLE` 对应 `not_in_cache`。8 页深查里有 5 页缺少 Tavily 提取缓存，其中 1 页用直接读取缓存取得正文，4 页两种路径均缺缓存。取得的 4 页通过关联检查，随后因 `model_unavailable` 停在模型阶段。此次复跑全程新增 HTTP 和 LLM 请求均为 0，因此只能核对执行链路和现有覆盖，无法从该次结果测量新查询或新提示词的在线召回与核验效果。[最近尝试的查询和错误](.venv/scholar-remediation/phase3/kaiyu-v5-top5-all-20261217/ecosystem_impact.json#L10765)

目前的结论限于已取得的网页样本。正式归档中通过分类和摘录核验的页面只提供人物介绍，整改后有三组查询和四个深查页面受缓存缺口影响，四页可用正文尚未完成新规则下的模型核验。编写本文时重跑学者影响和公共网页检索专项测试，45 项通过。测试用 Mock 覆盖多锚点搜索、网页去重与覆盖、提取回退、摘录修复、实际集成与计划部署的边界，以及部分运行和失败后的归档保护。[测试用例](tests/test_scholar_impact.py#L279) · [公共网页检索测试](tests/test_web_search.py)
