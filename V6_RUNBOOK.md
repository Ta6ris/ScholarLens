# ScholarLens V6 单智能体关系调查

本轮冻结的范围为 C 层同 PDF 配对。只改关系调查及其实验工具，默认配置仍为 legacy。正常入口由 Settings.harness_version 选择。用 `$env:HARNESS_VERSION='V6'` 进入单智能体路径，用 `$env:HARNESS_VERSION='V5'` 恢复旧路径。不要对现有 run_id 改版本。配对入口显式设置两个版本，不依赖外部版本变量。本轮没有执行 A/B 层、人物联网核查或全量实验。

## 复核顺序

在仓库根目录的 PowerShell 中使用现有虚拟环境。若是新工作树，先按 README 安装项目及测试依赖。需要本地 H5、V5 导出和 data/blobs 下的同哈希文档。不要将 .env、PDF、论文全文快照、请求缓存或原始响应上传。历史运行是只读输入。

~~~powershell
$env:PYTHONUTF8='1'
.venv/Scripts/python -m pytest -q tests/test_v6.py --basetemp=data/test-v6-new
.venv/Scripts/python -m pytest -q --ignore=tests/test_recall.py --basetemp=data/test-reg-new
.venv/Scripts/python -m citationscope.v6_pair audit
.venv/Scripts/python -m citationscope.v6_pair dry-run
~~~

pytest 的 basetemp 会由 pytest 管理，每次指定新的空临时目录，避免误覆盖其他文件。项目原有 test_recall.py 在收集时导入不存在的 build_profile；不要将排除此模块的结果解释为全套通过。

以下命令仅在授权真实模型请求后执行。已有结果的分支直接读取结果。不要并行启动两个入口。

~~~powershell
.venv/Scripts/python -m citationscope.v6_pair smoke
# 检查 smoke.json、两组的 result.json、trace.json 和 ledger.json 后
.venv/Scripts/python tools/v6_remaining.py
# 若中断，改用以下单线程入口，只恢复未完成的分支
.venv/Scripts/python -m citationscope.v6_pair resume
~~~

从头依次执行也可用 `python -m citationscope.v6_pair quick`，串行执行同一清单，前两对检查后才继续。所有命令限定 outputs/v6-glm54-pair01，不要手删账本。数据或源码签名变化时拒绝续跑。账本中 reserved 表示已在发送前扣除额度；进程中断留下未决预留时请先核对，不能简单退还。若出现鉴权或模型不可用错误，不应把失败分支当成同配置下成功完成后再继续放量。

仅重算统计，不再调用模型：

~~~powershell
.venv/Scripts/python tools/v6_results.py
.venv/Scripts/python tools/v6_diagnostics.py
~~~

重算使用实际结果和 SQLite 账本；若只有可分享的 CSV、审计摘要与报告，则只能检查汇总口径，无法重放全部请求。完整原始记录仅在本地。report.md 是对冻结结果的逐条人工阅读说明，不由重算工具覆盖。

## 研究路径

* 模型从 prompts/facts_v6.md 和 Reply.model_json_schema() 读取约定。每个事实独立校验。合法事实可以随 read 或 finish 保存；动作结构修复不重复处理已接纳的事实。历史 V5-R 仍用原 relation_research 和 claim_review。
* 短 ID 仅在当前证据关系与文档版本内有意义。record.evidence_map 保留长 ID、版本哈希、页码、章节、正文和标记。steps.visible 还原该轮确实看得到的集合。首轮至多四个锚点，后续保留首批和最近窗口。对引用组的拆分要求精确子句，旧高价值筛选仍排除 grouped。
* 单智能体本地检查主要用于排除明显不支持的行为。它无法像人工一样确定全部语义，尤其对同句多主体、跨句指代、表格以及英文学术用语变体。模型给出的 statement 和抽到的原文必须并读。系统标记 VERIFIED 仅表示通过本分支准入，两个分支的准入机制不同。
* 旧 Finding 仍作为兼容视图。新事实见 result.json 的 record.claims 及 claims.csv。严格 B 类使用相同 collect_high_value；A 类需要额外的身份依据，本次没有开放。不要将采用以外的复用、联合证据或未知独立性直接解释成独立高价值认可。
* 运行时每组关系最多 8 步、12 次真实请求，任务总上限 192。账本在 HTTP transport 内请求发送前以 SQLite 事务预留；两工作线程按关系分配，单关系两分支依次执行。原模型客户端的显式重试受同一账本约束。实际上下文、回答、使用量以 trace.json 为准；旧客户端对 JSON 解析失败只留错误和摘要，不保存被拒的原始文本。
* 当前冻结工具针对八份均有锚点的本地 PDF。没有额外网页、身份和版本工具。V6 可按短编号加载未读锚点，属于对同一候选池的组织差异。该入口在文档缺失时会标记缺失并缩小输入，在重定位完全失败时停止；未实现自动按诊断层补位或片段替代。不要将本轮结论外推到缺文档恢复。
