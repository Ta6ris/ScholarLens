"""Read-only V9.8 evidence projection. No model, network or database writes."""

import argparse
import hashlib
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from .citation_graph import read, digest
from .export import LABELS, HIGH


def h(value):
    return escape(re.sub(r"[\x00-\x08\x0b-\x1f]", " ", str(value or "")))


def link(url, label):
    if url and urlsplit(url).scheme in ("https", "http"):
        return f'<a href="{h(url)}" rel="noreferrer">{h(label)} ↗</a>'
    return h(label)


def collect(root):
    records = []
    summaries = {s["id"]: s for s in read(root / "summary.json")}
    seen = set()
    for row in read(root / "evidence.json"):
        code, eid = row["code"], row["evidence_id"]
        s = summaries.pop(code)
        result = read(root / "results" / f"{code}.json")
        audit = read(root / "votes" / f"{code}.json")
        doc = row["document"]
        preview = read(root / "previews" / f"{code.split('-')[0]}-{result['cid']}.json")
        if (
            eid in seen
            or digest(result) != audit["hash"]
            or digest(preview) != result["preview"]
            or doc != preview["doc"]
            or result["citing"] != s["title"]
        ):
            raise ValueError(f"材料不匹配 {code}")
        seen.add(eid)
        facts = []
        bound = bool(doc and row["reference"] and row["excerpts"])
        for fact in result["facts"]:
            key = digest(fact)[:12]
            votes = audit["votes"][key]
            ok = bound and all(votes[:3])
            facts.append(
                dict(
                    id=eid + "-" + key,
                    fact=fact,
                    votes=votes,
                    accepted=ok,
                    high=bool(ok and votes[3] and fact["intent"] in HIGH),
                )
            )
        if sum(f["accepted"] for f in facts) != s["accepted"] or any(f["high"] for f in facts) != bool(
            s["grade"]
        ):
            raise ValueError(f"复核结论不匹配 {code}")
        records.append(
            dict(
                id=eid,
                locator=next(iter(row["excerpts"]), None),
                summary=s,
                paper=row["citing"],
                target=row["target"],
                pdf=doc,
                reference=row["reference"],
                located=bound,
                facts=facts,
                trace=result["trace"],
                credentials=result["credentials"],
                independence=result.get("independence"),
            )
        )
    if summaries or not records:
        raise ValueError("调查材料不完整")
    return records


