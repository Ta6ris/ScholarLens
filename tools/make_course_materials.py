"""Generate the course report and demo slides from a completed research run."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import pymupdf
from markdown_it import MarkdownIt


def load(directory: Path, file: str):
    return json.loads((directory / file).read_text(encoding="utf-8"))


def materials(run: Path) -> list[tuple[str, str]]:
    scope = load(run, "manifest.json")["scope"]
    stats = load(run, "coverage.json")
    reps = load(run, "representatives.json")
    evidence = load(run, "evidence.json")
    decisions = [json.loads(line) for line in (run / "agent_decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    checks = load(run, "validation.json")
    if not checks["valid"] or not stats["attempted"]:
        raise ValueError("A completed, validated research run is required.")
    confirmed = [item for item in evidence if item["findings"] and item["status"] == "VERIFIED"]
    case = next((item for item in confirmed if "基线比较" in item["labels"]), confirmed[0] if confirmed else None)
    if case:
        finding = case["findings"][0]
        span = next(block for block in case["excerpts"] if block["span_id"] == finding["span_id"])
        steps = [event for event in decisions if case["evidence_id"] in event["evidence_ids"]]
        trace = next((event for event in steps if event["trigger"] == "citation_context_insufficient"),
                     steps[0] if steps else None)
        case_text = (
            f"**{case['evidence_id']} · {case['citing']['title']}**\n\n"
            f"目标论文为《{case['target']['title']}》。PDF 第 {span['page']} 页，位置为 {span['section']}。\n\n"
            f"> {finding['quote']}\n\n{finding['reason']} 作者身份另由作者表独立记录。\n\n"
            f"版本来源为 {case['document']['source']}，SHA-256 前 12 位为 `{case['document']['sha256'][:12]}`。"
        )
        if trace:
            case_text += f"\n\n**动态补查** · {trace['observation']} {trace['action']}。{trace['result']} {trace['decision']}"
    else:
        case_text = "本轮未形成通过校验的确定分类。案例复核从审查队列中的未知证据开始。"

    per_work = "\n".join(
        f"- **{rep['paper']['title']}**。{rep['reason']} "
        f"候选 {group['candidates']} 条，尝试 {group['attempted']} 条，取得全文 {group['pdf_obtained']} 条，"
        f"已核验 {group['status']['VERIFIED']} 条。"
        for rep, group in zip(reps, stats["per_work"])
    )
    status = stats["status"]
    return [
        ("任务与调查范围",
         f"本项目用可追溯正文证据调研{scope['institution_zh']}{scope['scholar_zh']}教授的学术影响。"
         "研究对象是目标论文公开发表之后出现的后续引用，调查单位是目标论文与后续论文的一条引用关系。 "
         "课题主要关注方法采用、扩展、数据复用和明确正面评价，并保留背景、对比、批评和无法判断的记录。\n\n"
         f"冻结配置覆盖 {scope['from_year']} 至 {scope['to_year']} 年。选取 {scope['representatives']} 篇代表作，每篇最多 "
         f"{scope['candidates_per_work']} 条候选，总计最多尝试 {scope['fulltext_limit']} 篇去重全文。"
         "这些约束使系统可在课程进度内完整保存数据来源和处理轨迹。\n\n"
         "正向影响结论需要目标论文的引用标记、准确的位置和关于用途的原文。发表机构和公开头衔服务于独立的作者参与核验。"),
        ("系统设计与证据追踪",
         "输入由 Typer CLI 和 Pydantic 配置读取。主页解析提供姓名、研究方向和论文归属线索。"
         "OpenAlex 的机构和作品重合支持作者消歧，Crossref 补充 DOI 元数据。"
         "论文被引关系来自 OpenAlex、Semantic Scholar 或 OpenCitations。\n\n"
         "SQLite 保存原始请求索引、缓存哈希、调查清单、证据及决策事件。全文获取优先公开仓储并校验版本。"
         "PyMuPDF 提取逐页文本，参考文献中的 DOI、标题、arXiv ID 和年份后缀用于匹配编号型或作者年份型引用。\n\n"
         "Agent 在全文缺失、引用上下文不足或作者身份有歧义时触发补查。模型接口输出类型、片段编号和逐字短引。"
         "本轮系统运行在规则模式。报告程序回查 PDF 哈希和片段位置，输出后可独立复算覆盖统计。"),
        ("代表作筛选与采样",
         "调查以数据库被引量、年均被引、主页收录、论文类型和开放入口作为排序特征，并考虑方向覆盖。"
         "候选引用采用被引优先、公开入口与方向相关性、固定种子样本三种口径。"
         "每篇代表作分配轮转全文名额。\n\n" + per_work + "\n\n"
         "被引数采用归档时的数据库口径。入选、落选、查得、去重和实际抽样的记录均随报告提交。"),
        ("代表案例与一次 Agent 动作", case_text),
        ("覆盖统计、误判与适用边界",
         f"冻结 {stats['candidates']} 条后续引用关系，实际尝试 {stats['attempted']} 条，取得 "
         f"{stats['pdf_obtained']} 条匹配全文，定位正文引用 {stats['body_located']} 条。"
         f"核验 {status['VERIFIED']} 条，待人工复核 {status['NEEDS_REVIEW']} 条，"
         f"全文无法核查 {status['UNVERIFIABLE']} 条。"
         f"原文支持的实质性正向关系有 {stats['substantive']} 条。\n\n"
         f"保存 {stats['decisions']} 条 Agent 决策和 {stats['identity_records']} 条署名身份记录，"
         f"其中 {stats['verified_public_role_records']} 条获得可回查公开任职或头衔。"
         "只按冻结样本计算覆盖。索引收录、公开全文和规则句式都会影响检查范围。\n\n"
         "误判主要来自多栏和表格阅读顺序、同姓同年、预印本题名变化、组引中的归属歧义。"
         "算法自动校验文字和版本。人工抽查记录提供语义复核，未知证据可在复核清单中继续核查。"),
        ("复现、现场演示与协作记录",
         "使用 README 中的环境和命令安装项目。从 report.html 打开逐篇分析，用证据编号跳转原文，"
         "在 evidence.csv 回查页码、章节、短引和哈希，再在 agent_decisions.jsonl 还原补查轨迹。"
         "现场可打开已导出的 HTML 和本地缓存。\n\n"
         "本项目依赖 Python、Typer、Pydantic、SQLite、PyMuPDF 和公开学术 API。"
         "开发过程中使用 Codex 协助实现、测试、运行、整理材料和抽查 PDF。"
         "运行配置记录模型接口使用情况。合成测试样例和正式输出存放于各自目录。\n\n"
         "**团队分工待提交前填写。** 三位成员应补充姓名及实际完成的工作，并检查最终提交形式。"
         "本材料为基础项目初版答辩稿，涵盖系统设计、真实案例和限制。"),
    ]


def write_pdf(pages: list[tuple[str, str]], output: Path) -> None:
    renderer = MarkdownIt()
    css = """
    body { font-family: sans-serif; font-size: 13pt; line-height: 1.65; color: #263e55; }
    h1 { font-size: 26pt; line-height: 1.2; color: #162c46; margin: 6pt 0 25pt; }
    p { margin: 0 0 16pt; }
    blockquote { margin-left: 10pt; padding: 5pt 10pt; background: #e8f2f5; }
    strong { color: #162c46; }
    """
    with pymupdf.open() as document:
        document.set_metadata({"title": "CitationScope 课程设计报告", "subject": "俞凯学术影响力调研"})
        for number, (title, text) in enumerate(pages, 1):
            page = document.new_page(width=595, height=842)
            page.draw_line((46, 88), (549, 88), color=(.23, .44, .56), width=.8)
            page.insert_text((46, 67), "CITATIONSCOPE   /   NLP COURSE PROJECT", fontsize=11, fontname="hebo")
            html = renderer.render(f"# {title}\n\n{text}")
            _, scale = page.insert_htmlbox((46, 112, 549, 773), html, css=css, scale_low=.75)
            if scale < .75:
                raise ValueError(f"Report page {number} overflow")
            page.insert_text((46, 806), f"ScholarLens   |   {number} of {len(pages)}", fontsize=10)
        document.subset_fonts()
        document.save(output, garbage=4, deflate=True, use_objstms=1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--output", type=Path, default=Path("deliverables"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pages = materials(args.run)
    report = "# CitationScope 课程设计报告\n\n" + "\n\n".join(f"## {title}\n\n{text}" for title, text in pages)
    (args.output / "course_report.md").write_text(report + "\n", encoding="utf-8")
    write_pdf(pages, args.output / "course_report.pdf")
    stats = load(args.run, "coverage.json")
    works = load(args.run, "representatives.json")
    work_bullets = "\n".join(f"- {item['paper']['title']}（{item['paper']['year']}）" for item in works)
    case_bullets = "\n\n".join(pages[3][1].split("\n\n")[:4])
    slide_sections = [
        ("调查问题", "- 上海交通大学俞凯教授\n- 从代表作出发，追踪发表后的论文引用\n- 用 PDF 原文支撑引用类型，公开档案用于独立核验作者身份"),
        ("从主页到证据", "- 主页与 OpenAlex 消歧，Crossref 补充 DOI\n- 代表作排序、跨源去重、固定种子抽样\n- PDF 校验、参考文献匹配、正文定位、必要时补查"),
        ("三篇代表作", work_bullets),
        ("真实核查案例", case_bullets),
        ("实际覆盖", f"- 候选关系 {stats['candidates']} 条\n- 尝试 {stats['attempted']} 条，取得全文 {stats['pdf_obtained']} 条\n"
         f"- 定位正文 {stats['body_located']} 条，确认分类 {stats['status']['VERIFIED']} 条\n- 保存 {stats['decisions']} 条决策记录"),
        ("现场演示与限制", "- 打开 report.html，并从证据编号回查 PDF 页码、版本和短引\n"
         "- 展示 agent_decisions.jsonl 中的扩读或换源动作\n- 规则与样本覆盖有限，待复核条目保留在复核表"),
    ]
    slides = "---\ntitle: CitationScope\nsubtitle: 俞凯学术影响力调研\nlang: zh-CN\n---\n\n"
    slides += "\n\n".join(f"## {title}\n\n{text}" for title, text in slide_sections)
    slide_file = args.output / "slides.md"
    slide_file.write_text(slides + "\n", encoding="utf-8")
    subprocess.run(["pandoc", str(slide_file), "--slide-level=2", "-o", str(args.output / "slides.pptx")], check=True)


if __name__ == "__main__":
    main()
