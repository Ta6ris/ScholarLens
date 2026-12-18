# CitationScope 0.3.0 高价值引用召回改进

本次优化把“找到可能相关的正文”和“验证正向引用”分开。全文检索可以找到远离引文的评价或方法动作，最终仍要核对原句、目标贡献、归属、位置和 PDF 版本。新版沿用现有命令、SQLite 和工作台格式。

## 漏检原因与修改位置

| 原因 | 对应实现和改动 |
| --- | --- |
| 有摘要就跳过代表作正文。StateNet 这类名称甚至未必出现在论文题名里 | 先取得并校验代表作 PDF，从前两页及引言、方法、架构和结论等段落提取贡献、用途、模块、名称与历史别名，保留逐字来源和页码。 [contributions.py](src/citationscope/contributions.py) |
| 原流程补读到的远端段落只能当上下文，不能成为可核验的独立证据片段 | 匹配参考条目后扫描全文。用明确引文见证绑定名称，或以相邻句、段的明确指代绑定，保存证据句和归属句。只命中技术术语、出现竞争引文或共享名称仍留线索。 [locator.py](src/citationscope/locator.py) |
| 明确评价和技术行为依赖有限规则，比较、数据使用、评价容易混在同一标签里 | 扩展段落检索词和目标专属评价规则。在同一关系保存多项用途和独立倾向，模型可要求补证，程序保留原有置信度、逐字、页码和归属校验。 [analysis.py](src/citationscope/analysis.py) · [模型提示词](prompts/citation_analysis.md) · [复核](src/citationscope/audit.py) |
| 重要身份主要来自手工名单和 ACL 名录，查证发生时部分引用已经被筛掉 | 在分层抽样前扫描候选池的署名，按稳定标识加载档案，交叉查官方荣誉名录、ORCID 链接的机构主页和可证实的项目仓库。保存查询依据与状态，给已核实身份独立优先级。 [identity.py](src/citationscope/identity.py) · [research_profiles.py](src/citationscope/research_profiles.py) |
| 试查后的单一排序容易让一种候选占满调研名额 | 为身份、高被引、相关方法和长尾随机保留分层入口，使用固定种子，来源和入样理由随候选保存。正式全文队列有预算时先覆盖可用分层。 [discovery.py](src/citationscope/discovery.py) · [pilot.py](src/citationscope/pilot.py) |
| 缺全文、PDF 不能解析、正文歧义都可能落到同一待查口径 | 给缺口编码，根据类型换源、重解析、重找参考文献、补读、分句或查身份。恢复时保留此前已验证的证据。 [fulltext.py](src/citationscope/fulltext.py) · [gaps.py](src/citationscope/gaps.py) · [recovery.py](src/citationscope/recovery.py) |
| 未对全文新片段、贡献来源和漏检指标做独立一致性检查 | 验证器重读两篇 PDF，复现贡献、引用句与归属句。历史模型审计能识别新版标签及跨段锚点。报告保留旧字段，新增人工 Gold Set 与指标。 [evidence_validator.py](src/citationscope/evidence_validator.py) · [model_audit.py](src/citationscope/model_audit.py) · [high_value.py](src/citationscope/high_value.py) · [reporting.py](src/citationscope/reporting.py) · [evaluation.py](src/citationscope/evaluation.py) |

新流程为 **代表作全文贡献档案 → 候选池身份扫描 → 分层并冻结 → PDF 参考条目匹配 → 全文及跨句检索 → 归属核验 → A/B 证据**。同样本复算继续沿用原候选和正式队列。作者身份查证独立于语义模型。保留作者重合、姓名冲突和团队归属的既有约束。

## 输出兼容性

- `target_contribution_profiles.json` 保存 `fulltext`、通过版本核验的 `document`、`aliases`、`technical_terms`、`contributions`、`summary` 及尝试入口。每个从全文提取的名称、术语或贡献附原句、页码、章节和块号。题名元数据回退没有虚构页码。
- `sample_group` 为 `identity`、`high_citation`、`method` 或 `long_tail`，同一关系保留 `relations` 与 `sample_reason`。旧运行可继续缺省该字段。
- `citation_functions` 提供 `METHOD_ADOPTION`、`METHOD_EXTENSION`、`POSITIVE_EVALUATION`、`RESULT_COMPARISON`、`RESOURCE_REUSE`、`BACKGROUND`、`NEGATIVE`。保留原 `kind`、`labels`、`citation_function` 和 finding ID。历史性能验证在旧字段中继续保有原值。
- `stances` 独立提供 `EXPLICIT_POSITIVE`、`IMPLICIT_POSITIVE`、`NEUTRAL`、`NEGATIVE`、`MIXED`、`UNCLEAR`。旧 finding 可从原有标签回填默认倾向，模型可为每个片段提供显式倾向。
- `gaps` 分为 `FULLTEXT_MISSING`、`PARSE_FAILED`、`REFERENCE_UNMATCHED`、`ANCHOR_MISSING`、`GROUP_CITATION`、`SEMANTIC_UNCLEAR`、`IDENTITY_AMBIGUOUS`。`positive_search_status` 独立于关系的 `VERIFIED` 状态，只有已取得且解析全文、命中参考条目、完成检索且正文无未解决缺口时，才允许 `NO_POSITIVE_EVIDENCE_FOUND`。身份待查仍可与正文结论一起保留。
- `positive_candidate_ids` 记下带正向或动作线索的片段。`binding_quote`、`binding_anchor`、`binding_page` 提供另一处可回查的归属依据。待查或被拒绝的线索不会自动进入 A/B 证据。

