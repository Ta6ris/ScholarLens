"""Offline V7 reporting. Never import this module in the selection loop."""
from collections import Counter
import random
import hashlib
from .v7 import lines, read, save, write_csv, TARGETS, Paper, Evidence, identical, collect_high_value, digest
from .models import same_paper

RESOURCE={"DATASET_REUSE","CODE_REUSE","MODEL_REUSE","PROTOCOL_REUSE","COMPONENT_REUSE","BASELINE_RETRAINING"}


def evaluate(row):
    if "evidence" not in row:
        assert not row["B"] and not row["A"] and not row["claims"]
        return
    e=Evidence.model_validate(row["evidence"])
    assert e.evidence_id==row["eid"] and row["map"] is not None
    cases=collect_high_value({e.evidence_id:e},row["profiles"])
    assert [c.model_dump(mode="json") for c in cases]==row["cases"]
    assert bool(cases)==row["B"] and any(c.case_id.startswith("A-") for c in cases)==row["A"]
    for c in row["claims"]:
        assert c["verification_status"]=="VERIFIED" and c["anchor_id"] in c["supporting_evidence_ids"]
        assert all(f["document_id"]==e.document.sha256 for f in c["evidence_fragments"])
    for case in cases:
        assert case.pdf_sha256==e.document.sha256
        assert set(case.supporting_finding_ids).issubset({q.get("finding_id") for q in row["claims"]})


def sensitivity(data):
    """Budget 3 legacy has 1/0/2 slots. This is selection-only, no extra deep reads."""
    from .discovery import domain
    target=Paper.model_validate(data["target"])
    pool=data["pool"].copy()
    if len(pool)<3:
        return []
    first=max(pool,key=lambda x:(x["paper"]["cited_by_count"] or -1,Paper.model_validate(x["paper"]).key))
    pool.remove(first)
    def order(x):
        p=Paper.model_validate(x["paper"])
        return (bool(p.pdf_links or p.arxiv_id or p.doi.startswith(("10.18653/","10.21437/"))),
                domain(p)==domain(target),p.cited_by_count or -1,p.key)
    second=max(pool,key=order)
    pool.remove(second)
    pool.sort(key=lambda x:Paper.model_validate(x["paper"]).key)
    random.Random(42+int(hashlib.sha256(target.key.encode()).hexdigest()[:12],16)).shuffle(pool)
    return [x["id"] for x in [first,second,pool[0]]]


def count(rs,key):
    return sum(bool(r.get(key)) for r in rs)


def metrics(b,rs,ledger):
    key=b["key"]
    name=b["name"]
    shared=len(b["initial"])
    extra=rs[shared:]
    tags={key+"/"+name}
    if shared:
        tags.add(key+"/M2")
    selection=[q for q in ledger if q["tag"] in tags and not q["relation"]]
    calls=sum(r["cost"].get("model",0) for r in rs)+sum(q["kind"]=="model" for q in selection)
    material=[q for q in ledger if q["tag"]==key+"/discovery" or q["tag"]==key+"/check"
              or (name!="M0" and q["tag"]==key+"/preview")]
    http=sum(r["cost"].get("http",0) for r in rs)+sum(q["kind"]=="http" for q in selection+material)
    reasons=Counter(r["stop"] for r in rs)
    return dict(key=key,method=name,order=[r["id"] for r in rs],selected=len(rs)+len(b["pending"]),
        launched=len(rs),unspent=(6 if shared or name=="Auto" else 3)-len(rs),
        pdf=sum("evidence" in r for r in rs),visible=sum(r.get("visible") is True for r in rs),
        located=sum(bool(r.get("evidence",{}).get("excerpts")) for r in rs),
        accepted=sum(bool(r["claims"]) for r in rs),facts=sum(len(r["claims"]) for r in rs),
        finished=reasons["FINISHED"],stop=reasons,B=count(rs,"B"),A=count(rs,"A"),
        hit=any(r["B"] for r in rs),first=next((i for i,r in enumerate(rs,1) if r["B"]),None),
        independent_B=sum(r["B"] and r["independent"] for r in rs),
        resource=sum(any(c["kind"] in RESOURCE for c in r["claims"]) for r in rs),
        extra_resource=sum(any(c["kind"] in RESOURCE for c in r["claims"]) for r in extra),
        new_B=count(extra,"B"),new_A=count(extra,"A"),
        external_B=sum(r["B"] and r["origin"]=="external" for r in extra),
        external_read=sum(r["origin"]=="external" for r in extra),
        new_independent=sum(r["independent"] for r in extra),
        extra_calls=sum(r["cost"].get("model",0) for r in extra)+sum(
            q["tag"]==key+"/"+name and q["kind"]=="model" for q in selection),
        decision_calls=sum(q["kind"]=="model" for q in selection),logical_model=calls,
        http_debits=http,per_B=round(calls/count(rs,"B"),2) if count(rs,"B") else None,
        reader_seconds=round(sum(r["seconds"] for r in rs),2),termination=b["stop"] or "fixed_batch")


