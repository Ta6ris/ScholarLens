import json
from pathlib import Path
import sys
from .store import Store


def run(name):
    folder = Path("outputs") / name
    store = Store(Path("data"), name)
    if not store.events("analysis_stop"):
        raise RuntimeError("Finish the main investigation before replay")
    groups = [json.loads((folder / (key + ".json")).read_text(encoding="utf8")) for key in ("holdout","ablation")]
    if (folder / "paired.json").exists():
        groups.append(json.loads((folder / "paired.json").read_text(encoding="utf8")))
    evidence,_ = store.read_evidence()
    actions = {}
    for e in store.events("gap_tool"):
        if e["evidence_id"] in evidence:
            actions.setdefault(e["tool"],set()).add(e["evidence_id"])
    if actions:
        rows=[]
        for k,title in [("nearby_paragraphs","相邻段落"),("full_document","全文检索"),("feedback_review","反馈后扩读")]:
            ids=actions.get(k,set())
            rows.append([title,len(ids),sum(bool(evidence[i].findings) for i in ids),
                         sum(not evidence[i].findings for i in ids)])
        groups.insert(0,dict(name="智能体补证路径",columns=["动作","涉及关系","最终有合格证据","用途仍未核实"],rows=rows,
                note="按关系去重。同一关系可触发多个动作，最终有证据并不表示由该动作单独带来。"))
    feedback = set()
    accepted = {}
    for event in store.events():
        key=event.get("evidence_id")
        if key not in evidence:
            continue
        if event["event"]=="gap_tool" and event["tool"]=="feedback_review":
            feedback.add(key)
        if event["event"]=="model_validation":
            for check in event["checks"]:
                if check.get("result")=="accepted":
                    accepted.setdefault((key,check["span_id"],check["kind"]),key in feedback)
    kept = {k for k,e in evidence.items() for f in e.findings if f.source=="llm" and
            accepted.get((k,f.span_id,f.label.function))}
    if feedback:
        groups.insert(1,dict(name="补读后首次通过并保留的判断",note=f"共 {len(feedback)} 条关系触发反馈复查。以下 {len(kept)} 条至少有一项模型判断在复查阶段首次通过且最终保留。试查已有相同判断的不重复计算。该统计不能证明因果关系。",
               columns=["关系","论文","保留的判断"],rows=[[k,evidence[k].citing.title,
                "、".join(sorted({f.label.value for f in evidence[k].findings if f.source=="llm" and
                               accepted.get((k,f.span_id,f.label.function))}))] for k in sorted(kept)]))
    paired = next((g for g in groups if g["name"]=="固定样本配对复核"),None)
    if paired:
        from .high_value import POSITIVE
        transitions=[]
        for n in range(1,len(paired["rows"])):
            pairs=[(d["cells"][n-1],d["cells"][n]) for d in paired["details"]]
            pos=lambda cell:any(f["label"] in POSITIVE for f in cell)
            transitions.append([paired["rows"][n][0],sum(not a and bool(b) for a,b in pairs),
                                sum(bool(a) and not b for a,b in pairs),sum(not pos(a) and pos(b) for a,b in pairs),
                                sum(pos(a) and not pos(b) for a,b in pairs)])
        groups.insert(1,dict(name="同一引用的判断变化",columns=["与上一组比较","新增合格","失去合格","新增正向","移出正向"],
                         rows=transitions,note="只比较模型输出变化。正向候选需另行核对作者重合和身份，不能直接等同于正确结果。"))
    if (folder / "initial_coverage.json").exists():
        rows = []
        for title, file in [("首轮","initial_coverage"),("补查与复核后","coverage")]:
            data = json.loads((folder / (file + ".json")).read_text(encoding="utf8"))
            rows.append([title, data["attempted"], data["distinct_pdf_hashes"], data["pdf_obtained"],
                         data["body_located"], data["status"]["VERIFIED"], data["high_value"]["distinct_papers"]])
        groups.append(dict(name="补查前后", columns=["阶段","关系","独立 PDF","全文关系","定位","核实用途","正向论文"],
                           note="同一批关系。补查包含迟到全文、定位复查与正向证据复核，不单独归因于任一因素。",rows=rows))
    if (folder / "faults.json").is_file():
        groups.append(json.loads((folder / "faults.json").read_text(encoding="utf8")))
    audits = store.events("attribution_check")
    if audits:
        groups.append(dict(name="正向归属复核", note="使用同一模型隐藏初判标签和理由后重判，独立提示不代表独立人工标注。点击关系编号可回查。",
                           columns=["关系","初判","结果","依据"],rows=[
                               [a["evidence_id"],a["finding"]["label"],"保留" if a["approved"] else "移出",a["reason"]] for a in audits]))
    if (folder/"pending.json").exists():
        pending=json.loads((folder/"pending.json").read_text(encoding="utf8"))
        groups.insert(0,dict(name="实验完成情况",note=pending["status"],columns=["阶段","待补关系","处理方式"],
                 rows=[["正式补查",len(pending["main"]),"保留已取得的原文"],["五组配对",len(pending["paired"]),"只汇总五组完整的关系"]]))
    totals = []
    by_model = []
    for label, prefix in [("试查、正式及补查",""), ("语义消融","ablation-"), ("选文对照","holdout-"), ("配对复核","paired-")]:
        db = Store(Path("data"), prefix + name)
        events = db.events("llm")
        for model in sorted({e["model"] for e in events}):
            calls=[e for e in events if e["model"]==model]
            by_model.append([label,model,len(calls),sum(e["result"]=="parsed" for e in calls),
                             sum(e.get("usage",{}).get("total_tokens",0) for e in calls)])
        totals.append([label,len(events),sum(e["result"]=="parsed" for e in events),
                       sum(e.get("usage",{}).get("total_tokens",0) for e in events),
                       round(sum(e.get("seconds",0) for e in events),1)])
        db.close()
    groups.insert(1,dict(name="按模型核对请求",columns=["阶段","模型","请求","解析成功","总 token"],rows=by_model,
                         note="按请求日志分列，含失败重试。缓存复用不重复统计。不同模型处理的样本不同，不能用于比较模型优劣。"))
    groups.append(dict(name="模型消耗",columns=["任务","请求","解析成功","总 token","累计请求秒"],rows=totals,
                       note="按运行编号累计实际请求，缓存命中不重复计费。时长不含下载和限流等待。"))
    (folder / "experiments.json").write_text(json.dumps({"groups":groups}, ensure_ascii=False, indent=2),encoding="utf8")


if __name__ == "__main__":
    run(sys.argv[1])