[数据类型](src/citationscope/models.py) · [缺口编码](src/citationscope/gaps.py) · [新版证据缺口](outputs/kaiyu-recall-030-release/evidence_gaps.json) · [贡献档案](outputs/kaiyu-recall-030-release/target_contribution_profiles.json)

## 同样本验证

从提交 `350300c` 的源代码和提示词运行 0.2.0 基线，与 0.3.0 分别读取同一冻结样本。比较采用规则模式，候选 45 条、尝试关系 20 条、19 对已取得 PDF 的哈希全部一致。新版另外获取了三篇代表作的公开 PDF 作为贡献输入，共成功提取 23 条贡献或应用原文。比较中的“正向候选”对两轮均用新版同一组字面倾向/动作模式扫描已检出的正文，或计入正向判定。它是可复算的候选代理指标。 [基线覆盖](outputs/kaiyu-recall-baseline-020/coverage.json) · [新版覆盖](outputs/kaiyu-recall-030-release/coverage.json) · [新版校验](outputs/kaiyu-recall-030-release/validation.json)

| 指标 | 0.2.0 | 0.3.0 |
| --- | ---: | ---: |
| 全文获取 | 19/20 | 19/20 |
| 可归属的正文或表格定位 | 14 | 14 |
| 正向候选关系，共同代理口径 | 3 | 3 |
| 核实用途 / 待复核 / 全文不可核验 | 3 / 16 / 1 | 4 / 15 / 1 |
| A 类 / B 类 / 去重独立论文 | 1 / 1 / 1 | 1 / 2 / 2 |

新版新增确认了 SciEval 引用关系 `E-8cdb5ad5c15d`。原句把该基准的一个子集称为少数能反映所述能力的基准，结论范围限于这一子集。另一条 Omni-R1 关系在 PDF 第 2 页检出含 MMAR 的远端段落，并回链 `[5]`，但原句是在陈述引用论文自己的性能，因此未列为正向评价。17 条关系的正向影响仍无法确认，1 条完成必要检索后未发现正向证据。已确认的重要引用者和团队分别为 1 人和 1 个。 [SciEval 案例](outputs/kaiyu-recall-030-release/report.html#B-E-8cdb5ad5c15d-F-156a6c19429f) · [Omni-R1 原文片段](outputs/kaiyu-recall-030-release/report.html#E-b56105eff0ca)

另一次快速运行验证了新候选分层。16 条候选分布为身份 1、高被引 4、方法相关 4、长尾 7，正式全文预算 5 篇。此次使用本地缓存，获得 2 篇全文，覆盖面受缓存限制。四组进入全文的调度约束另有自动测试。 [快速分层记录](outputs/kaiyu-recall-030-stratified/coverage.json) · [候选明细](outputs/kaiyu-recall-030-stratified/candidates.jsonl)

## 测试、评估与仍待验证的情况

29 项测试通过。新增 8 项覆盖全文贡献与旧称、远端与跨段绑定、组引和竞争名称、PDF 缺口、四组预算、名单外官方身份、模型输出归属以及 Gold Set 指标。同步更新两项此前仍依赖旧调度接口的测试。Gold Set 中 9 条均待人工签核，候选、定位、正向和重要学者的 Precision、Recall、F1 保留 `null`。A 类没有扩大，固定样本结果也无法推出总体召回率已经提高。 [新增测试](tests/test_recall.py) · [Gold Set](evaluation/kaiyu_recall_gold.csv) · [指标输出](outputs/kaiyu-recall-030-release/recall_evaluation.json)

官方名录可能限流或依赖动态页面。姓名和主题相似、ORCID 自报头衔、单一索引机构等材料不足时仍需交叉验证。新提示和归因逻辑通过模拟模型接口回归，这一轮真实对照采用规则模式，尚未测量外部模型或大样本上的召回变化。

GROBID 可作为 PDF 结构化解析的补充，TEI 适合定位参考文献和章节。接入还需要本地服务、把 TEI 段落和引文映射到 PDF 页码与原句，并为失败时回退 PyMuPDF 保持同一可复现证据接口。本次继续使用 PyMuPDF，扫描件或损坏文本层走解析失败和换源路径。 [GROBID 文档](https://grobid.readthedocs.io/) · [现有解析器](src/citationscope/fulltext.py)
