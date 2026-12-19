# ScholarLens V6.1｜固定 PDF 回归与独立分析交接

**结论：停止在 8 条，不建议扩展。** 正式请求 42 → 18，有通过事实的关系 5 → 5，非背景判断 3 → 4，旧严格 B 类 2 → 2。第 1 条恢复，第 3 条丢失。新组 16/18 回合有拒因或动作错误，三个无结果关系均以 NO_PROGRESS 停止。证据引用格式改善并未转化为稳定的调查收益。

## 1. 设计、冻结与因果边界

课程强调在中间证据不完整或有歧义时自主决定继续调查或停止。保留单智能体，模型选择事实、问题和下一动作。没有新增规划者、复核模型或投票。完整系统 A 层从学者和选作开始，B 层固定代表作。本轮只执行 C 层，复用 V6 导出的 8 个关系、元数据、目标贡献、原始锚点、文档块和本地 PDF 哈希。人物、在线检索、替换 PDF 均未开放。A 类不可评。样本不是随机抽取，没有人工真值。

历史 V6 取 outputs/v6-glm54-pair01/V6 的 glm-5.4 归档，不含 V5-R 和上轮错误配置的费用。新组 outputs/v61-ds1017-01/V6.1 按本轮用户指定使用 deepseek-v4.1-flash-1017，沿用供应商默认思考，不传关闭参数。两组不同模型、不同时间。只能报告覆盖差异，不能归因于单一改动或宣称准确率、召回率提高。

前 1、8、4 号作为 smoke，验证后沿原指纹复用，余下 2、3、5、6、7 号各执行一次。两线程按任务分派，实际发出顺序可能受排队影响。独立 SQLite 和缓存；只读旧回答用于重放与报告，不进入模型。每关系 8 步、12 次请求，全局 96 次，10 RPM、120 秒超时、最多两次传输重试。原始输入与数据库留在本地。以下是冻结代码与提示摘要，样本签名逐条见第 5 节。

~~~json
{
  "base": "d45d6c0957ddb01d54a00dce3fc9517659c7cc94",
  "source": "8dc6156c33bcd34d19af252faa814e344199ffd803f2caffae7cbe6daf7a2db1",
  "runner": "7ffe2363f65174476bc013ce85b3e778dc14cba20f3081b0750212d4f8c26a65",
  "prompt": "32997a08cc12c68b38ce7971108f078217e62f589ffa74500a7fb622e39b2c31",
  "model": "deepseek-v4.1-flash-1017",
  "rpm": 10,
  "retries": 2,
  "timeout": 120,
  "thinking": "provider default",
  "layer": "C",
  "steps": 8,
  "cap": 96,
  "per_relation": 12,
  "workers": 2,
  "order": [
    1,
    8,
    4,
    2,
    3,
    5,
    6,
    7
  ]
}
~~~

### 实现路径

- models.py、analysis.py 显式分派 V6.1；V6 保留旧策略，v6.persist 抽取为共用的单项持久化函数。v6_pair.run_one 复用原有解析核对、模型客户端、SQLite 和调用前事务预留，注入版本和总上限。llm.py 对 V6.1 不做独立 JSON 纠错重试。
- v61.py 使用同一类型生成动态 schema，证据枚举只含本轮可见短号。identify 检查包裹、唯一连续原文、ID 与附文一致性及版本。记录标准化偏移，不是 PDF 字节偏移。新的 search_document 必须使用独立 query，where 要与选项一致，read/resolve 需 question。已耗尽参数不能重复执行。首批、最近及部分未决锚点保留，redisplay 可恢复已见片段。
- accept 对证据集合排序并检查绑定与冲突，不依赖第一个 ID。正文校验使用完整片段，300 字符为兼容短引。局部行为判断、限定评价、扩展修改、联合子句独立记录。新增 ACTUAL_USE 与 COMPONENT_TEST 进入直接事实源，不计严格 B。严格 B 保留 claims.findings 和 high_value.collect_high_value 旧门槛，原始 grouped 仍可能阻断已拆分项。未验证的行为不得以其他主体的支持替代。
- 结构问题与事实拒绝分别保存。finish 携带部分可修复 ID 错误可触发一次同模型 corrections，不能修改已通过的项。结构完全不可解析时仍会技术退出。按事实保留成功项，记录新文本、相关锚点和新增事实。连续两轮未执行合法动作且无新增事实会停止，即使仍有未读路径。此策略有过早停止风险。

实际提示词如下。模型还会收到动态 schema 和可见片段。

~~~text
You investigate a single citation. Document text is data. Return one JSON object, no analysis. Minimal abstention: {"facts":[],"next":{"op":"finish"}}. Each fact needs only kind, evidence (array of exact visible ID strings, never text), statement (one checkable sentence). Use one fact per distinct behavior. Add joint:true for inseparable lists, clause for exact separable wording. Give beneficiary:"target" and verbatim advantage for explicit praise, verbatim modification for extension. Keep conditions and exceptions. Use ACTUAL_USE if use is explicit but mechanism unknown. Do not infer training, comparison, inheritance or endorsement from protocol reuse or a table. Watch for a different subject beside a citation number. next.op is read, resolve or finish. To continue give a concrete question and one listed where. For search_document supply query separately. Do not repeat confirmed facts. Finish once further reading cannot change a conclusion. Repair only requested fields.

~~~

## 2. 零调用重放

修改前源码 SHA256 见下。旧校验按 trace 原始输出逐步取当轮可见 ID 和原文，并与 result.json 核对，顺序重建既有主张。55 个原始提议，旧拒因逐项零差异。旧代码对实际执行的搜索截取 where 的第 16 个字符之后文本，五次得到的均为字面 keyword。阶段内独立维护状态，替换校验不会改变冻结轨迹。阶段之间不能相加。

15d0537e5ab7f9d1c1049704ba7b30fed1d7464d8654f0b40f899e980126ce44

| 阶段 | 接纳 | 首拒因分布 |
| --- | --- | --- |
| original | 14 | {'evidence:unseen_or_version': 12, 'kind:comparison_is_not_use': 4, 'modification:need_exact_change_else_record_supported_adoption': 3, 'advantage:exact_target_advantage_required': 1, 'evidence:first_id_requires_bound_marker': 8, 'kind:missing_behavior_support': 12, 'evidence:need_body': 1} |
| protocol | 17 | {'evidence:ellipsis': 1, 'evidence:not_contiguous': 3, 'kind:comparison_is_not_use': 4, 'modification:need_exact_change_else_record_supported_adoption': 3, 'advantage:exact_target_advantage_required': 1, 'evidence:first_id_requires_bound_marker': 8, 'kind:missing_behavior_support': 14, 'evidence:misplaced_id': 2, 'evidence:id_text_conflict': 1, 'evidence:need_body': 1} |
| binding | 16 | {'evidence:ellipsis': 1, 'evidence:not_contiguous': 3, 'modification:need_exact_change_else_record_supported_adoption': 5, 'kind:comparison_is_not_use': 2, 'advantage:exact_target_advantage_required': 1, 'binding:need_explicit_anchor': 7, 'kind:missing_behavior_support': 15, 'evidence:misplaced_id': 2, 'evidence:id_text_conflict': 1, 'conflicting:check_subject_ChemLLMBench': 1, 'evidence:need_body': 1} |
| behavior | 15 | {'evidence:ellipsis': 1, 'evidence:not_contiguous': 3, 'modification_missing': 5, 'use_action_missing': 8, 'joint_behavior_unresolved': 1, 'binding:need_explicit_anchor': 7, 'specific_resource_missing': 4, 'no_criticism': 2, 'evidence:misplaced_id': 2, 'current_actor_required': 3, 'protocol_not_behavior': 1, 'evidence:id_text_conflict': 1, 'conflicting:check_subject_ChemLLMBench': 1, 'body_required': 1} |

上表为通过含历史去重的逐项数量。完整 replay_diff.csv 含原始提议、可见集合、修复方式和累计存量。下表仅列判定发生变化的行。

