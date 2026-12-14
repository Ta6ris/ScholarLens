# 俞凯引用关系人工标注

正向影响、个人身份与团队关联的补充样本见 [kaiyu_impact_annotations.csv](kaiyu_impact_annotations.csv)。个人以档案真实身份为单位，团队以官方项目页能否对应所署名论文为单位，引用用途以原文直接支撑为单位。只有独立标注者填写审核者及人工标签后的样本才进入指标计算。

补充表的 `gold` 填 `yes` 或 `no`。正向证据填写人工确认的页码和逐字短引。运行 `python -m citationscope.evaluation outputs/kaiyu-core evaluation/kaiyu_impact_annotations.csv --impact` 计算结果。

新选代表作的标注样本见 [kaiyu_fresh_impact_annotations.csv](kaiyu_fresh_impact_annotations.csv)。先核查 `outputs/kaiyu-impact-verified` 中同样本关系，MiMo Audio Team 的项目页与论文归属使用 `outputs/kaiyu-impact-adaptive`。对不同运行样本评分时，只纳入该运行已取得核查材料的关系。新版评估按 `high_value_evidence.json` 中通过验证的 B 类判定计分。标注前保留 `gold` 和 `reviewer` 为空。

样本来自 `kaiyu-release` 的 20 条全文尝试，以证据编号冻结 10 条。覆盖三篇代表作、数字和作者年份引用、正文和表格、原先未定位关系以及组引。该样本用于诊断和检查标注一致性，比例不代表全部候选分布。

1. 复制 `kaiyu_annotations.csv`，通过 `documents.jsonl` 查找证据编号对应的 PDF、来源和 SHA-256。独立打开同一版本，先匹配参考条目，再判断正文或表格的引用。
2. 在 `located` 填写 `yes` 或 `no`。若为 `yes`，在 `pages` 填从 1 起的 PDF 页码，多页使用竖线分隔。在 `anchor` 填该处可逐字回查的引文标记或明确绑定的模型名。
3. 可确认用途时填写 `citation_functions` 和 `original_quote`。多个用途用竖线分隔。基准比较、资源复用及方法采用需分别判断。组引不能支持无法具体归属的评价。用途不明时保留空标签并填写 `notes`。
4. 审核完成后填写 `reviewer`，将 `review_status` 改为 `human_verified`。有两名标注者时，先分别保存各自记录，再在仲裁副本中记录理由。

用途集合为 `METHOD_ADOPTION`、`METHOD_EXTENSION`、`PERFORMANCE_VALIDATION`、`BENCHMARK_COMPARISON`、`DATASET_REUSE`、`POSITIVE_EVALUATION`、`NEGATIVE_CITATION`、`BACKGROUND_MENTION`。

`python -m citationscope.evaluation outputs/kaiyu-refined evaluation/kaiyu_annotations.csv` 输出结果。定位需在同一预测片段命中页码与锚点，位置错误同时计一次误报和一次漏报。语义按论文关系和标签计算 micro Precision、Recall、F1，分母只含确认用途的人工样本。未签核记录不进入计算，结果为空时输出 `null`。旧版的 [Codex 页面抽查](../outputs/kaiyu-release/manual_audit.md) 是复查线索，未作为人工标签导入。