def report(root):
    ledger=lines(root/"requests.jsonl")
    relations={f.stem:read(f) for f in (root/"relations").glob("*.json")}
    for r in relations.values():
        evaluate(r)
    costs=Counter(x["kind"] for x in ledger)
    assert costs["model"]<=180 and costs["http"]<=600 and len(relations)<=45
    assert max(Counter(x["relation"] for x in ledger if x["kind"]=="model" and x["relation"]).values(),default=0)<=12
    table,flow,review,log=[],[],[],[]
    doc=["# ScholarLens V7 调研摘要","","仅统计获系统接纳且能绑定原文的事实。署名不等于作者个人评价。"]
    for t in read(TARGETS):
        key=t["key"]
        path=root/(key+"-preview.json")
        if not path.exists():
            continue
        data=read(path)
        assert all(not identical(Paper.model_validate(v),Paper.model_validate(x["paper"]))
            for x in data["pool"] for v in data["versions"])
        doc.extend(["",f"## {key}","",t["title"],"",f"DOI {t['doi']}。题录 {len(data['pool'])} 条，预览 {len(data['ranking'])} 条。"])
        picks={}
        extras={}
        for name in ("M0","M1","M2","Fixed","Adaptive","Auto"):
            path=root/(key+"-"+name+".json")
            if not path.exists():
                continue
            b=read(path)
            rs=[relations[i] for i in b["initial"]+b["read"]]
            assert len({r["id"] for r in rs})==len(rs)
            m=metrics(b,rs,ledger)
            m["sensitivity111"]=sensitivity(data) if name=="M0" else []
            table.append(m)
            picks[name]=m["order"]
            extras.update({x["id"]:x for x in b["extra"]})
            for n,a in enumerate(b["actions"]):
                log.append(dict(key=key,method=name,step=n+1,**a))
        rows=[r for r in relations.values() if r["key"]==key]
        assert len(rows)<=15
        if not count(rows,"B"):
            doc.append("\n本轮未接纳严格正向证据。")
        for r in sorted(rows,key=lambda r:r["id"]):
            if r["B"]:
                doc.extend(["",f"### {r['id']} · {r['title']}","",
                   f"{r['eid']} · {r['status']} · {r['stop']} · [全文]({r['evidence']['document']['url']})"])
                for c in r["cases"]:
                    if c["case_id"].startswith("B-"):
                        doc.extend(["",f"- 第 {c['page']} 页，{c['case_id']}，{'、'.join(c['impact_types'])}","","> "+c["evidence_span"].replace("\n"," ")])
            if r["B"] or len([m for m,ids in picks.items() if r["id"] in ids])==1:
                review.append(dict(priority=1 if r["B"] else 2,key=key,id=r["id"],title=r["title"],reason="positive" if r["B"] else "difference"))
        shown={i for event in log if event["key"]==key for i in event["shown"]}
        for x in data["pool"]+list(extras.values()):
            i=x["id"]
            selected=[m for m,ids in picks.items() if i in ids]
            hits=[r for r in rows if r["id"]==i]
            loss=("retained" if count(hits,"B") else "reader:"+hits[0]["stage"] if hits else
                  "not_selected" if i in shown else "not_shown" if "tier" in x else "not_previewed")
            flow.append(dict(key=key,id=i,title=x["paper"]["title"],sources=x["sources"],
                metadata_rank=data["order"].index(i)+1 if i in data["order"] else None,
                rule_rank=data["ranking"].index(i)+1 if i in data["ranking"] else None,
                displayed=i in shown,selected=selected,loss=loss))
        for i in random.Random(42).sample(data["order"][12:],min(2,len(data["order"][12:]))):
            review.append(dict(priority=3,key=key,id=i,title=next(x["paper"]["title"] for x in data["pool"] if x["id"]==i),reason="random low rank"))
    write_csv(root/"candidates.csv",flow)
    write_csv(root/"review_queue.csv",sorted(review,key=lambda x:x["priority"]))
    write_csv(root/"groups.csv",table)
    save(root/"decisions.json",log)
    save(root/"metrics.json",dict(physical=costs,unique=len(relations),B=count(list(relations.values()),"B"),groups=table))
    (root/"report.md").write_text("\n".join(doc)+"\n","utf8")
    if all((root/(t["key"]+"-Adaptive.json")).exists() for t in read(TARGETS)) and all(
            b["stop"] and not b["pending"] for b in [read(f) for f in root.glob("*-Adaptive.json")]):
        archive(root,relations,table,flow)
    print(dict(costs),len(relations),[(m["key"],m["method"],m["B"]) for m in table])



