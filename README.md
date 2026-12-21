# ScholarLens · 学者引用调研智能体

上海交通大学自然语言处理课程项目 · V9.8
代码仓库：[Ta6ris/NLP-ScholarLens](https://github.com/Ta6ris/NLP-ScholarLens)

输入学者姓名、消歧线索、研究方向和调查范围，系统按方向筛选代表作，检索后续引用论文并核查正文。单个智能体根据当前证据决定是否搜索、翻页、补充核验或停止。输出包含引用用途、原文、页码、作者身份依据和调查轨迹。

- **查看已有实验**：完成第 1、2 节即可，无需 API 密钥。
- **运行新的在线调研**：完成第 1、3、4 节。在线检索和模型调用会消耗额度。

## 1. 环境与依赖

需要 Python 3.11 或更高版本，验收环境为 Windows、Python 3.13。固定 PyMuPDF 2.2，以保持 PDF 分段与片段 ID 一致。以下命令使用 Windows PowerShell。已下载项目的用户直接在含有 `pyproject.toml` 的仓库根目录执行安装命令。

```powershell
git clone https://github.com/Ta6ris/NLP-ScholarLens.git
cd NLP-ScholarLens
```

首次安装：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[web]"
```

macOS / Linux 使用 `python3 -m venv .venv`，后续将命令中的 `.\.venv\Scripts\python.exe` 换为 `.venv/bin/python`。

依赖版本由 [pyproject.toml](pyproject.toml) 管理。核心依赖包括 HTTPX、Beautiful Soup、PyMuPDF、Pydantic、pydantic-settings、Typer、PyYAML 和 markdown-it-py。`web` 额外安装 FastAPI 与 Uvicorn，`test` 额外安装 pytest。

## 2. 启动 Demo

```powershell
.\.venv\Scripts\python.exe -m citationscope.console
```

保持终端运行，在浏览器打开以下页面。按 `Ctrl+C` 停止服务。

| 页面 | 可查看的内容 |
| --- | --- |
| [V9.8 调研总览](http://127.0.0.1:8765/?run=v98-full&view=home) | 俞凯教授的 StateNet、F5-TTS、META-GUI 三篇代表作及 60 篇引用工作 |
| [影响力图谱](http://127.0.0.1:8765/?run=v98-full&view=graph) | 多标签引用关系、知名学者与待核验线索 |
| [调查回放](http://127.0.0.1:8765/?run=v98-full&view=replay) | 逐轮阅读动作、证据片段和校验反馈 |
| [实验评测](http://127.0.0.1:8765/?run=v98-full&view=eval) | 端到端基线对比及观察、记忆、规划、证据绑定四项消融 |

V9.8 展示数据来自 [console.json](results/demo/console.json)。仓库不附原始 PDF，缺少本地缓存时部分整页预览不可用，仍可查阅已归档的原文摘录与页码。评测采用模型独立复核，未经人工标注。端到端实验各系统独立检索，消融实验共用固定材料，两组完整系统的数值可能不同。

如果 8765 端口被占用，可运行以下命令并访问 [备用地址](http://127.0.0.1:8799/?run=v98-full&view=home)。

```powershell
.\.venv\Scripts\python.exe -m uvicorn citationscope.console:app --host 127.0.0.1 --port 8799
```

### 离线生成提交版报告

安装后在仓库根目录执行以下命令。此步骤读取已核查记录、开源与产业证据及人工整理的中文解读，不调用模型，也不需要下载 PDF。

```powershell
.\.venv\Scripts\python.exe -m citationscope.scholar_report results/demo --focus F5-TTS --notes configs/kaiyu98-notes.json --output outputs/submission
Start-Process .\outputs\submission\report.html
```

输出包括 `report.html` 和 `records.json`。主实验有 21 篇实质采用、扩展或正面评价。报告另收录 2 篇有已核验知名学者署名的论文，合计 23 篇；额外两篇分别讨论局限和资源复用，不计入实验正评。解读文件只适用于这份归档，不参与检索、调查或打分。

## 3. 配置在线调研

实验模型为 **`deepseek-v4.1-flash-1017`**，通过兼容 OpenAI Chat Completions 的服务调用。请使用能访问该模型的服务商地址和对应密钥。

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

只在本地 `.env` 中配置以下变量。可选项没有凭据时留空。

| 变量 | 用途 |
| --- | --- |
| `OPENAI_BASE_URL` | 必填。填写服务商的 API 根地址，按服务商要求包含版本路径。程序会自动追加 `/chat/completions` |
| `OPENAI_API_KEY` | 必填。填写上述服务商的个人密钥 |
| `OPENAI_MODEL` | 填写 `deepseek-v4.1-flash-1017`。输入 JSON 的 `model` 字段优先 |
| `OPENALEX_API_KEY` | 建议配置，供学者、论文和引用检索使用，避免共享额度不足 |
| `SEMANTIC_SCHOLAR_API_KEY`、`TAVILY_API_KEY` | 可选，分别用于学术检索和补充网页核验 |
| `SCHOLARLY_EMAIL` | 可选，供开放全文查询和学术接口联系使用 |

请勿将密钥、访问令牌、带认证信息的 URL 写入 JSON、源码或报告。提交或打包时排除本地 `.env`、虚拟环境、原始 PDF、缓存、数据库及敏感日志。提交模板仅保留 [.env.example](.env.example)。

## 4. 输入示例与调研命令

仓库提供完整输入 [configs/benchmark98.json](configs/benchmark98.json)。以下示例可另存为 UTF-8 编码的 JSON。方向数须与代表作数量一致，每个方向独立选取一篇，正文总配额为 60 篇。

```json
{
  "scholar": "Kai Yu",
  "scholar_zh": "俞凯",
  "institution": "Shanghai Jiao Tong University",
  "institution_zh": "上海交通大学",
  "homepage": "https://x-lance.sjtu.edu.cn/~kaiyu/",
  "directions": ["对话系统", "语音合成", "多模态交互"],
  "from_year": 2015,
  "to_year": 2026,
  "representatives": 3,
  "candidates_per_work": 20,
  "fulltext_limit": 60,
  "pilot_works": 10,
  "pilot_size": 3,
  "metadata_pool": 200,
  "http_budget": 4000,
  "llm_budget": 540,
  "token_budget": 8000000,
  "seed": 42,
  "harness_version": "V9.8",
  "model": "deepseek-v4.1-flash-1017"
}
```

**执行完整调研并生成报告**：

```powershell
.\.venv\Scripts\python.exe -m citationscope.cli --config configs/benchmark98.json --run-id kaiyu98-01 run
```

运行结束后打开生成的中文报告：

```powershell
Start-Process .\outputs\kaiyu98-01\scholar-report\report.html
```

如需更换学者，复制并修改输入 JSON 中的姓名、机构、主页和方向，替换 `--config` 路径并使用新的 `--run-id`。中断后可用相同配置和运行编号重复执行原命令，复用已保存的检查点。在线数据和模型输出会变化，新运行结果可能与 Demo 归档不同。

也可以分阶段运行。先筛选代表作和候选，再完成正文调查、核验和报告生成。

```powershell
.\.venv\Scripts\python.exe -m citationscope.cli --config configs/benchmark98.json --run-id kaiyu98-02 discover
.\.venv\Scripts\python.exe -m citationscope.cli --config configs/benchmark98.json --run-id kaiyu98-02 analyze
```

## 5. 输出文件与离线导出

每次调查写入独立的 `outputs/<run-id>/` 目录。新运行不会覆盖 README 或默认 Demo 快照。

| 相对路径 | 内容 |
| --- | --- |
| `scholar-report/report.html` | 可直接打开的中文调研报告 |
| `scholar-report/records.json` | 报告对应的结构化记录 |
| `representatives.json`、`coverage.json` | 代表作、调查覆盖和分类统计 |
| `evidence.json`、`high_value_evidence.json` | 引用证据和高价值案例 |
| `important_people.json`、`research_traces.json` | 学者核验结果与调查轨迹 |

已有完整本地调查目录时，可离线重新生成报告，无需再次调用模型。此命令需要原始运行目录中的中间记录，仅有 Demo 快照时请按第 2 节浏览。

```powershell
.\.venv\Scripts\python.exe -m citationscope.scholar_report outputs/kaiyu98-01 --output outputs/kaiyu98-01/scholar-report
```

## 6. 开源与产业影响

完成第 4 节后，可在同一运行目录补充代码仓库、衍生模型、学术社区及产业应用证据，再次导出报告。可按需在本地设置 `GITHUB_TOKEN`、`HF_TOKEN` 与 `TAVILY_API_KEY`，未授权或缺少检索服务时覆盖范围可能受限。

```powershell
.\.venv\Scripts\python.exe -m citationscope.ecosystem_impact kaiyu98-01
.\.venv\Scripts\python.exe -m citationscope.scholar_impact kaiyu98-01
.\.venv\Scripts\python.exe -m citationscope.scholar_report outputs/kaiyu98-01
```

## 7. 实验复现

以下命令使用第 3 节的在线配置。实验写入 `outputs/experiments/`，已有结果会复用。要完整重做请先将该目录另存备份。不要将新实验输出混入 `results/demo/`。

**端到端主实验与基线**。四组独立选择代表作和候选。通用基线共用分阶段工具接口，自行选择阅读动作。Direct LLM 无预设规划策略，ReAct 逐步观察并行动，Planner 先生成计划。

```powershell
.\.venv\Scripts\python.exe -m experiments.run_main
.\.venv\Scripts\python.exe -m experiments.run_baselines
.\.venv\Scripts\python.exe -m experiments.evaluate systems
```

**配对消融**。按 [输入清单](configs/paired.json) 获取 60 篇公开 PDF 并核验 SHA-256。若来源失效或版本变化，需将相同版本文件放在 `data/blobs/<哈希前两位>/<完整哈希>`。不满足校验时实验会停止，避免静默换样。该组只使用固定初始材料，不读取历史结论。

```powershell
.\.venv\Scripts\python.exe -m experiments.fetch_pdfs
.\.venv\Scripts\python.exe -m experiments.run_ablations paired observation memory planning grounding
.\.venv\Scripts\python.exe -m experiments.evaluate paired
```

固定组分别移除专业引用观察、跨轮记忆、自主规划、证据绑定与在线反馈。新增 `--replay` 到消融命令末尾可对本地已生成的记录进行离线重放。评测生成各组的 `*-metrics.csv` 与 `*-details.csv`。归档数字来自既有实验，在线复现可能受到模型、限流、网页和版本变化影响。

| 实验 | 取得全文 | 高价值论文 | 意图微平均 F1 | 事实忠实度 |
| --- | ---: | ---: | ---: | ---: |
| 端到端 · ScholarLens | 60 | 21 | 75.84% | 93.94% |
| Direct LLM | 46 | 3 | 63.23% | 79.65% |
| ReAct | 50 | 1 | 66.27% | 82.61% |
| Planner | 57 | 2 | 45.13% | 68.71% |
| 固定材料 · ScholarLens | 60 | 20 | 75.62% | 95.88% |
| w/o Observation | 60 | 12 | 64.60% | 90.16% |
| w/o Memory | 60 | 9 | 56.33% | 95.52% |
| w/o Planning | 60 | 15 | 66.67% | 92.99% |
| w/o Grounding | 60 | 20 | 76.65% | 91.15% |

高价值按论文去重。F1 仅统计有自动参考标签的论文，忠实度要求原文可回查、内容得到支持且语义归属正确。评测与调查分开调用同型号模型，可能存在共同偏差。

## 8. 代码位置与测试

- [调研流程](src/citationscope/pipeline.py) 串联消歧、选作、候选排序、身份核查和调查。
- [单智能体](src/citationscope/investigator.py) 管理阅读、记忆、工具调用及纠错，[观察与绑定](src/citationscope/observation.py) 管理可见片段。
- [报告](src/citationscope/scholar_report.py)、[开源生态](src/citationscope/ecosystem_impact.py) 和 [学者影响](src/citationscope/scholar_impact.py) 处理输出与拓展调查。
- [Demo](src/citationscope/console.py) 使用 [静态前端](src/citationscope/static/)，[实验脚本](experiments/) 与在线调查入口分离。

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[web,test]"
.\.venv\Scripts\python.exe -m pytest -q
```