def verify(root, records):
    import pymupdf
    from .pdf_tools import norm

    for r in records:
        doc = r["pdf"]
        if not doc:
            continue
        path = root / "cache" / doc["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise ValueError(r["id"])
        with pymupdf.open(path) as pdf:
            if r.get("locator") and not r["summary"]["accepted"]:
                loc = r["locator"]
                if norm(loc["quote"]) not in norm(pdf[int(loc["page"]) - 1].get_text()):
                    raise ValueError(r["id"])
            for f in r["facts"]:
                if not f["accepted"]:
                    continue
                for e in f["fact"]["evidence"]:
                    n = int(e["page"])
                    if (
                        not 1 <= n <= len(pdf)
                        or not norm(e["quote"])
                        or norm(e["quote"]) not in norm(pdf[n - 1].get_text())
                    ):
                        raise ValueError(f["id"])


def report_high(r):
    """Report selection includes verified scholar citations regardless of polarity."""
    return bool(r["summary"]["grade"] or (r["credentials"] and r["located"] and r["summary"]["accepted"]))


def category(r):
    s = r["summary"]
    if not r["pdf"]:
        return "缺少全文，引用用途未知"
    if not r["located"] or not s["accepted"]:
        return "用途待核实"
    if s["grade"]:
        return "实质正向引用"
    if report_high(r):
        return (
            "知名学者引用（"
            + "、".join(k for k in s["intents"] if k != "背景引用" or len(s["intents"]) == 1)
            + "）"
        )
    if "资源复用" in s["intents"]:
        return "资源复用"
    if "局限性讨论" in s["intents"]:
        return "基线对比与局限性讨论" if "基线比较" in s["intents"] else "局限性讨论"
    if "基线比较" in s["intents"] or "配置复用" in s["intents"]:
        return "基线对比" if "基线比较" in s["intents"] else "配置复用"
    return "、".join(s["intents"]) or "用途待核实"


def cite(r):
    return f"""<a href="#{r["number"]}">[{r["number"]}]</a>"""


def case(r):
    s, doc = r["summary"], r["pdf"] or {}
    url = doc.get("url", "").split("#")[0]
    relation = {
        "INDEPENDENT": "系统判为独立",
        "POSSIBLE_OVERLAP": "作者可能重合",
        "TARGET_SELF_CITATION": "目标作者自引",
        "COAUTHOR": "存在合作关系",
    }.get(s["independence"], "")
    accepted = [f for f in r["facts"] if f["accepted"]]
    key = lambda f: (
        not f["high"],
        [
            "extension",
            "praise",
            "adoption",
            "resource",
            "limitation",
            "comparison",
            "protocol",
            "background",
        ].index(f["fact"]["intent"]),
    )
    accepted.sort(key=key)
    kinds = list(dict.fromkeys(LABELS[f["fact"]["intent"]] for f in accepted if f["high"]))
    uses = kinds or [k for k in s["intents"] if k != "背景引用" or len(s["intents"]) == 1]
    tags = (["高价值"] if report_high(r) else []) + (["知名学者引用"] if r["credentials"] else [])
    label = " · ".join(tags + uses) or category(r)
    short = r.get("comment") or (accepted[0]["fact"]["statement"] if accepted else category(r))
    names = []
    for person in r["credentials"]:
        distinction = next(iter(person["distinctions"]), {})
        title = distinction.get("title", "")
        name = person["name"]
        if name not in short:
            names.append(
                name + "（后获 " + title + "）"
                if distinction.get("after_publication")
                else (title + " " + name).strip()
            )
    prefix = "、".join(names) + " 署名的团队" if names else ""
    if prefix:
        short = short.removeprefix("研究团队")
    out = [
        f"""<div class="record" id="{r["number"]}"><b>{r["number"]}</b>　{h(prefix + short)} <em>（{h(label)}）</em>
    <details><summary>查看论文、原文短引、署名依据与版本</summary>
    <div class="paper">{link(url, s["title"])}　{h(r["paper"].get("year"))}</div>"""
    ]
    ev = accepted[0]["fact"]["evidence"] if accepted else [r["locator"]] if r["locator"] else []
    if ev:
        frag = min(ev, key=lambda e: len(e.get("quote", "")))
        quote = " ".join(frag.get("quote", "").split())
        page = str(frag["page"])
        prefix = "" if accepted else "仅供定位，未据此判定用途。"
        out.append(f"""<blockquote>{prefix}“{h(quote[:210])}{"…" if len(quote) > 210 else ""}”
        {link(url + "#page=" + page, "PDF 第 " + page + " 页")}</blockquote>""")
    people = []
    for person in r["credentials"]:
        for d in person["distinctions"]:
            people.append(f"""{h(person["name"])}（第 {person["author_position"]} 作者，{h("、".join(person["affiliations"]))}） ·
            {link(d.get("source"), d["title"])} {h(d.get("year") or "现行名录，获衔时间未知")}
            {"（获衔晚于发表）" if d.get("after_publication") else ""}""")
    identity = "　·　".join(filter(None, ("；".join(people), relation)))
    if identity:
        out.append("<small>" + identity + "</small>")
    if not people:
        first = next(iter(r["paper"].get("authors", [])), {})
        out.append(
            "<small>书目首位作者　"
            + h(first.get("name", "未取得"))
            + "　"
            + h("、".join(first.get("affiliations") or []))
            + "</small>"
        )
    version = doc.get("source", "未获得全文")
    out.append(f"""<small>所读版本　{link(url, version)}　{h(doc.get("sha256", "")[:12])}　·　{h(r["id"])}</small>
    <details id="{h(r["id"])}"><summary>完整引文、作者与调查过程</summary>
    <p>{h(", ".join(a["name"] for a in r["paper"].get("authors", [])))}</p>""")
    out.append("<p>书目对应项　" + h((r["reference"] or {}).get("text", "未取得")) + "</p>")
    for f in sorted(r["facts"], key=lambda x: not x["high"]):
        if not f["accepted"]:
            continue
        q = f["fact"]
        out.append(f"""<section id="{h(f["id"])}"><b>{"高价值 · " if f["high"] else ""}{h(LABELS[q["intent"]])}</b>
        <small>{h(f["id"])}</small>{h(q["statement"])}""")
        for e in q["evidence"]:
            page = str(e["page"])
            out.append(
                "<blockquote>"
                + link(url + "#page=" + page, "PDF 第 " + page + " 页")
                + "　"
                + h(e["quote"])
                + "</blockquote>"
            )
        out.append("</section>")
    out.append("<details><summary>调查过程与核查状态</summary>")
    for i, t in enumerate(r["trace"], 1):
        out.append(f"""<p>{i} · {h(t["action"])} {h(t.get("query"))}　{h(t.get("gap") or t.get("coverage"))}
        · 新增片段 {int(t.get("added", 0))}　{h(t.get("errors") or "")}</p>""")
    out.append(f"""<small>提交 {s["submitted"]} 条 · 通过 {s["accepted"]} 条 · PDF SHA-256 {h(doc.get("sha256"))}</small>
    </details></details></details></div>""")
    return "".join(out)


def ecosystem_summary(root, groups, selection, cfg, notes):
    path = root / "ecosystem_impact.json"
    if not path.exists() and root.name == "main":
        path = root.parent / "ecosystem_impact.json"
    data = read(path) if path.exists() else {}
    profile = data.get("scholar_impact", {})
    verified = [c for c in data.get("cases", []) if c.get("verification_status") == "verified"]
    out = ["<h2>从论文引用到开源与产业应用</h2>"]

    def links(items):
        return "、".join(link(c["source_url"], c["title"]) for c in items)

    for _, rep, rows, _ in groups:
        cases = [c for c in verified if c.get("target_work") == rep["paper"]["title"]]
        forks = [c for c in cases if c["impact_type"] == "DIRECT_FORK"]
        models = [c for c in cases if c["source_type"] == "huggingface_model"]
        apis = [c for c in cases if c["impact_type"] == "PUBLIC_HOSTED_API"]
        if not (forks or models or apis):
            continue
        out.append("<p><b>" + h(selection(rep)[0]) + "　</b>")
        if forks:
            out.append(f"GitHub 核实 {len(forks)} 条仓库派生关系，仅凭分叉无法确认技术改进。")
        if models:
            out.append(f"Hugging Face 核实 {len(models)} 个衍生模型，包括" + links(models[:3]) + "。")
        if apis:
            out.append(
                f"另有 {len(apis)} 个公开推理接口（" + links(apis[:2]) + "），说明开发者可以直接调用模型。"
            )
        extensions = [
            r for r in rows if any(f["high"] and f["fact"]["intent"] == "extension" for f in r["facts"])
        ]
        if extensions and models:
            by_id = {r["id"]: r for r in extensions}
            example = next(
                (by_id[x["id"]] for para in notes.get("abstracts", []) for x in para if x["id"] in by_id),
                extensions[0],
            )
            out.append(
                "论文"
                + cite(example)
                + "说明了如何改造原模型，模型卡则提供了可下载的衍生成果。两类材料分别支持方法可迁移和成果可复用。"
            )
        out.append("</p><details><summary>核实来源</summary>" + links(forks + models + apis) + "</details>")
    if cfg.get("homepage") and profile.get("profile", {}).get("homepage") == cfg["homepage"]:
        stats = profile["statistics"]
        team = [c for c in profile["cases"] if c["verification_status"] == "verified"]
        projects = [c for c in team if c["impact_type"] == "LAB_PROJECT"]
        if projects:
            out.append(f"<p><b>团队开源　</b>核实 {len(projects)} 个项目，包括 " + links(projects[:2]) + "。")
            if stats.get("third_party_repository_copies"):
                out.append(
                    f"另有 {stats['third_party_repository_copies']} 个第三方仓库副本，不能据此推断实际使用规模。"
                )
            out.append("</p><details><summary>团队项目来源</summary>" + links(projects) + "</details>")
        deployments = [
            link(c["source_url"], notes.get("deployments", {}).get(c["case_id"], c["title"]))
            for c in team
            if c["impact_type"] == "PRODUCTION_DEPLOYMENT"
        ]
        if deployments:
            out.append(
                "<p><b>产业应用　</b>公开材料记录了"
                + "、".join(deployments[:2])
                + "。这些材料支持企业层面的部署判断，尚不足以将具体产品归因于上述代表作。</p>"
            )
    if len(out) == 1:
        out.append("<p>未取得可匹配的开源或产业核验材料，结论限于文献样本。</p>")
    else:
        out.append(
            "<p>综合来看，论文可定位技术继承，开源记录可追溯衍生成果，服务页面可核实调用渠道。三类证据可能涉及同一项目，不能相加作为独立采用次数。公开接口也无法证明付费规模或生产部署。</p>"
        )
    findings = []
    resource_only = []
    for _, rep, rows, _ in groups:
        intents = Counter(
            k
            for r in rows
            for k in {
                f["fact"]["intent"]
                for f in r["facts"]
                if f["high"] or (f["accepted"] and f["fact"]["intent"] == "resource")
            }
        )
        if intents.get("resource") and len(intents) == 1:
            resource_only.append(h(selection(rep)[0]))
        if intents:
            findings.append(
                h(selection(rep)[0])
                + "："
                + "、".join(
                    f"{h(LABELS[k])}（{v} 篇）"
                    for k, v in sorted(intents.items(), key=lambda item: (-item[1], item[0]))
                )
            )
    if len(findings) > 1:
        out.append("<p><b>跨作品比较　</b>" + "；".join(findings) + "。同一论文可有多种用途。")
        if resource_only:
            out.append(
                "其中，"
                + "、".join(resource_only)
                + " 的贡献体现在提供实验资源。按资源使用核查可进一步识别数据集在训练和评测中的作用。"
            )
        out.append("</p>")
    return "".join(out)


def generate(root, output=None, focus="", notes=None, check=False):
    root = Path(root)
    dest = Path(output or root / "scholar-report")
    snapshot = (
        read(root / "records.json")
        if (root / "records.json").is_file() and not (root / "scope.json").exists()
        else None
    )
    spec = snapshot["scope"] if snapshot else read(root / "scope.json")
    cfg = spec["scope"]
    cov = read(root / "coverage.json")
    reps = snapshot["representatives"] if snapshot else read(root / "representatives.json")
    scholar = read(root / "scholar.json")
    records = snapshot["records"] if snapshot else collect(root)
    if check:
        verify(root, records)
    notes = read(Path(notes)) if notes else {}
    # Optional editorial notes must cite a verified fact. They never enter investigation.
    index = {f["id"]: f for r in records for f in r["facts"] if f["accepted"]}
    if set(notes.get("entries", {})) - {r["id"] for r in records}:
        raise ValueError("逐条解读与本次调查不匹配")
    for item in notes.get("sections", []):
        if not item["refs"] or any(key not in index for key in item["refs"]):
            raise ValueError("解读缺少匹配的已复核证据")
    name = cfg.get("scholar_zh") or cfg["scholar"]
    groups = []
    for i, rep in enumerate(reps, 1):
        rows = [r for r in records if r["summary"]["id"].startswith(f"{i}-")]
        work = cov["per_work"][i - 1]
        if len(rows) != work["attempted"] or work["title"] != rep["paper"]["title"]:
            raise ValueError("代表作与覆盖统计不匹配")
        groups.append((i, rep, rows, work))
    groups.sort(key=lambda g: -sum(bool(r["summary"]["grade"]) for r in g[2]))
    if focus:
        groups.sort(key=lambda g: focus.casefold() not in g[1]["paper"]["title"].casefold())
        if focus.casefold() not in groups[0][1]["paper"]["title"].casefold():
            raise ValueError("找不到重点代表作")
    ordered = [
        r for _, _, rows, _ in groups for r in sorted(rows, key=lambda x: x["summary"]["grade"] or "Z")
    ]
    for n, r in enumerate(ordered, 1):
        r["report_high"] = report_high(r)
        r["number"] = f"E{n:02d}"
        r["comment"] = notes.get("entries", {}).get(r["id"], "")

    def selection(rep):
        paper = rep["paper"]
        return notes.get("selection", {}).get(paper.get("openalex_id")) or (
            paper["title"],
            rep.get("reason") or "按发表记录筛选",
            "",
        )

    top = [r for r in records if report_high(r)]
    extra = sum(not r["summary"]["grade"] for r in top)
    extra_text = f"，另有 {extra} 条因知名学者署名入选" if extra else ""
    title = h(name) + "学术影响力调研报告"
    out = [
        f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title}</title><style>{STYLE}</style><body><main id="top">
    <header>ScholarLens　 /　 {cfg["from_year"]} — {cfg["to_year"]}</header>
    <h1>{title}</h1><p>{h(cfg.get("institution_zh") or cfg.get("institution"))}　{link(cfg.get("homepage"), "学者主页")}
    {link(scholar.get("author"), "作者档案")}</p>
    <div class="lead">从 {len(read(root / "publications.json")) if (root / "publications.json").exists() else scholar.get("publication_count", "已获取的")} 条发表记录中选取 {len(reps)} 篇代表作。
    正式调查 {len(records)} 条后续引用关系，取得 {cov["distinct_pdf_hashes"]} 份不同全文，定位 {cov["body_located"]} 条正文引用。
    共筛出 {len(top)} 条高价值引用，其中 {sum(bool(r["summary"]["grade"]) for r in top)} 条有直接采用、扩展或明确正评证据{extra_text}。</div>
    <p>论文证据与开源、产业材料分别统计。入选样本优先覆盖具体使用和评价，不能用样本比例推算全部引用的质量。</p>
    <h2>调查范围与筛选</h2><p>以机构、主页和发表记录消歧。{("按研究方向分别筛选，结合主题匹配、摘要贡献、引用信号与公开材料。" if cfg.get("directions") else "根据调查范围和选文记录确定代表作。")}
    合并同一工作的版本后，按技术使用、明确评价、证据质量与学者线索排序。表中依次为去重线索、进入排序的候选、正式调查关系和高价值关系。</p>
    <table><tr><th>代表作</th><th>筛选角度</th><th>线索</th><th>排序</th><th>调查</th><th>高价值</th></tr>"""
    ]
    for i, rep, rows, w in groups:
        out.append(f"""<tr><td><a href="#w{i}">{h(selection(rep)[0])}</a></td><td>{h(selection(rep)[1])}</td><td>{w["pool"]}</td><td>{w["ranked"]}</td>
        <td>{len(rows)}</td><td>{sum(map(report_high, rows))}</td></tr>""")
    out.append(
        """</table><p>每个代表作与引用工作组合只计一次。重点核查两类影响：<b>被领域知名学者正向引用</b>，以及<b>获得明确正面评价或被后续研究直接采用与扩展</b>。</p>"""
    )
    if cfg.get("directions") and notes.get("selection"):
        out.append(
            "<p>代表作及其研究方向为"
            + "、".join(h(selection(rep)[0]) + "（" + h(rep["reason"]) + "）" for _, rep, _, _ in groups)
            + "。</p>"
        )
    for pos, (i, rep, rows, w) in enumerate(groups, 1):
        paper = rep["paper"]
        alias, _, contribution = selection(rep)
        by_id = {r["id"]: r for r in rows}
        abstract = [x for para in notes.get("abstracts", []) for x in para if x["id"] in by_id]
        preferred = {x["id"] for x in abstract}

        def rank(r):
            return (
                not r["summary"]["grade"],
                not r["credentials"],
                "资源复用" not in r["summary"]["intents"] and not r["summary"]["grade"],
                r["id"] not in preferred,
                r["number"],
            )

        ranked = sorted(rows, key=rank)
        chosen = [
            r for r in ranked if r["summary"]["grade"] or r["credentials"] or category(r) == "资源复用"
        ][:3] or ranked[:1]
        high = [r for r in rows if report_high(r)]
        counts = Counter(
            k for r in high for k in sorted({LABELS[f["fact"]["intent"]] for f in r["facts"] if f["high"]})
        )
        people = sum(bool(r["credentials"]) for r in high)
        stats = "、".join(f"{k} {v} 篇" for k, v in counts.items())
        findings = [f"高价值引用 {len(high)} 篇"] if high else []
        if people == len(high) and people:
            findings[0] += "，均有知名学者署名"
        elif people:
            findings.append(f"其中知名学者署名 {people} 篇")
        if stats:
            findings.append(stats + "（用途可重叠）")
        overview = "，".join(findings)
        out.append(f"""<h2 id="w{i}">{pos}　{h(alias)}</h2>
        <div class="paper">{link("https://doi.org/" + paper["doi"] if paper.get("doi") else paper.get("openalex_id"), paper["title"])}</div>
        <p>{h(contribution)}核查 {len(rows)} 篇，取得 {sum(bool(r["pdf"]) for r in rows)} 篇全文，
        定位 {w["body_located"]} 篇正文引用。<b>{overview}{"。" if overview else ""}</b></p>""")
        out.extend(case(r) for r in chosen)
        rest = [r for r in rows if r not in chosen]
        if rest:
            breakdown = Counter(map(category, rest))
            out.append(
                "<p>其余 "
                + str(len(rest))
                + " 篇按主要用途归类："
                + "；".join(f"{k} {v} 篇" for k, v in breakdown.items())
                + "。</p>"
            )
            out.append('<details class="archive"><summary>查阅其余证据及调查轨迹</summary>')
            out.extend(case(r) for r in sorted(rest, key=lambda r: r["number"]))
            out.append("</details>")
        out.append("<details><summary>选文记录、独立性与补充分析</summary>")
        src = root / f"focus-{i}.json"
        choice = read(src)["rows"][0] if src.exists() else {}
        out.append("<p>" + h(choice.get("model_reason") or rep.get("reason")) + "</p>")
        if any(r["summary"]["independence"] == "INDEPENDENT" for r in high):
            out.append(
                f"<p>高价值引用中，系统判为独立的有 {sum(r['summary']['independence'] == 'INDEPENDENT' for r in high)} 篇。未知关系不推定为独立。</p>"
            )
        for item in notes.get("sections", []):
            if item["refs"][0].rsplit("-", 1)[0] not in {r["id"] for r in rows}:
                continue
            links = []
            for key in item["refs"]:
                fact = index[key]["fact"]
                number = next(r["number"] for r in rows if r["id"] == key.rsplit("-", 1)[0])
                links.append(
                    f"""<a href="#{h(key)}">[{number}] · {h(LABELS[fact["intent"]])} · 第 {h(fact["evidence"][0]["page"])} 页</a>"""
                )
            out.append(
                f"""<article><h3>{h(item["heading"])}</h3><p>{h(item["text"])}</p>{"　".join(links)}</article>"""
            )
        out.append("</details>")
        if abstract:
            closing = "".join(h(x["text"]) + cite(by_id[x["id"]]) + "。" for x in abstract[:3])
        else:
            resources = sum(category(r) == "资源复用" for r in rows)
            closing = "已核实的贡献包括" + stats + "。" if stats else ""
            if resources:
                closing += f"另有 {resources} 篇涉及资源复用，单独统计。"
            if chosen:
                closing += "相关证据见" + "、".join(map(cite, chosen)) + "。"
        out.append("<article><b>影响摘要　</b>" + closing + "</article>")

    synthesis = ecosystem_summary(root, groups, selection, cfg, notes)
    out.append(f"""{synthesis}</main>
    <script>function reveal(){{let n=document.getElementById(location.hash.slice(1));if(!n)return;
    for(let x=n;x;x=x.parentElement)if(x.tagName==='DETAILS')x.open=true;n.scrollIntoView()}}
    onhashchange=reveal;reveal();</script></body></html>""")
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "records.json").write_text(
        json.dumps(dict(scope=spec, representatives=reps, records=records), ensure_ascii=False, indent=2),
        encoding="utf8",
    )
    path = dest / "report.html"
    path.write_text("".join(out), encoding="utf8")
    return path


STYLE = """
body{margin:0;background:white;color:#222831;font:16px/1.85 'Microsoft YaHei',sans-serif}
main{max-width:820px;margin:auto;padding:5vw;overflow-wrap:anywhere}
header,small,a,b{color:#25496b}header{letter-spacing:2px;border-bottom:2px solid;padding-bottom:16px}
h1,h2{font-family:Georgia,'SimSun',serif;line-height:1.4}h1{font-size:clamp(28px,5vw,44px)}
h2{margin-top:48px;border-top:1px solid #acbdb8;padding-top:22px}
a{text-underline-offset:4px}table{width:100%;border-collapse:collapse;background:white}
th,td{text-align:left;padding:10px;border-bottom:1px solid #d8e3df}th{white-space:nowrap}
.lead,article{margin:18px 0;text-align:justify}
article{border-left:2px solid #25496b;padding-left:14px}article h3{margin:0}details{margin:8px 0;padding:0;color:#394857}
summary{cursor:pointer;font-size:14px;color:#365675}
.record{border-top:1px solid #d4d9de;padding:9px 0;break-inside:auto}
.record:target{border-top:2px solid #243f56}
.paper{font:italic 16px/1.5 Georgia,serif;margin:6px 0}
em{font-style:normal;font-size:14px;color:#4b5963}
p{margin:12px 0}article a{font-size:14px}a{text-decoration:none}a:hover{text-decoration:underline}
small{color:#566370}h3{margin-top:26px}small{display:block;font-size:13px;font-weight:normal}
blockquote{margin:12px 0;padding:12px 18px;border-left:2px solid #bbc6cf;font:16px/1.6 Georgia,serif}
section{border-top:1px solid #ddd;padding:15px 0}section:target{background:#fff3cc}
@media(max-width:600px){table{font-size:12px}td,th{padding:4px}details{padding:10px}}
@media print{details{display:none}.record,p{break-inside:avoid}.record{padding:5px 0}h1{font-size:23pt;margin:10px 0}h2{font-size:15pt;margin:16px 0 6px;padding-top:9px}p,article,.lead{margin:5px 0}td,th{padding:5px}body{background:white;font-size:10.5pt;line-height:1.49}main{padding:0}summary,h2,h3{break-after:avoid}article{break-inside:avoid}}
"""

if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--focus", default="")
    cli.add_argument("--notes", type=Path)
    cli.add_argument("--check", action="store_true")
    print(generate(**vars(cli.parse_args())))