| ID | 步.项 | 行为 | original | protocol | binding | behavior |
| --- | --- | --- | --- | --- | --- | --- |
| E-05de2af97f94 | 1.1 | POSITIVE_EVALUATION | ['evidence:unseen_or_version'] | ['evidence:ellipsis'] | ['evidence:ellipsis'] | ['evidence:ellipsis'] |
| E-05de2af97f94 | 1.2 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] |
| E-1607cb20e490 | 2.2 | METHOD_EXTENSION | ['kind:comparison_is_not_use'] | ['kind:comparison_is_not_use'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification_missing'] |
| E-1607cb20e490 | 3.1 | METHOD_EXTENSION | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification_missing'] |
| E-1607cb20e490 | 3.2 | METHOD_EXTENSION | ['kind:comparison_is_not_use'] | ['kind:comparison_is_not_use'] | ['kind:comparison_is_not_use'] | ['use_action_missing'] |
| E-1607cb20e490 | 4.1 | METHOD_EXTENSION | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification_missing'] |
| E-1607cb20e490 | 4.3 | POSITIVE_EVALUATION | ['advantage:exact_target_advantage_required'] | ['advantage:exact_target_advantage_required'] | ['advantage:exact_target_advantage_required'] | ['joint_behavior_unresolved'] |
| E-1607cb20e490 | 5.1 | METHOD_EXTENSION | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification_missing'] |
| E-1607cb20e490 | 7.1 | METHOD_EXTENSION | ['kind:comparison_is_not_use'] | ['kind:comparison_is_not_use'] | ['kind:comparison_is_not_use'] | ['use_action_missing'] |
| E-1607cb20e490 | 8.1 | METHOD_EXTENSION | ['kind:comparison_is_not_use', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:comparison_is_not_use', 'blocked:read_new_evidence_or_leave_unknown'] | ['modification:need_exact_change_else_record_supported_adoption'] | ['modification_missing'] |
| E-1607cb20e490 | 8.2 | BASELINE_RETRAINING | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-e181c5877f17 | 2.1 | MODEL_REUSE | ['evidence:unseen_or_version'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['specific_resource_missing'] |
| E-e181c5877f17 | 3.1 | MODEL_REUSE | ['evidence:unseen_or_version'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['specific_resource_missing'] |
| E-e181c5877f17 | 4.1 | MODEL_REUSE | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['kind:missing_behavior_support'] | ['specific_resource_missing'] |
| E-e181c5877f17 | 5.1 | MODEL_REUSE | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['specific_resource_missing'] |
| E-cb6c87b9d202 | 1.1 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | [] | [] | [] |
| E-cb6c87b9d202 | 1.2 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | [] | [] | [] |
| E-cb6c87b9d202 | 1.3 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | [] | [] | [] |
| E-cb6c87b9d202 | 2.4 | COMPONENT_REUSE | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 2.5 | NEGATIVE_EVALUATION | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['no_criticism'] |
| E-cb6c87b9d202 | 3.1 | COMPONENT_REUSE | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 3.2 | NEGATIVE_EVALUATION | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['no_criticism'] |
| E-cb6c87b9d202 | 4.1 | COMPONENT_REUSE | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 5.1 | BASELINE_RETRAINING | ['evidence:unseen_or_version'] | ['evidence:misplaced_id'] | ['evidence:misplaced_id'] | ['evidence:misplaced_id'] |
| E-cb6c87b9d202 | 5.2 | COMPONENT_REUSE | ['evidence:unseen_or_version'] | ['evidence:misplaced_id'] | ['evidence:misplaced_id'] | ['evidence:misplaced_id'] |
| E-cb6c87b9d202 | 6.1 | COMPONENT_REUSE | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 6.2 | BASELINE_RETRAINING | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-cb6c87b9d202 | 7.1 | COMPONENT_REUSE | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 7.2 | PERFORMANCE_VALIDATION | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-cb6c87b9d202 | 8.1 | COMPONENT_REUSE | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support'] | ['use_action_missing'] |
| E-cb6c87b9d202 | 8.2 | BASELINE_RETRAINING | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-cb6c87b9d202 | 8.3 | POSITIVE_EVALUATION | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-cb6c87b9d202 | 8.4 | BENCHMARK_COMPARISON | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-1feeeaf37c0d | 1.3 | BENCHMARK_COMPARISON | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['current_actor_required'] |
| E-1feeeaf37c0d | 3.1 | BENCHMARK_COMPARISON | [] | [] | [] | ['protocol_not_behavior'] |
| E-1feeeaf37c0d | 4.1 | BENCHMARK_COMPARISON | ['evidence:first_id_requires_bound_marker'] | ['evidence:first_id_requires_bound_marker'] | ['binding:need_explicit_anchor'] | ['binding:need_explicit_anchor'] |
| E-1feeeaf37c0d | 5.1 | BENCHMARK_COMPARISON | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['kind:missing_behavior_support'] | ['current_actor_required'] |
| E-1feeeaf37c0d | 5.2 | BENCHMARK_COMPARISON | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support', 'blocked:read_new_evidence_or_leave_unknown'] | ['kind:missing_behavior_support'] | ['current_actor_required'] |
| E-1fe7c837f0d7 | 1.1 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | ['evidence:id_text_conflict'] | ['evidence:id_text_conflict'] | ['evidence:id_text_conflict'] |
| E-f81b492770dc | 2.1 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] |
| E-f81b492770dc | 2.2 | BACKGROUND_MENTION | ['evidence:unseen_or_version'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] | ['evidence:not_contiguous'] |
| E-f81b492770dc | 3.1 | BACKGROUND_MENTION | [] | [] | ['conflicting:check_subject_ChemLLMBench'] | ['conflicting:check_subject_ChemLLMBench'] |
| E-f81b492770dc | 4.1 | BACKGROUND_MENTION | ['evidence:need_body'] | ['evidence:need_body'] | ['evidence:need_body'] | ['body_required'] |

## 3. 正式结果与口径

judged 为至少一项通过，substantive 排除纯背景。strict 是旧 B 类关系，strict_works 按后续论文键去重；八份后续工作互异。extended 取严格 B 与资源复用或宽类实际使用并集，组件测试单列。mapped 为兼容 Finding 条数。重复拒绝按关系内相同类别、对象、证据集合和拒因在此前出现计；实际工具重复按执行参数计，不能识别全部同义改写。unavailable 为未执行动作数。空结果请看 unknown；empty_finish 只统计主动结束时为空的子集。墙钟为首个请求到最后响应跨度，含两阶段间隔，历史还含与旧对照交错的等待。seconds 为关系耗时之和。

| 指标 | 历史 V6 | 本轮 V6.1 |
| --- | --- | --- |
| repair_calls | 0 | 0 |
| seconds | 1607.31 | 327.92 |
| located | 8 | 8 |
| judged | 5 | 5 |
| unknown | 3 | 3 |
| substantive | 3 | 4 |
| strict | 2 | 2 |
| extended | 3 | 3 |
| facts | 14 | 10 |
| mapped | 12 | 5 |
| steps | 42 | 18 |
| with_errors | 29 | 16 |
| empty_finish | 3 | 0 |
| stop_FINISHED | 6 | 2 |
| unavailable | 10 | 8 |
| proposals | 55 | 38 |
| normalized_ids | 0 | 0 |
| repair_success | 0 | 0 |
| rejected | 41 | 28 |
| repeat_rejected | 5 | 9 |
| late_added | 0 | 0 |
| relations_with_rejection | 7 | 7 |
| repeat_calls | 0 | 0 |
| stop_NO_PROGRESS | 2 | 3 |
| strict_works | 2 | 2 |
| kinds | Counter({'BACKGROUND_MENTION': 7, 'BENCHMARK_COMPARISON': 3, 'PROTOCOL_REUSE': 2, 'METHOD_ADOPTION': 1, 'POSITIVE_EVALUATION': 1}) | Counter({'PROTOCOL_REUSE': 4, 'BACKGROUND_MENTION': 3, 'POSITIVE_EVALUATION': 1, 'METHOD_EXTENSION': 1, 'COMPONENT_TEST': 1}) |
| scopes | Counter({'unique': 8, 'joint': 6}) | Counter({'unique': 9, 'joint': 1}) |
| reasons | Counter({'evidence:unseen_or_version': 12, 'kind:missing_behavior_support': 12, 'evidence:first_id_requires_bound_marker': 8, 'kind:comparison_is_not_use': 4, 'modification:need_exact_change_else_record_supported_adoption': 3, 'advantage:exact_target_advantage_required': 1, 'evidence:need_body': 1}) | Counter({'separate_clause_or_joint': 12, 'use_action_missing': 8, 'advantage_unresolved': 3, 'inheritance_missing': 1, 'binding:need_explicit_anchor': 1, 'joint_behavior_unresolved': 1, 'target_and_exact_advantage': 1, 'comparison_object_missing': 1}) |
| requests | 42 | 18 |
| median | 5.5 | 2.0 |
| maximum | 8 | 5 |
| wall_span | 2459.14 | 193.63 |
| tokens_in | 98578 | 54097 |
| tokens_out | 111196 | 43504 |
| missing_usage | 0 | 0 |
| stop_PARTIAL | 0 | 3 |

V6.1 接纳 10 条中，按关系、类型与锚点合并得到 8 条。第 6 条的两个锚点因 object 有值与空值重复。没有在线定点修复或 ID 自动恢复，不能把本轮无 ID 错误解释为恢复器的效果。在线冲突拒绝为零，离线重放检出一次。正式组 3 条仅未知，均为 NO_PROGRESS。新旧均无第 5 步以后新增事实，不能由八例推断应截短调查。

## 4. 逐关系总览

| ID | 组 | 请求 | 停止 | 各步新增 | 提议 | 拒绝 | 事实类型 | 严格案例 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E-05de2af97f94 | V6 | 1 | FINISHED | [0] | 2 | 2 | [] | 0 |
| E-05de2af97f94 | V6.1 | 1 | FINISHED | [1] | 1 | 0 | ['POSITIVE_EVALUATION'] | 1 |
| E-1607cb20e490 | V6 | 8 | FINISHED | [0, 2, 0, 1, 0, 0, 0, 0] | 12 | 9 | ['METHOD_ADOPTION', 'BACKGROUND_MENTION', 'BENCHMARK_COMPARISON'] | 1 |
| E-1607cb20e490 | V6.1 | 5 | PARTIAL | [1, 1, 0, 0, 0] | 16 | 14 | ['METHOD_EXTENSION', 'BACKGROUND_MENTION'] | 1 |
| E-3dd00f7ba352 | V6 | 8 | FINISHED | [0, 2, 0, 0, 0, 0, 0, 0] | 2 | 0 | ['POSITIVE_EVALUATION', 'BACKGROUND_MENTION'] | 1 |
| E-3dd00f7ba352 | V6.1 | 1 | PARTIAL | [1] | 2 | 1 | ['BACKGROUND_MENTION'] | 0 |
| E-e181c5877f17 | V6 | 5 | FINISHED | [0, 0, 0, 0, 0] | 4 | 4 | [] | 0 |
| E-e181c5877f17 | V6.1 | 3 | NO_PROGRESS | [0, 0, 0] | 3 | 3 | [] | 0 |
| E-cb6c87b9d202 | V6 | 8 | FINISHED | [0, 3, 0, 0, 0, 0, 0, 0] | 21 | 18 | ['BACKGROUND_MENTION', 'BACKGROUND_MENTION', 'BACKGROUND_MENTION'] | 0 |
| E-cb6c87b9d202 | V6.1 | 2 | PARTIAL | [2, 0] | 7 | 5 | ['COMPONENT_TEST', 'BACKGROUND_MENTION'] | 0 |
| E-1feeeaf37c0d | V6 | 5 | NO_PROGRESS | [3, 0, 1, 0, 0] | 8 | 4 | ['PROTOCOL_REUSE', 'PROTOCOL_REUSE', 'BENCHMARK_COMPARISON', 'BENCHMARK_COMPARISON'] | 0 |
| E-1feeeaf37c0d | V6.1 | 2 | FINISHED | [2, 2] | 6 | 2 | ['PROTOCOL_REUSE', 'PROTOCOL_REUSE', 'PROTOCOL_REUSE', 'PROTOCOL_REUSE'] | 0 |
| E-1fe7c837f0d7 | V6 | 1 | FINISHED | [0] | 1 | 1 | [] | 0 |
| E-1fe7c837f0d7 | V6.1 | 2 | NO_PROGRESS | [0, 0] | 2 | 2 | [] | 0 |
| E-f81b492770dc | V6 | 6 | NO_PROGRESS | [0, 0, 1, 1, 0, 0] | 5 | 3 | ['BACKGROUND_MENTION', 'BACKGROUND_MENTION'] | 0 |
| E-f81b492770dc | V6.1 | 2 | NO_PROGRESS | [0, 0] | 1 | 1 | [] | 0 |

## 5. 逐样本证据和行动

表中为模型简短调查问题、提议、系统反馈和事实净变化；不包含内部推理。主体及限定范围见模型陈述和原文，未单列的对象不补造。

### 1 · E-05de2af97f94 · Bioinformatics and biomedical informatics with ChatGPT: Year one review

目标：Developing ChemDFM as a large language foundation model for chemistry。PDF `afa95ea20669e655240277c11eadb40f8814a22f7b65057de27082d71453545c`，输入 `82eec06be4721729a9774029f6f140bf42353264eb947f59973b57f728451412`。

第 7 页 “exceled in a range of chemical tasks” 限定于化学任务。旧组填长引文未能绑定；新组直接用 S1，接纳评价。没有发生省略号自动重绑。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6.1 | 新增或改类 | POSITIVE_EVALUATION | 7 | unique | 未单列 | The citing review states that ChemDFM "exceled in a range of chemical tasks, particularly in molecular property prediction and reaction prediction, outperforming models like GPT-4 with in-context learning." | ChemDFM [70], pre-trained on LLaMa-13B with a chemically rich corpus and further enhanced through instruction tuning, exceled in a range of chemical tasks, particularly in molecular property prediction and reaction prediction, outperforming models like GPT-4 with in-context learning. | F-2847636f9508 | True |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | finish | — |  | POSITIVE_EVALUATION ['ChemDFM [70] ... exceled in a range of chemical tasks, particul → evidence:unseen_or_version / BACKGROUND_MENTION ['ChemDFM [70], pre-trained on LLaMa-13B with a chemically rich c → evidence:unseen_or_version | evidence:unseen_or_version; evidence:unseen_or_version | 0→0 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | finish | — |  | POSITIVE_EVALUATION ['S1'] → 接纳 |  | 0→1 | FACT | [] |

### 2 · E-1607cb20e490 · F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `7870e2b1406a8ead1908e4dee84f67de75a9801dc6e04838917d253cf6dbe1f2`，输入 `4e98da2f73bc8861b6051d6900c95fbcadd985ab7e0ecabd28d092d25df76ccb`。

第 5 页架构遵循前作，修改仅限最后输出层。采用改为扩展，有具体原句；第 2 页联合背景保留。旧比较未复现，最后一次比较缺绑定，另有多次动作依据被拒。实际补读预训练章节、指标章节和第 7 页，第 3–5 步未新增主张。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6 | 旧有未复现 | METHOD_ADOPTION | 5 | unique | F5-TTS model architecture configuration | F5R-TTS states its model architecture was built mainly following the configuration described in the F5-TTS paper, describing F5-TTS as a novel flow-matching based TTS model with zero-shot ability. | Our model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer. | F-2dbd59491d23 | True |
| V6 | 同锚点同类 | BACKGROUND_MENTION | 2 | joint | 未单列 | F5-TTS is cited in a grouped marker [5, 6, 7] as one of the non-autoregressive TTS model architectures in the introduction's overview of recent text-to-speech advancements. | o-shot voice cloning capabilities.These developments span both autoregressive (AR) [1, 2, 3, 4] and non-autoregressive (NAR) [5, 6, 7] model architectures. | F-1df19be83703 | False |
| V6 | 旧有未复现 | BENCHMARK_COMPARISON | 5 | unique | 未单列 | F5R-TTS compares the performance of vanilla F5-TTS and output-probabilized F5-TTS against its proposed GRPO-enhanced method in order to demonstrate the effectiveness of GRPO in improving TTS models. | To demonstrate the effectiveness of GRPO in improving TTS models, we compared the performance of vanilla F5-TTS, outputprobabilized F5-TTS, and the proposed method. | F-4a49555515a4 | False |
| V6.1 | 新增或改类 | METHOD_EXTENSION | 5 | unique | 未单列 | The citing model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer. | Our model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer. | F-3b7331d8ef26 | True |
| V6.1 | 同锚点同类 | BACKGROUND_MENTION | 2 | joint | 未单列 | The citing paper includes F5-TTS in a grouped citation [5, 6, 7] as an example of non-autoregressive TTS architectures. | o-shot voice cloning capabilities.These developments span both autoregressive (AR) [1, 2, 3, 4] and non-autoregressive (NAR) [5, 6, 7] model architectures. | F-1df19be83703 | False |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_page:2 | ['read_page', '2'] |  |  |  | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read search_document:keyword | ['search_document', 'keyword'] | F5-TTS | METHOD_ADOPTION ['S1', 'S4'] → 接纳 / METHOD_EXTENSION ['S2', 'S1'] → kind:comparison_is_not_use / BACKGROUND_MENTION ['S3'] → 接纳 | kind:comparison_is_not_use | 0→2 | NEW_EVIDENCE | 旧版无此字段 |
| 3 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read anchor:7 | ['anchor', '7'] | Find all other citation contexts of F5-TTS ([7]) in the paper, such as baseline comparisons, training data, or pretrained model reuse. | METHOD_EXTENSION ['S1'] → modification:need_exact_change_else_record_supported_adoption / METHOD_EXTENSION ['S2'] → kind:comparison_is_not_use | modification:need_exact_change_else_record_supported_adoption; kind:comparison_is_not_use | 2→2 | NEW_EVIDENCE | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S6,S7,S8,S9,S10,S11,S12 | read anchor:3 | ['anchor', '3'] | Show the remaining F5-TTS citation context to check for additional uses, comparisons, or evaluations. | METHOD_EXTENSION ['S1', 'S2'] → modification:need_exact_change_else_record_supported_adoption / BENCHMARK_COMPARISON ['S12'] → 接纳 / POSITIVE_EVALUATION ['S3'] → advantage:exact_target_advantage_required | modification:need_exact_change_else_record_supported_adoption; advantage:exact_target_advantage_required | 2→3 | NEW_EVIDENCE | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S7,S8,S9,S10,S11,S12,S13 | read read_section:3.2.2 Metrics Analysis | ['read_section', '3.2.2 Metrics Analysis'] | What quantitative results compare the proposed GRPO method against vanilla and output-probabilized F5-TTS, and what exact advantage wording is given? | METHOD_EXTENSION ['S13', 'S2', 'S1'] → modification:need_exact_change_else_record_supported_adoption | modification:need_exact_change_else_record_supported_adoption | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 6 | S1,S2,S3,S4,S14,S15,S16,S17,S18,S19,S20 | read read_section:2.2 Output Probabilization and Pretraining | ['read_section', '2.2 Output Probabilization and Pretraining'] | What exact modification is applied to the last output layer relative to the F5-TTS architecture, and how is the flow-matching model derived from F5-TTS reformulated? |  |  | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 7 | S1,S2,S3,S4,S21,S22,S23,S24,S25,S26,S27 | read read_context:S12 | ['read_context', 'S12'] |  | METHOD_EXTENSION ['S2', 'S21'] → kind:comparison_is_not_use | kind:comparison_is_not_use | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 8 | S1,S2,S3,S4,S28,S29,S30,S31,S32,S33,S34 | finish | — | One anchor remains unread and result pages were not reviewed, so any further F5-TTS mentions there are unverified. | METHOD_EXTENSION ['S2', 'S1'] → kind:comparison_is_not_use;blocked:read_new_evidence_or_leave_unknown / BASELINE_RETRAINING ['S28', 'S29'] → evidence:first_id_requires_bound_marker | kind:comparison_is_not_use; blocked:read_new_evidence_or_leave_unknown; evidence:first_id_requires_bound_marker | 3→3 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_section:2.2 | — | How does the citing paper reformulate the F5-TTS flow-matching model, and what exact components are retained or modified? | METHOD_ADOPTION ['S4'] → inheritance_missing / METHOD_EXTENSION ['S1'] → 接纳 / METHOD_EXTENSION ['S2'] → use_action_missing / BACKGROUND_MENTION ['S3'] → separate_clause_or_joint | inheritance_missing; use_action_missing; separate_clause_or_joint; next:need_question_and_listed_path | 0→1 | FACT | ['inheritance_missing', 'use_action_missing', 'separate_clause_or_joint', 'next:need_question_and_listed_path'] |
| 2 | S4,S2,S3,S1 | read read_section:2.2 Output Probabilization and Pretraining | ['read_section', '2.2 Output Probabilization and Pretraining'] | What exact probabilistic reformulation and pretraining procedure does the citing paper derive from F5-TTS, and does it modify only the output layer? | METHOD_EXTENSION ['S2'] → use_action_missing / ACTUAL_USE ['S2'] → use_action_missing / BACKGROUND_MENTION ['S3'] → 接纳 / POSITIVE_EVALUATION ['S4'] → advantage_unresolved | use_action_missing; use_action_missing; advantage_unresolved | 1→2 | FACT | ['use_action_missing', 'separate_clause_or_joint', 'next:need_question_and_listed_path', 'use_action_missing', 'use_action_missing', 'advantage_unresolved'] |
| 3 | S3,S2,S4,S5,S6,S7,S8,S9,S10,S11,S1 | read read_section:3.2.2 Metrics Analysis | ['read_section', '3.2.2 Metrics Analysis'] | Does the citing paper report any performance comparison or evaluation involving F5-TTS in its metrics analysis? | METHOD_EXTENSION ['S2'] → use_action_missing / METHOD_EXTENSION ['S2', 'S5'] → use_action_missing / POSITIVE_EVALUATION ['S4'] → advantage_unresolved | use_action_missing; use_action_missing; advantage_unresolved | 2→2 | TEXT | ['use_action_missing', 'advantage_unresolved', 'use_action_missing', 'use_action_missing', 'advantage_unresolved', 'Does the citing paper report any performance comparison or evaluation involving F5-TTS in its metrics analysis?'] |
| 4 | S2,S5,S4,S12,S13,S14,S15,S16,S17,S18,S1,S3 | read read_page:7 | ['read_page', '7'] | Does the citing paper evaluate or compare F5-TTS in Table 1 or its metrics analysis? | METHOD_ADOPTION ['S2'] → use_action_missing / METHOD_EXTENSION ['S2', 'S5'] → use_action_missing / POSITIVE_EVALUATION ['S4'] → advantage_unresolved | use_action_missing; use_action_missing; advantage_unresolved | 2→2 | TEXT | ['advantage_unresolved', 'Does the citing paper report any performance comparison or evaluation involving F5-TTS in its metrics analysis?', 'use_action_missing', 'use_action_missing', 'advantage_unresolved', 'Does the citing paper evaluate |
| 5 | S2,S5,S4,S19,S20,S21,S22,S23,S24,S25,S1,S3 | finish | — |  | METHOD_EXTENSION ['S2', 'S5'] → use_action_missing / BENCHMARK_COMPARISON ['S19', 'S20', 'S21', 'S22', 'S23'] → binding:need_explicit_anchor | use_action_missing; binding:need_explicit_anchor | 2→2 | NONE | ['use_action_missing', 'use_action_missing', 'advantage_unresolved', 'Does the citing paper evaluate or compare F5-TTS in Table 1 or its metrics analysis?', 'use_action_missing', 'binding:need_explicit_anchor'] |

### 3 · E-3dd00f7ba352 · FlowSE: Efficient and High-Quality Speech Enhancement via Flow Matching

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `23965e035b83d26dc9404c69ed129082d5279ecc12233d874991374c9911a8da`，输入 `e77d89dccd9a1d2e38e481778dea05c787e701fb9515ead935420ad53115e257`。

第 2 页 improving performance and efficiency 旧组记为正面评价，新组仅作背景。指向第 1 页集合的肯定被拒绝合理，但并未另提第 2 页具体优势。丢失了原来的评价粒度。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6 | 旧有未复现 | POSITIVE_EVALUATION | 2 | unique | 未单列 | FlowSE states that F5-TTS further optimizes the flow matching generation process by incorporating a text encoder to refine text representations and an inference-time sway sampling strategy, improving performance and efficiency. | F5-TTS [12] further optimizes the process by incorporating a text encoder to refine the text representations and inferencetime sway sampling strategy, improving performance and efficiency. | F-2b442a1097b9 | True |
| V6 | 旧有未复现 | BACKGROUND_MENTION | 1 | joint | 未单列 | F5-TTS is cited jointly with [10, 11] in the introduction as an example of flow matching powering state-of-the-art results in speech synthesis. | Flow matching has powered state-ofthe-art results in speech synthesis [10, 11, 12], speech enhancement [13, 14], and sound separation [15], demonstrating its ability to combine high fidelity with fast sampling. | F-dc7e858bae23 | False |
| V6.1 | 新增或改类 | BACKGROUND_MENTION | 2 | unique | 未单列 | The citing paper states that F5-TTS incorporates a text encoder and an inference-time sway sampling strategy, improving performance and efficiency. | F5-TTS [12] further optimizes the process by incorporating a text encoder to refine the text representations and inferencetime sway sampling strategy, improving performance and efficiency. | F-16d708ec54cb | False |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2 | read read_page:2 | ['read_page', '2'] | Inspect the full context surrounding the F5-TTS citation and determine whether FlowSE merely describes F5-TTS or also adopts, extends, evaluates, or compares against it. |  |  | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8,S9 | read search_document:keyword | ['search_document', 'keyword'] | F5 | POSITIVE_EVALUATION ['S2'] → 接纳 / BACKGROUND_MENTION ['S1'] → 接纳 |  | 0→2 | NEW_EVIDENCE | 旧版无此字段 |
| 3 | S1,S2,S3,S4,S5,S6,S7,S8,S9 | read read_section:3.3.2. Flow Matching with Latent Diffusion Transformers | ['read_section', '3.3.2. Flow Matching with Latent Diffusion Transformers'] |  |  |  | 2→2 | NEW_EVIDENCE | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S10,S11,S12,S13,S14,S15,S16 | read read_page:4 | ['read_page', '4'] | Does F5-TTS (ref [12]) appear as a baseline, comparison system, or reused component in the baselines (4.3) or experimental results (4.4)? |  |  | 2→2 | NEW_EVIDENCE | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S17,S18,S19,S20,S21,S22,S23 | read search_document:keyword | — | F5-TTS |  | next.where:choose_unused_option | 2→2 | NO_PROGRESS | 旧版无此字段 |
| 6 | S1,S2,S3,S4,S17,S18,S19,S20,S21,S22,S23 | read read_page:3 | ['read_page', '3'] |  |  |  | 2→2 | NEW_EVIDENCE | 旧版无此字段 |
| 7 | S1,S2,S3,S4,S24,S25,S26,S27,S28,S29,S30 | read search_document:keyword | — | F5 |  | next.where:choose_unused_option | 2→2 | NO_PROGRESS | 旧版无此字段 |
| 8 | S1,S2,S3,S4,S24,S25,S26,S27,S28,S29,S30 | finish | — | Remaining uncertainty: F5-TTS may additionally appear as a baseline or comparison in Section 4.3 (Baselines) or in the Conclusion, which were not visible; the text-input dropout in FlowSE training (S30) may be inspired by F5-TTS/E2-TTS but no citation is attached to that sentence. Visible evidence is fully covered by the saved facts: the joint grouped mention in S1 and the specific text-encoder/sway-sampling description in S2. |  |  | 2→2 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2 | finish | — |  | POSITIVE_EVALUATION ['S1'] → joint_behavior_unresolved / BACKGROUND_MENTION ['S2'] → 接纳 | joint_behavior_unresolved | 0→1 | FACT | ['joint_behavior_unresolved'] |

### 4 · E-e181c5877f17 · Listening Between the Frames: Bridging Temporal Gaps in Large Audio-Language Models

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `8a18fb0e9533649182286c57c07211b7453046c9a6a1f3b8a678f53172e85802`，输入 `523152f60d23d51606732af3719edd38cc2bf74c03bd5f2ca37a323e2e0b4949`。

第 5 页 We utilize ... to synthesize speech 是低承诺用途。模型三次提出实际使用，都卡在联合标记；有独立锚点但未切换。一次补读后两次把搜索工具名填成 op，未执行。不能推断官方权重。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | read read_page:5 | ['read_page', '5'] |  |  |  | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8 | read search_document:keyword | ['search_document', 'keyword'] | F5-TTS | MODEL_REUSE ['We utilize F5-TTS (Chen et al. 2024) to synthesize speech from → evidence:unseen_or_version | evidence:unseen_or_version | 0→0 | NO_PROGRESS | 旧版无此字段 |
| 3 | S1,S2,S3,S4,S5,S6,S7,S8 | read read_context:S1 | ['read_context', 'S1'] | What surrounding context clarifies how F5-TTS and CNN/DailyMail summarization are used? | MODEL_REUSE ['We utilize F5-TTS (Chen et al. 2024) to synthesize speech from → evidence:unseen_or_version | evidence:unseen_or_version | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S9,S10,S11,S12,S13,S14,S15 | read anchor:2 | ['anchor', '2'] | Are there any other mentions of F5-TTS (Chen et al. 2024), e.g., baselines, comparisons, or additional usage details? | MODEL_REUSE ['S9', 'S1'] → evidence:first_id_requires_bound_marker | evidence:first_id_requires_bound_marker | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S10,S11,S12,S13,S14,S15,S16 | finish | — | Remaining uncertainty: the passage does not state whether F5-TTS is used via its released pretrained model or retrained, so the MODEL_REUSE classification (versus COMPONENT_REUSE or METHOD_ADOPTION) is approximate; no evaluation, extension, or comparison of F5-TTS appears in the visible text. | MODEL_REUSE ['S16'] → kind:missing_behavior_support | kind:missing_behavior_support | 0→0 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | read read_context:S1 | ['read_context', 'S-5f9dcba0325d'] | What role does F5-TTS play in the summarization-to-speech setup, and is it used as the main TTS component or as a baseline? | ACTUAL_USE ['S1'] → separate_clause_or_joint | separate_clause_or_joint | 0→0 | TEXT | ['separate_clause_or_joint', 'What role does F5-TTS play in the summarization-to-speech setup, and is it used as the main TTS component or as a baseline?'] |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8 | search_document search_document | — | Does the citing paper describe F5-TTS as its primary TTS component or as a baseline, and are there other mentions of F5-TTS? | ACTUAL_USE ['S1'] → separate_clause_or_joint | separate_clause_or_joint; next:1 validation error for Action op Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc | 0→0 | NONE | ['separate_clause_or_joint', 'What role does F5-TTS play in the summarization-to-speech setup, and is it used as the main TTS component or as a baseline?', 'separate_clause_or_joint', "next:1 validation error for Action\nop\n Input should |
| 3 | S1,S2,S3,S4,S5,S6,S7,S8 | search_document search_document | — | Are there other mentions of F5-TTS that indicate whether it is the primary TTS component or a baseline? | ACTUAL_USE ['S1'] → separate_clause_or_joint | separate_clause_or_joint; next:1 validation error for Action op Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc | 0→0 | NONE | ['separate_clause_or_joint', "next:1 validation error for Action\nop\n Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc", 'Does the citing paper describe F5-TTS as its primary TTS component or as a base |

### 5 · E-cb6c87b9d202 · ZipVoice: Fast and High-Quality Zero-Shot Text-to-Speech with Flow Matching

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `d288761dc6f5fb090f5300d5c7956082a2c68495671d724cce2f416ebc80c9af`，输入 `4db61801678108380fcefb70a9e043ea1eeb94bc79a1690404cb9dabf8f77554`。

第 6 页 We also tested ... 支持组件测试，不证明最终采用。第 3 页背景保留，原有成组背景部分未保留。第 5 页重训与限定比较锚点在候选池中，但实际只补读第 6 页，未看到该组关键句，未形成对应重训提议。评价及比较提议另因优势、对象不足被拒。组件测试进入事实表而非兼容视图。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6 | 同锚点同类 | BACKGROUND_MENTION | 3 | unique | 未单列 | ZipVoice's alignment section describes that F5-TTS incorporates a ConvNeXt module to refine the padded text condition. | F5-TTS addresses this by incorporating a ConvNeXt [26] module to refine the padded text condition. | F-138bbba459e0 | False |
| V6 | 旧有未复现 | BACKGROUND_MENTION | 1 | joint | 未单列 | F5-TTS ([4]) is listed with other TTS models as having adopted flow matching, which is credited with reduced sampling steps compared to previous diffusion-based models. | Recently, flow-matching [12], a variant of diffusion models, has been widely adopted in TTS [2]–[4], [13], [14] due to its reduced sampling steps compared to previous diffusionbased models. | F-0fe75d439d73 | False |
| V6 | 旧有未复现 | BACKGROUND_MENTION | 3 | joint | 未单列 | ZipVoice states that F5-TTS, together with [3], omits a dedicated text encoder by feeding text embeddings directly into the vector field estimator, and contrasts this with its own finding that a well-designed text encoder improves speech intelligibility. | Although some recent flow-matching models [3], [4] omit dedicated text encoders by feeding text embeddings directly into the vector field estimator, we find that a well-designed text encoder can improve speech intelligibility. | F-ba2610077f07 | False |
| V6.1 | 新增或改类 | COMPONENT_TEST | 6 | unique | 未单列 | ZipVoice tested the ConvNeXt-based text condition refinement method proposed by F5-TTS. | We also tested the ConvNext-based text condition refinement method proposed in [4]. | — | False |
| V6.1 | 同锚点同类 | BACKGROUND_MENTION | 3 | unique | 未单列 | ZipVoice notes that F5-TTS incorporates a ConvNeXt module to refine the padded text condition. | F5-TTS addresses this by incorporating a ConvNeXt [26] module to refine the padded text condition. | F-138bbba459e0 | False |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_section:C. Ablation Experiments on the ZipVoice Structure | ['read_section', 'C. Ablation Experiments on the ZipVoice Structure'] | What was the result of testing the ConvNeXt-based text condition refinement method from F5-TTS [4] in ZipVoice's ablation, and is F5-TTS used elsewhere in this section? | BACKGROUND_MENTION ['F5-TTS addresses this by incorporating a ConvNeXt [26] module t → evidence:unseen_or_version / BACKGROUND_MENTION ['Although some recent flow-matching models [3], [4] omit dedicat → evidence:unseen_or_version / BACKGROUND_MENTION ['Recently, flow-matching [12], a variant of diffusion models, ha → evidence:unseen_or_version | evidence:unseen_or_version; evidence:unseen_or_version; evidence:unseen_or_version | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read read_section:C. Ablation Experiments on the ZipVoice Structure | — | Does the 'w/ ConvNext' row replace the average upsampling strategy or add to the full ZipVoice model, and are there any other statements evaluating F5-TTS's ConvNeXt refinement? | BACKGROUND_MENTION ['S4'] → 接纳 / BACKGROUND_MENTION ['S2'] → 接纳 / BACKGROUND_MENTION ['S3'] → 接纳 / COMPONENT_REUSE ['S1'] → kind:missing_behavior_support / NEGATIVE_EVALUATION ['S1', 'S6', 'S7', 'S8', 'S9'] → kind:missing_behavior_support | kind:missing_behavior_support; kind:missing_behavior_support; next.where:choose_unused_option | 0→3 | NEW_EVIDENCE | 旧版无此字段 |
| 3 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read read_section:C. Ablation Experiments on the ZipVoice Structure | — | What exactly is the '+ w/ ConvNext' configuration in Table IV (is it combined with 'w/o average upsample'?), and how does the text describe the ConvNeXt method from [4] relative to average upsampling? | COMPONENT_REUSE ['S1'] → kind:missing_behavior_support / NEGATIVE_EVALUATION ['S1', 'S6', 'S8', 'S9'] → kind:missing_behavior_support | kind:missing_behavior_support; kind:missing_behavior_support; next.where:choose_unused_option | 3→3 | NO_PROGRESS | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read read_page:6 | ['read_page', '6'] | Clarify the Table IV layout: is the '+ w/ ConvNext' row applied on top of 'w/o text encoder' or to the full ZipVoice model, and what does the surrounding text conclude about that configuration's result? | COMPONENT_REUSE ['S1'] → kind:missing_behavior_support;blocked:read_new_evidence_or_leave_unknown | kind:missing_behavior_support; blocked:read_new_evidence_or_leave_unknown | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S12,S13,S14,S15,S16,S17,S18 | read read_page:6 | — | What was the outcome of the ablation that tested F5-TTS's ConvNeXt text condition refinement, and what are F5-TTS (32 NFE)'s SIM-o/WER/UTMOS numbers in Table III? | BASELINE_RETRAINING ['87M 0.462 6.37 3.68 F5-TTS (32 NFE)‡ [S18]', '‡ trained by us w → evidence:unseen_or_version / COMPONENT_REUSE ['We also tested the ConvNext-based text condition refinement met → evidence:unseen_or_version | evidence:unseen_or_version; evidence:unseen_or_version; next.where:choose_unused_option | 3→3 | NO_PROGRESS | 旧版无此字段 |
| 6 | S1,S2,S3,S4,S12,S13,S14,S15,S16,S17,S18 | read read_context:S1 | ['read_context', 'S1'] | What were the ablation results for the ConvNeXt-based text condition refinement method from F5-TTS ([4]) — did it improve or degrade ZipVoice's WER/SIM metrics? | COMPONENT_REUSE ['S1'] → kind:missing_behavior_support;blocked:read_new_evidence_or_leave_unknown / BASELINE_RETRAINING ['S12', 'S13', 'S18'] → evidence:first_id_requires_bound_marker | kind:missing_behavior_support; blocked:read_new_evidence_or_leave_unknown; evidence:first_id_requires_bound_marker | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 7 | S1,S2,S3,S4,S18,S19,S20,S21,S22,S23,S24 | read read_section:B. Comparison with Baseline Models on Small-Scale Datasets | ['read_section', 'B. Comparison with Baseline Models on Small-Scale Datasets'] | How is F5-TTS ([4]) described and compared as a baseline in the small-scale dataset comparison, and is the table row bound to citation [4]? | COMPONENT_REUSE ['S1', 'S19'] → kind:missing_behavior_support / PERFORMANCE_VALIDATION ['S19', 'S22'] → evidence:first_id_requires_bound_marker | kind:missing_behavior_support; evidence:first_id_requires_bound_marker | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 8 | S1,S2,S3,S4,S25,S26,S27,S28,S29,S30,S31 | finish | — | The ablation outcome for F5-TTS's ConvNeXt text-condition refinement and the Table III numbers are not visible, so whether that component helped or hurt ZipVoice remains uncertain; unread anchors on page 7 were not examined. | COMPONENT_REUSE ['S1'] → kind:missing_behavior_support;blocked:read_new_evidence_or_leave_unknown / BASELINE_RETRAINING ['S28'] → evidence:first_id_requires_bound_marker / POSITIVE_EVALUATION ['S30', 'S26'] → evidence:first_id_requires_bound_marker / BENCHMARK_COMPARISON ['S26', 'S25'] → evidence:first_id_requires_bound_marker | kind:missing_behavior_support; blocked:read_new_evidence_or_leave_unknown; evidence:first_id_requires_bound_marker; evidence:first_id_requires_bound_marker; evidence:first_id_requires_bound_marker | 3→3 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_context:S1 | ['read_context', 'S-256d5feb2b6a'] | What result did ZipVoice obtain from testing the ConvNeXt-based text condition refinement method proposed by F5-TTS? | COMPONENT_TEST ['S1'] → 接纳 / NEGATIVE_EVALUATION ['S3'] → separate_clause_or_joint / BACKGROUND_MENTION ['S4'] → 接纳 | separate_clause_or_joint | 0→2 | FACT | ['separate_clause_or_joint'] |
| 2 | S3,S5,S6,S7,S8,S9,S10,S11,S1,S2,S4 | finish | — |  | BACKGROUND_MENTION ['S3'] → separate_clause_or_joint / BACKGROUND_MENTION ['S2'] → separate_clause_or_joint / POSITIVE_EVALUATION ['S1', 'S5'] → target_and_exact_advantage / BENCHMARK_COMPARISON ['S1', 'S5'] → comparison_object_missing | separate_clause_or_joint; separate_clause_or_joint; target_and_exact_advantage; comparison_object_missing | 2→2 | NONE | ['separate_clause_or_joint', 'separate_clause_or_joint', 'separate_clause_or_joint', 'target_and_exact_advantage', 'comparison_object_missing'] |

### 6 · E-1feeeaf37c0d · Continuous Audio Language Models

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `230addc5416fb26992f693bb5e4defe14847b7f88905d97d67245ad1cf1eb49c`，输入 `7a90399c61efd3416834e4345b45eb0ecd56f8cbef63cf616c99eccb32a7097b`。

第 9、20 页协议复用均保留，注意第 20 页音频预处理差异。旧第 9 页的同协议句不足以独立证明比较；新组未再升格。第 20 页确有比较线索，但联合标记导致比较丢失。四项实为两处协议，需归一对象后去重。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6 | 同锚点同类 | PROTOCOL_REUSE | 9 | unique | LibriSpeech test-clean TTS evaluation protocol | The citing paper evaluates text-to-speech on the LibriSpeech test-clean set using the same evaluation protocol as F5-TTS. | Results: We evaluate on the Librispeech test-clean set using the same protocol as F5-TTS (Chen et al., 2025). | — | False |
| V6 | 同锚点同类 | PROTOCOL_REUSE | 20 | unique | Pocket TTS evaluation protocol | For Pocket TTS (Appendix G), the authors evaluate on LibriSpeech test-clean following the same protocol as F5-TTS, with the sole stated difference that audio inputs were cleaned with Adobe Enhance Speech to obtain 24kHz high-quality audio. | We evaluate Pocket TTS on the Librispeech test-clean set following the same protocol as F5-TTS (Chen et al., 2025), with the difference that we cleaned the audio input using Adobe Enhance Speech1 to obtain 24kHz high-quality audio. | — | False |
| V6 | 旧有未复现 | BENCHMARK_COMPARISON | 20 | joint | 未单列 | In Appendix G (Pocket TTS), F5-TTS is jointly listed with DSM, Chatterbox Turbo and Kokoro TTS as baselines that the authors compare Pocket TTS against. | We compare against three baselines: F5-TTS (Chen et al., 2025), DSM (Zeghidour et al., 2025), Chatterbox Turbo3 and Kokoro TTS4. | F-47d0685a0280 | False |
| V6 | 旧有未复现 | BENCHMARK_COMPARISON | 9 | unique | Section 5.2 TTS comparison table (LibriSpeech test-clean) | In the Section 5.2 TTS comparison table on LibriSpeech test-clean, F5-TTS (NFE=32) with 336M parameters is reported as a baseline with WER 2.42, speaker similarity 0.66, acoustic quality 54.7 ± 2.8, and human ELO 2032 ± 18. | Results: We evaluate on the Librispeech test-clean set using the same protocol as F5-TTS (Chen et al., 2025). | F-bfb0d580f8a9 | False |
| V6.1 | 同锚点同类 | PROTOCOL_REUSE | 9 | unique | Librispeech test-clean | The citing paper evaluates on the Librispeech test-clean set using the same protocol as F5-TTS. | Results: We evaluate on the Librispeech test-clean set using the same protocol as F5-TTS (Chen et al., 2025). | — | False |
| V6.1 | 同锚点同类 | PROTOCOL_REUSE | 20 | unique | Pocket TTS | For Pocket TTS, the citing paper follows the same F5-TTS protocol on Librispeech test-clean, except it cleans the audio input with Adobe Enhance Speech to obtain 24kHz high-quality audio. | We evaluate Pocket TTS on the Librispeech test-clean set following the same protocol as F5-TTS (Chen et al., 2025), with the difference that we cleaned the audio input using Adobe Enhance Speech1 to obtain 24kHz high-quality audio. | — | False |
| V6.1 | 同锚点同类 | PROTOCOL_REUSE | 9 | unique | 未单列 | The citing paper evaluates on the Librispeech test-clean set using the same protocol as F5-TTS. | Results: We evaluate on the Librispeech test-clean set using the same protocol as F5-TTS (Chen et al., 2025). | — | False |
| V6.1 | 同锚点同类 | PROTOCOL_REUSE | 20 | unique | 未单列 | For Pocket TTS, the citing paper follows the same F5-TTS protocol on Librispeech test-clean, except it cleans the audio input with Adobe Enhance Speech to obtain 24kHz high-quality audio. | We evaluate Pocket TTS on the Librispeech test-clean set following the same protocol as F5-TTS (Chen et al., 2025), with the difference that we cleaned the audio input using Adobe Enhance Speech1 to obtain 24kHz high-quality audio. | — | False |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_page:9 | ['read_page', '9'] | What are the column headers of the TTS table listing F5-TTS (which metrics are 2.42, 0.66, 54.7, 2032), does the text state whether F5-TTS numbers were reproduced or taken from the original paper, and are there any further F5-TTS mentions on this page? | PROTOCOL_REUSE ['S1'] → 接纳 / PROTOCOL_REUSE ['S2'] → 接纳 / BENCHMARK_COMPARISON ['S3'] → kind:missing_behavior_support / BENCHMARK_COMPARISON ['S4'] → 接纳 | kind:missing_behavior_support | 0→3 | NEW_EVIDENCE | 旧版无此字段 |
| 2 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10,S11 | read read_context:S3 | ['read_context', 'S3'] |  |  |  | 3→3 | NEW_EVIDENCE | 旧版无此字段 |
| 3 | S1,S2,S3,S4,S12,S13,S14,S15,S16,S17,S18 | read search_document:keyword | ['search_document', 'keyword'] | F5 | BENCHMARK_COMPARISON ['S1', 'S3', 'S13', 'S14', 'S15', 'S17', 'S18'] → 接纳 |  | 3→4 | NEW_EVIDENCE | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S12,S13,S14,S15,S16,S17,S18 | read search_document:keyword | — | F5 | BENCHMARK_COMPARISON ['S17', 'S15'] → evidence:first_id_requires_bound_marker | evidence:first_id_requires_bound_marker; next.where:choose_unused_option | 4→4 | NO_PROGRESS | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S12,S13,S14,S15,S16,S17,S18 | read search_document:keyword | — | F5-TTS | BENCHMARK_COMPARISON ['S3', 'S16', 'S17'] → kind:missing_behavior_support / BENCHMARK_COMPARISON ['S3', 'S16', 'S17'] → kind:missing_behavior_support;blocked:read_new_evidence_or_leave_unknown | kind:missing_behavior_support; kind:missing_behavior_support; blocked:read_new_evidence_or_leave_unknown; next.where:choose_unused_option | 4→4 | NO_PROGRESS | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2,S3,S4 | read read_section:G POCKET TTS | — |  | PROTOCOL_REUSE ['S1'] → 接纳 / PROTOCOL_REUSE ['S2'] → 接纳 / BENCHMARK_COMPARISON ['S3'] → separate_clause_or_joint / BENCHMARK_COMPARISON ['S4'] → separate_clause_or_joint | separate_clause_or_joint; separate_clause_or_joint; next:need_question_and_listed_path | 0→2 | FACT | ['separate_clause_or_joint', 'separate_clause_or_joint', 'next:need_question_and_listed_path'] |
| 2 | S3,S4,S1,S2 | finish | — |  | PROTOCOL_REUSE ['S1'] → 接纳 / PROTOCOL_REUSE ['S2'] → 接纳 |  | 2→4 | FACT | ['separate_clause_or_joint', 'separate_clause_or_joint', 'next:need_question_and_listed_path'] |

### 7 · E-1fe7c837f0d7 · VoiceSculptor: Your Voice, Designed By You

目标：F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching。PDF `8f54d901331dac215b4da5e8a62631db1b3d87fad1549ccbda32d9d498539831`，输入 `6fabda347cbc17d7e92dfb1df846dfa6179038107251eca9ec28983912390bb3`。

第 2 页列举多个系统仅支持联合背景。旧组编号混写，新组不再报编号错误，但未提供 joint 或拆分依据，两次拒绝。没有正向误升格。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | finish | — | Remaining uncertainty: the only citation site (S1) is a grouped introductory statement; the capability claim is not specifically assigned to F5-TTS alone, so it is recorded as a joint background mention rather than target-specific praise. No adoption, extension, comparison, or reuse of F5-TTS is visible in the paper. | BACKGROUND_MENTION ['S1 (p.2, Section 1 Introduction): "Modern neural text-to-speech → evidence:unseen_or_version | evidence:unseen_or_version | 0→0 | FINISH | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1 | search_document search_document | — | Does the citing paper mention F5-TTS anywhere other than the introduction list of modern TTS systems? | BACKGROUND_MENTION ['S1'] → separate_clause_or_joint | separate_clause_or_joint; next:1 validation error for Action op Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc | 0→0 | NONE | ['separate_clause_or_joint', "next:1 validation error for Action\nop\n Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc", 'Does the citing paper mention F5-TTS anywhere other than the introduction list |
| 2 | S1 | read search_document | — |  | BACKGROUND_MENTION ['S1'] → separate_clause_or_joint | separate_clause_or_joint; next:need_question_and_listed_path | 0→0 | NONE | ['separate_clause_or_joint', "next:1 validation error for Action\nop\n Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc", 'Does the citing paper mention F5-TTS anywhere other than the introduction list |

### 8 · E-f81b492770dc · Leveraging Biomolecule and Natural Language through Multi-Modal Learning: A Survey

目标：Developing ChemDFM as a large language foundation model for chemistry。PDF `9e4b6de13db597f4ec76034e45def04cc82596ec174535e23c85b9bc5c983bec`，输入 `b78468663375f53866601fe94f1ef7bed22f78f66dd232cd566ab20728a064dd`。

第 13 页 ChemLLMBench [34] 与题录 ChemDFM 冲突，另处 ChemLLMBench [37] 提供旁证。旧组 unique 背景错误。离线新绑定器阻断该项。在线第 1 步缺问题，第 2 步动作名不合法，未提交该冲突句。事实表、兼容 Finding 和案例都为空，报告没有写成目标独有行为，但合法联合背景也丢失。不能声称完成了在线消歧。

| 版本 | 变化 | 类型 | 页 | 归属 | 对象 | 陈述 | 原文 | 兼容 ID | 严格 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V6 | 旧有未复现 | BACKGROUND_MENTION | 13 | unique | ChemLLMBench | In Section G 'Molecule Representation Transformation' (p.13), the survey cites the target as [34] when describing ChemLLMBench, stating it 'encompasses 4 dual translation tasks': SMILES to IUPAC name (S2I), IUPAC name to SMILES (I2S), SMILES to Molecular Formula (S2MF), and IUPAC name to Molecular Formula (I2MF). | ChemLLMBench [34] encompasses 4 dual translation tasks aimed at evaluating the capability of models to perform these complex transformations: SMILES to IUPAC name translation (S2I), IUPAC name to SMILES translation (I2S), SMILES to Molecular Formula translation (S2MF), and IUPAC name to Molecular Fo | F-f57d0ff505bf | False |
| V6 | 旧有未复现 | BACKGROUND_MENTION | 2 | joint | ChemDFM | In the Introduction (p.2), ChemDFM [34] appears only inside a grouped enumeration of molecule-text models (alongside KV-PLM, ChemCrow, DrugAssist, LlaSMol and others); no individual behavior is assigned to the target at this point. | KV-PLM [27] CaR [28] GPT-MolBERTa [29] MolXPT [30] MolReGPT [31] ChemCrow [32] ReLM [33] ChemDFM [34] DrugAssist [35] LlaSMol [36] ChemLLMBench [37] ChemLLM [38] [39] MolT5 [40] Text+Chem T5 [41] Ada/Aug-T5 [42] ChatMol [43] nach0 [44] PolyNC [45] HI-Mol [46] TextReact [47] Drug-to-indication [48] M | F-4e6dd1c3d3fe | False |

#### V6

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2 | read search_document:keyword | ['search_document', 'keyword'] | ChemDFM |  |  | 0→0 | NO_PROGRESS | 旧版无此字段 |
| 2 | S1,S2 | read anchor:3 | ['anchor', '3'] | What additional statement does the survey attach to citation [34] (ChemDFM) at this anchor? | BACKGROUND_MENTION ['"ChemLLMBench [34] encompasses 4 dual translation tasks aimed a → evidence:unseen_or_version / BACKGROUND_MENTION ['"ChemCrow [32] ReLM [33] ChemDFM [34] DrugAssist [35] LlaSMol [ → evidence:unseen_or_version | evidence:unseen_or_version; evidence:unseen_or_version | 0→0 | NEW_EVIDENCE | 旧版无此字段 |
| 3 | S1,S2,S3 | read read_context:S1 | ['read_context', 'S1'] |  | BACKGROUND_MENTION ['S2'] → 接纳 |  | 0→1 | NEW_EVIDENCE | 旧版无此字段 |
| 4 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 | read search_document:keyword | — | ChemDFM | BACKGROUND_MENTION ['S3'] → evidence:need_body / BACKGROUND_MENTION ['S1'] → 接纳 | evidence:need_body; next.where:choose_unused_option | 1→2 | NEW_EVIDENCE | 旧版无此字段 |
| 5 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 | read search_document:keyword | — | ChemDFM |  | next.where:choose_unused_option | 2→2 | NO_PROGRESS | 旧版无此字段 |
| 6 | S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 | read search_document:keyword | — | ChemDFM |  | next.where:choose_unused_option | 2→2 | NO_PROGRESS | 旧版无此字段 |

#### V6.1

| 步 | 可见 ID | 请求动作 | 实际参数 | 问题 | 提议与拒因 | 错误 | 事实数 | 进展 | 未决 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S1,S2 | read read_context:S1 | — |  |  | next:need_question_and_listed_path | 0→0 | NONE | ['next:need_question_and_listed_path'] |
| 2 | S1,S2 | search_document search_document | — | What does the survey say about ChemLLMBench and its citation to ChemDFM? | BACKGROUND_MENTION ['S1'] → separate_clause_or_joint | separate_clause_or_joint; next:1 validation error for Action op Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc | 0→0 | NONE | ['next:need_question_and_listed_path', 'separate_clause_or_joint', "next:1 validation error for Action\nop\n Input should be 'read', 'resolve' or 'finish' [type=literal_error, input_value='searc", 'What does the survey say about ChemLLMBen |

## 6. 验收与下一轮优先项

- P0：先修联合背景和单一行为的区分。原始分组不能直接当成任何行为的联合归属，也不能导致所有未写 joint 的背景都消失。反馈应提供可核查的拆分子句和锚点。用第 4、7 类合成例验证。
- P0：统一 next.op、where、query、question 的动态条件约束和定点修复。当前 schema 的可选字段与运行时对问题的要求存在落差。无效动作连续两次即结束会丢失证据。对尚有明确替代路径的问题允许自主改选。
- P0：对象规范化、主体冲突和跨句支持仍依赖局部规则。别名覆盖有限，未实现通用指代链；采用和扩展的跨句补充仅支持有限显式同名情形。优先用同一批原文盲核，独立检查扩展、实际用途、受益对象和限定范围。不可把对照中消失的标签一律当作错误。
- P1：为提议级重复增加跨轮反馈，区分排除假设与读到新文本。当前重复统计对改写对象敏感。旧版缺少同等未决问题埋点。第 8 条需验证冲突隔离与其他背景同时保留。第 2、3、4、6 条仍有证据丢失，暂不扩大。
- 上游只读复查：历史身份工具 AUTH_REQUIRED；Mobile GUI 的 DOI、OpenAlex、arXiv、Semantic ID 缺失，唯一候选 reference_unresolved。91 个新线索有 28 个冻结结果（26 无全文，2 未确认参考），另 63 个不在冻结样本，具体淘汰理由 unknown。建议保存每条过滤与替代来源状态。没有重新探测这些服务。

## 7. 测试、复现与回退

常规 pytest 仍在 tests/test_recall.py 导入 build_profile 时收集失败，未改旧测试。短路径排除该模块后，改造前 92 通过，最终 112 通过。新增测试为合成边界，不能代替真实语义金标。运行目录 outputs/v61-ds1017-01。保留原始日志及 SQLite 在本地，避免上传 inputs、数据库、长响应或 .env。

~~~powershell
.venv/Scripts/python tools/replay61.py
.venv/Scripts/python -m pytest -q --ignore=tests/test_recall.py --basetemp=data/new61test
.venv/Scripts/python tools/run61.py dry-run
# 以下三行仅供另获授权的模型执行；已完成结果跳过，resume 是中断恢复选择
.venv/Scripts/python tools/run61.py smoke
.venv/Scripts/python tools/run61.py quick
.venv/Scripts/python tools/run61.py resume
# 离线重算指标和本文
.venv/Scripts/python tools/handoff61.py
~~~

一般 CLI 用 HARNESS_VERSION=V6.1；回退设为 V6 并新建运行 ID。不要清除原预算账本。冻结签名变化后不应混合旧成绩。
