# V7 固定目标检索与单 Agent 调查

## V7.1 两目标配对

使用 configs/v71.json，只调查 StateNet、F5-TTS。独立目录 outputs/v71-main-01，沿用 V7 的单关系阅读、严格正向阈值和固定组名额。不同目标可以并行，各目标的自适应步骤仍串行。V7.1 先按引用方向获取引文，再从目标题名或摘要提取别名，合并 arXiv、OpenAlex、Crossref 题录线索。检索命中不代表引用成立。每目标仍限 60 个初始候选，纯题录检索新线索最多 12 个。无论图谱还是搜索命中都必须在阅读阶段核实。

~~~powershell
.venv/Scripts/python -m citationscope.v71 dry
.venv/Scripts/python -m citationscope.v71 paired
.venv/Scripts/python -m citationscope.v71 report
.venv/Scripts/python tools/compare_v71.py
~~~

paired 中断时可用 resume。已冻结目录只需执行最后两条，比较脚本先核对 V7 与 V7.1 的冻结哈希，再按相同目标、方法和文档分别统计。独立自主模式须另给新 --out，不属于本轮配对实验。

## V7 原始实验

项目根目录运行，使用当前 .env 的兼容服务和 deepseek-v4.1-flash-1017。V7 为独立选文实验，默认 CLI 仍为 V6.7。只依赖 configs/v7.json 中的目标，实验执行不读历史答案。正式目标、代码和提示更换时请使用新目录。运行目录的最后一级名称同时用作 SQLite 运行 ID，请保持唯一。

~~~powershell
.venv/Scripts/python -m pytest -q --ignore=tests/test_recall.py --basetemp=data/v7-local-tests
.venv/Scripts/python -m citationscope.v7 dry
.venv/Scripts/python -m citationscope.v7 sources
.venv/Scripts/python -m citationscope.v7 smoke
.venv/Scripts/python -m citationscope.v7 paired
.venv/Scripts/python -m citationscope.v7 resume
.venv/Scripts/python -m citationscope.v7 report
~~~

dry 不发送请求。sources 预检服务、核对三篇目标和来源并冻结题录。smoke 包含 StateNet E1 和 E2，已计入 paired。paired 和 resume 使用相同的分支状态、预算和物理关系缓存。report 纯离线。默认目录 outputs/v7-main-01 已有实验时不会重新抽样。需要独立执行可在所有命令后使用同一个新的 --out outputs/<唯一名称>。tests/test_recall.py 依赖旧版缺失的 build_profile，未计入通过范围。

无强制首批的正式自主入口如下，运行它会产生额外费用，本轮未运行。

~~~powershell
.venv/Scripts/python -m citationscope.v7 auto --out outputs/v7-auto-new
.venv/Scripts/python -m citationscope.v7 report --out outputs/v7-auto-new
~~~

每目标最多 60 条初始题录、12 次初始预览、6 张可见卡片。默认固定批次和自主组都由同一 V6.7 关系阅读器处理，首屏最多 5 个场景。自适应最多 5 个决策、2 次扩搜、累计 18 条预览和 100 条题录。固定实验 M2 的结果只读共享，后续材料在各组分开存储。单关系 8 步、12 次模型请求。整个目录上限 45 条不同阅读、180 次模型请求、600 次非模型 HTTP 请求。一次请求预扣一个名额，超时也计费。并发仅用于互不依赖的固定阅读和不同目标。用户取消额外限速后使用项目模型请求速率，首轮实际为 20 RPM。

核查入口为 metrics.json、groups.csv、candidates.csv、decisions.json、relations/、chains.md、history.csv、review_queue.csv 与 report.md。HTTP 成本受本机已缓存的公开元数据和 PDF 影响。仅分享脱敏摘要，保留原始文献、数据库、服务请求及环境配置在本机。

## V7.2 两目标配对

单独入口使用 kimi-k3.1-pro 和 configs/v71.json。启动时验证 outputs/v71-main-01 中 snapshot 与 preview 的冻结哈希，仅读入候选、版本信息和文档定位，需保留本地 PDF 缓存。重新定位原文，选文和阅读不加载历史答案。预览最多三条不同引文，标明所在位置、同段紧邻下句与引用分组。上下文不能独立提交。只有同一文档、同一段、紧邻、无其他引文、明确重述目标与当前作者动作的下句，才可补充行动证据，保留两个片段 ID。沿用原有严格价值判定。

M2 首批固定三篇，Fixed 与 Adaptive 共享已完成的同一批阅读。追加时保留未读高排候选并补入未展示卡片。Agent 可决定是否分批、扩搜或停止。多组重叠的深读物理上只做一次。对照时区分首批、追加新增和各组并集。

以下命令中 paired 和 resume 会请求模型，二选一。已有冻结目录只需离线比较。首次报告使用 report 生成冻结记录，比较程序固定读取三轮 main-01 目录。

~~~powershell
.venv/Scripts/python -m citationscope.v72 paired
.venv/Scripts/python -m citationscope.v72 resume
.venv/Scripts/python -m citationscope.v72 report
.venv/Scripts/python tools/compare_v72.py
~~~

## V7.3 证据利用验证

使用 configs/v71.json 中的两项目标、V7.1 冻结题录和文档定位。V7.3 入口固定为 deepseek-v4.1-flash-1017，保持同一选文预算和关系阅读上限。先保留原有规则排序，再用互补的评价、方法和使用线索组织卡片。检索用语只影响原文展示。目录键 anchor:N 仅用于打开证据，提交仍要求可见的版本绑定原句。记录被拒类型及剩余证据缺口，由同一个 Agent 自主选择阅读、提交或停止。

首次运行使用 paired，若进程中断使用 resume，已有冻结结果只需执行后三个离线命令。离线核验需要本地数据库和前几轮冻结目录。

~~~powershell
.venv/Scripts/python -m citationscope.v73 paired
.venv/Scripts/python -m citationscope.v73 report
.venv/Scripts/python tools/compare_v72.py --version V7.3
.venv/Scripts/python tools/audit_v73.py
~~~

utilization.csv 按论文统计首屏、实际展示、定向阅读和最终支撑事实的锚点。used_new 按被主动打开且最终支撑至少一项事实的不同锚点去重，不能解释成独立的因果收益。