def retention(root,prior_name,prior,records,flow):
    """Offline only. Use both ends of a relation, with unknown ground truth elsewhere."""
    cases={x["evidence_id"] for x in read(prior/"high_value_evidence.json")
           if x["evidence_type"]=="SUBSTANTIVE_POSITIVE_IMPACT"}
    out=[]
    for row in read(prior/"evidence.json"):
        if row["evidence_id"] not in cases:
            continue
        target=Paper.model_validate(row["target"])
        cited=Paper.model_validate(row["citing"])
        for path in root.glob("*-preview.json"):
            d=read(path)
            if not same_paper(target,Paper.model_validate(d["target"])):
                continue
            candidates=[x for x in d["pool"] if same_paper(cited,Paper.model_validate(x["paper"]))]
            state="not_in_snapshot"
            info={}
            if len(candidates)==1:
                x=candidates[0]
                info=next(f for f in flow if f["id"]==x["id"] and f["key"]==d["key"])
                state=info["loss"]
            elif len(candidates)>1:
                state="ambiguous"
            out.append(dict(prior=prior_name,target=d["key"],old_id=row["evidence_id"],title=cited.title,
                     candidate=info.get("id",""),rank=info.get("rule_rank"),shown=info.get("displayed",False),
                     groups=info.get("selected",[]),state=state))
    return out


def archive(root,relations,table,flow):
    manifest={}
    for path in list(root.glob("*-snapshot.json"))+list(root.glob("*-preview.json"))+list((root/"relations").glob("*.json")):
        manifest[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
    for item in table:
        name=item["key"]+"-"+item["method"]+".json"
        manifest[name]=hashlib.sha256((root/name).read_bytes()).hexdigest()
    if (root/"freeze.json").exists():
        assert read(root/"freeze.json")==manifest, "frozen inputs or results changed"
    else:
        save(root/"freeze.json",manifest)
    checks=[]
    for t in read(TARGETS):
        key=t["key"]
        data=read(root/(key+"-preview.json"))
        groups={g["method"]:g for g in table if g["key"]==key}
        rows=[x for x in relations.values() if x["key"]==key]
        prefix=groups["M2"]["order"]
        assert all(groups[k]["order"][:len(prefix)]==prefix for k in ("Fixed","Adaptive"))
        assert all(len(row["steps"])<=8 and row.get("visible") is not False for row in rows)
        checks.append(dict(key=key,raw_scanned=len(data["raw"]),canonical=len(data["pool"]),
            preview=len(data["ranking"]),displayed=len({q["id"] for q in flow if q["key"]==key and q["displayed"]}),
            unique=len(rows),pdf=sum("evidence" in row for row in rows),visible=count(rows,"visible"),
            accepted=sum(bool(r["claims"]) for r in rows),finished=sum(r["stop"]=="FINISHED" for r in rows),
            B=count(rows,"B"),A=count(rows,"A"),reported=count(rows,"B")))
    write_csv(root/"funnel.csv",checks)
    history=[]
    for label,path in (("V6.7","kaiyu-v67-main-3"),("V6.8","kaiyu-v68-main-3"),("H5","kaiyu-deepseek-h5"),
                       ("V5","kaiyu-v5-top5-all-20261217")):
        prior=root.parent/path
        if (prior/"evidence.json").exists():
            history.extend(retention(root,label,prior,relations,flow))
    write_csv(root/"history.csv",history)
    chains=["# 逐关系证据与裁决",""]
    for r in sorted(relations.values(),key=lambda r:(r["key"],r["id"])):
        key,i=r["key"],r["id"]
        chains.extend([f"## {key} {i} · {r['title']}","",r["eid"]+" · "+r["stop"]+" · "+r["stage"],""])
        for event in read(root/"decisions.json"):
            a=event["action"]
            if event["key"]==key and i in a.get("ids",[]):
                chains.append(f"- {event['method']} 选文依据 {a['reason']}")
        chains.append("")
        for s in r["snippets"]:
            chains.append(f"- 预览 p.{s['page']} {s['section']} · {s['span_id']} · 首屏可见 {s['span_id'] in r['shown']}")
            chains.append("> "+s["text"].replace("\n"," "))
        chains.append("")
        for n,s in enumerate(r["steps"],1):
            chains.append(f"- 第 {n} 步 {s['action']} {s.get('where','')}。{s.get('question','')[:200]} {s.get('errors',[])}")
        if not r["claims"]:
            chains.append("- 未接纳主张。")
        for c in r["claims"]:
            chains.extend(["",f"- {c['kind']} p.{c['page']} · {c['claim_id']} · {c['anchor_id']}",
                           "> "+c["proof"].replace("\n"," ")])
        chains.extend(["",f"严格 B {r['B']}，A {r['A']}，独立性 {r['status']}。待核问题 {str(r['issues'][-2:])[:400]}",""])
    (root/"chains.md").write_text("\n".join(chains),"utf8")
