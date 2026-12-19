"""Offline matched audit. Compare the same relation, PDF, ordered input and identity snapshot."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from citationscope.v7 import read,save,lines,digest,write_csv

root=Path("outputs/v87-main-01")
old=Path("outputs/v86-main-01")
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
def relations(p):
    paths=list((p/"relations").glob("*.json"))
    rs=[read(f) for f in paths]
    by={(r["key"],r["id"]):r for r in rs}
    assert len(by)==len(rs)
    return by
def kinds(r):
    return sorted(set(q["kind"] for q in r["claims"])-{"BACKGROUND_MENTION"})
def positive(r):
    return sorted({x for c in r["cases"] for x in c["impact_types"]})
def legacy(r):
    if r["stop"] not in ("FINISHED","PARTIAL"):
        return r["stop"]
    s=r["steps"][-1]
    return "PARTIAL" if s.get("legacy_errors",s["errors"]) else "FINISHED"
def metrics(group):
    return dict(stops=Counter(x["stop"] for x in group),legacy=Counter(legacy(x) for x in group),
        A=sum(x["A"] for x in group),B=sum(x["B"] for x in group),
        independent=Counter(x["status"] for x in group if x["B"]),
        classified=sum(x["stage"]=="classified" for x in group),substantive=sum(bool(kinds(x))for x in group),
        steps=sum(len(x["steps"])for x in group),
        no_gain=sum(not s["new"] and not s["related"] for r in group for s in r["steps"] if s.get("actual")),
        errors=Counter(e for r in group for s in r["steps"] for e in s["errors"]),
        resolved=Counter(a["decision"]for r in group for s in r["steps"]for a in s.get("resolved",{}).values()))
def main():
    for name,h in read(old/"freeze.json").items():
        assert sha(old/name)==h
    previous=relations(old)
    current=relations(root)
    selection=read(root/"selection.json")
    parent=read(old/"selection.json")
    assert digest(parent)==selection["parent"]
    identities=read(root/"identity.json")
    assert digest(identities)==read(root/"identity-freeze.json")["identity"]
    ordered=[(k,i) for k,t in selection["targets"].items() for i in t["selected"]]
    assert len(ordered)==20*len(selection['targets']) and set(current)==set(ordered)
    summary={}
    rows=[]
    notes=[f"# V{selection['config']['version']} paired investigation records",""]
    for k,scope in selection["targets"].items():
        assert parent["targets"][k]==scope
        a=[previous[k,i]for i in scope["selected"]]
        b=[current[k,i]for i in scope["selected"]]
        summary[k]=dict(previous=metrics(a),current=metrics(b))
        for n,(x,y)in enumerate(zip(a,b),1):
            doc=y["evidence"]["document"]
            assert x["eid"]==y["eid"] and x["evidence"]["document"]["sha256"]==doc["sha256"]==sha(Path("data")/doc["file"])
            assert x["profiles"]==y["profiles"]==identities[y["eid"]]["people"]
            assert not y["A"] or (y["B"] and y["profiles"])
            spans={z["span_id"]:z for z in y["evidence"]["excerpts"]}
            for q in y["claims"]:
                span=spans[q["anchor_id"]]
                assert q["proof"] in span["quote"] and any(m and m in q["proof"] for m in span["anchor"].split("; "))
            for c in y["cases"]:
                s=spans[c["span_id"]]
                assert c["pdf_sha256"]==doc["sha256"] and c["evidence_span"] in s["quote"]
                assert not s["marker_grouped"] and s["location"]=="body"
            file="relations/"+y["fp"]+".json"
            rows.append(dict(target=k,rank=n,id=y["id"],title=y["title"],old_A=x["A"],A=y["A"],old_B=x["B"],B=y["B"],
                old_types=positive(x),types=positive(y),old_stop=x["stop"],legacy=legacy(y),stop=y["stop"],
                old_steps=len(x["steps"]),steps=len(y["steps"]),old_facts=kinds(x),facts=kinds(y),
                independence=y["status"],authors=[p["name"] for p in y["profiles"]],pdf=doc["url"],file=file))
            notes.extend([f"## {k} {n} · {y['id']} · [{y['title']}]({doc['url']})","",
                f"{x['stop']} → {y['stop']} · legacy {legacy(y)} · B {x['B']} → {y['B']} · A {y['A']} · {y['status']} · [JSON]({file})",""])
            for i,s in enumerate(y["steps"],1):
                notes.append(f"- {i}. {s.get('where') or s['action']} · {s.get('question','')} · saved {len(s.get('new', []))} · {s['errors']}")
                if s.get("resolved"):
                    notes.append("  - "+str(s["resolved"]))
            for q in y["claims"]:
                notes.extend(["",f"**{q['kind']}** (p. {q['page']}) {q['statement']}","","> "+q["proof"],""])
    requests=lines(root/"requests.jsonl")
    usage=lines(root/"usage.jsonl")
    assert {r["fp"]for r in current.values()}=={q["relation"]for q in requests}
    assert all(x["model"]==selection["config"]["model"] for x in usage)
    summary["usage"]=dict(calls=len(requests),responses=len(usage),tokens=sum(x["usage"]["total_tokens"]for x in usage))
    write_csv(root/"paired.csv",rows)
    save(root/"summary.json",summary)
    (root/"chains.md").write_text("\n".join(notes),encoding="utf8")
    hashes={str(f.relative_to(root)):sha(f)for f in [*root.glob("*.json"),*root.glob("*.jsonl"),*root.glob("relations/*.json")] if f.name!="freeze.json"}
    if (root/"freeze.json").exists():
        assert hashes==read(root/"freeze.json")
    else:
        save(root/"freeze.json",hashes)
    print(summary["usage"])

if __name__=="__main__":
    main()
