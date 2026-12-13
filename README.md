# CitationScope · ScholarLens

上海交通大学自然语言处理课程项目。以俞凯教授为首轮调查对象，筛选其代表作，检索发表后引用这些论文的文献，核查正文引用及作者公开身份，生成可回查的中文调研报告。

## 安装

需要 Python 3.11 或更高版本。PowerShell 示例：

```powershell
py -3.13 -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -e ".[test]"
Copy-Item .env.example .env
python -m pytest -q
```

使用 Windows 和 Python 3.13 复现实测依赖时，先运行 `python -m pip install -r requirements-win-py313.txt`，再安装本项目。对其他平台，使用 `pyproject.toml` 的依赖范围。无需激活环境时，可直接使用 `.venv/Scripts/citationscope.exe`。

在 `.env` 中填写 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL` 可启用 OpenAI-compatible Chat Completions。OpenAlex 和 Semantic Scholar 的 API Key 可选。`SCHOLARLY_EMAIL` 用于 Unpaywall 及 Crossref 的联系邮箱参数。配置项的样例见 [.env.example](.env.example)。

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

## 流程

1. `scholarly.py` 抓取主页，以机构、主页论文或配置的 ORCID 消歧，接入 OpenAlex、Crossref、Semantic Scholar、OpenCitations、arXiv 和 Unpaywall。
2. `discovery.py` 保存代表作排序与取舍，检索后续引用。通过 DOI、平台 ID 和规范化标题去重，分层挑选高被引、可获取及固定种子抽样候选。
3. `analysis.py` 针对候选编排全文获取、换源、正文定位、扩读与停止。每次动态行动记录触发、工具、观察、结果和证据编号。
4. `fulltext.py` 用 PyMuPDF 匹配 PDF 所读版本、参考文献与正文引用锚点。用编号、编号范围及作者年份回查段落。正文上下文不足时扩大阅读范围。独立身份核验在 `identity.py` 中运行。
5. `llm.py` 支持模型选文及引用意图判断，并逐字检查模型提交的支撑短引。缺少密钥时使用可审计的保守规则。报告逐篇统计证据，按关系聚合多标签，并校验原文位置和哈希。

默认 3 篇代表作，每篇最多 15 条候选，最多尝试 20 篇去重全文。单份公开 PDF 下载上限为 25 MiB，流式下载另有总时限。超过限制会尝试其他公开版本。三种状态分别对应有原文支撑的分类 `VERIFIED`、文档或身份线索需要人工判断 `NEEDS_REVIEW`、未取得可核查全文 `UNVERIFIABLE`。公开身份与引用意图分别核验，论文层面的分类由正文支撑。

## 首轮产物与复现

正式运行目录为 [outputs/kaiyu-release](outputs/kaiyu-release/)。重新导出可执行 `citationscope --run-id kaiyu-release report`，需要同一项目的本地 SQLite 缓存。提交包中的 HTML、CSV 和 JSON 可离线阅读，从公开 PDF 链接回查原文需要网络。全文缓存保存在 `data/blobs/`，默认由 Git 忽略。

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

自动校验可发现错页、错误编号及缓存内容变化。PDF 阅读顺序、引用歧义和分类语义仍需抽查。论文候选来自采样时可获得的学术索引，覆盖率的分母是冻结样本。正式运行使用的模型模式、调用状态和预算见 `events.jsonl` 及 `manifest.json`。

答辩材料位于 [deliverables](deliverables/)，包含六页课程设计报告和演示幻灯片。在安装 Pandoc 后可用 `python tools/make_course_materials.py outputs/kaiyu-release` 重建。真实样本的页面抽查记录见 [manual_audit.md](outputs/kaiyu-release/manual_audit.md)。
