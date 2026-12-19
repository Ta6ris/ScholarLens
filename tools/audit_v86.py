"""Offline verification, no calls, no new selection."""
import csv
from collections import Counter
from pathlib import Path
from citationscope.v7 import read,save,digest,write_csv,lines
from citationscope.v86 import intact
from citationscope import v7,v8

out=Path("outputs/v86-main-01")
s=read(out/"selection.json")
v8.configure(out,s["config"])
rt=v7.Runtime()
base=Path(s["config"]["frozen"])
prior=read(base/"selection.json")
assert s["parent"]==digest(prior)==read(base/"selection-audit.json")["selection"]
assert prior["targets"]==s["targets"]
frozen=read(out/"identity-freeze.json")
identities=read(out/"identity.json")
assert frozen==dict(selection=digest(s),identity=digest(identities))
assert len(identities)==60
old={(r["target"],r["id"],r["name"]) for r in csv.DictReader((base/"identity.csv").open(encoding="utf-8-sig")) if r["match"]=="verified"}
people=[]
for k,t in s["targets"].items():
    d=read(out/(k+"-snapshot.json"))
    ranked=read(out/(k+"-ranked.json"))
    assert digest(d)==t["snapshot"] and digest(ranked)==t["ranking"]
    for rank,x in enumerate(ranked[:20],1):
        edge=v7.edge_for(d,x)
        bundle=identities[edge.evidence_id]
        assert bundle["pdf"]==x["doc"]["sha256"] and t["selected"][rank-1]==x["id"]
        for person in bundle["people"]:
            h=person["distinctions"]
            assert person["byline_hash"]==bundle["pdf"]
            assert person["name"]==edge.paper.authors[person["author_position"]-1].name
            assert person["identifiers"] and person["affiliations"] and h
            for q in h:
                assert intact(rt,q)
                if "roster" in q:
                    assert intact(rt,q["roster"])
            people.append(dict(target=k,rank=rank,id=x["id"],author=person["name"],
                position=person["author_position"],new_link=(k,x["id"],person["name"]) not in old,
                titles=" | ".join(q["title"] for q in h),year=" | ".join(q["year"] or "unknown" for q in h),
                paper_year=edge.paper.year,affiliations=person["affiliations"],pdf=x["doc"]["url"],
                binding=person.get("binding","original verified byline"),
                sources=" | ".join(q["source"] for q in h),
                identifier_source=(person.get("bibliographic_link") or {}).get("source","paper metadata")))
write_csv(out/"verified-authors.csv",people)
print("verified",len(people),"distinct",len({r["author"] for r in people}),"new",sum(r["new_link"] for r in people))
if not (out/"freeze.json").exists():
    raise SystemExit()
rs=[read(f) for f in (out/"relations").glob("*.json")]
assert len(rs)==len({r["eid"] for r in rs})==60
assert {r["fp"] for r in rs}=={q["relation"] for q in lines(out/"requests.jsonl") if q["relation"]}
rows=[]
pairs=[]
for r in rs:
    bundle=identities[r["eid"]]
    assert r["profiles"]==bundle["people"]
    assert bundle["pdf"]==r["evidence"]["document"]["sha256"]
    assert not r["A"] or (r["B"] and r["profiles"])
    checks=[j for j,z in enumerate(r["steps"]) if z.get("review_close")]
    saved=[a for a in r["claims"] if a["kind"]!="BACKGROUND_MENTION"]
    rows.append(dict(target=r["key"],rank=s["targets"][r["key"]]["selected"].index(r["id"])+1,
        id=r["id"],title=r["title"],A=r["A"],B=r["B"],independence=r["status"],end=r["stop"],
        authors=[x["name"] for x in r["profiles"]],steps=len(r["steps"]),review=bool(checks),
        recovered=bool(checks and any(z["new"] for z in r["steps"][checks[0]+1:])),
        nonbackground=len(saved),facts=[q["statement"] for q in saved],
        final_errors=r["steps"][-1]["errors"] if r["steps"] else r["issues"]))
rows.sort(key=lambda q:(q["target"],q["rank"]))
write_csv(out/"outcomes.csv",rows)
summary={}
for key in s["targets"]:
    group=[q for q in rows if q["target"]==key]
    summary[key]=dict(verified=sum(bool(x["authors"]) for x in group),A=sum(x["A"] for x in group),
        B=sum(x["B"] for x in group),nonbackground=sum(x["nonbackground"]>0 for x in group),
        independent_B=sum(x["B"] and x["independence"]=="INDEPENDENT" for x in group),
        stops=Counter(x["end"] for x in group),review=sum(x["review"] for x in group),
        recovered=sum(x["recovered"] for x in group))
for folder in ["v82-main-01","v83-main-01"]:
    root=out.parent/folder
    for name,sha in read(root/"freeze.json").items():
        if (root/name).parent.name!="relations":
            continue
        assert v7.hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
        a=read(root/name)
        for r in rs:
            if a["key"]==r["key"] and a["evidence"]["document"]["sha256"]==r["evidence"]["document"]["sha256"]:
                pairs.append(dict(prior=folder,target=r["key"],id=r["id"],title=r["title"],old_B=a["B"],new_B=r["B"],
                    old_A=a["A"],new_A=r["A"],old_stop=a["stop"],new_stop=r["stop"]))
write_csv(out/"paired.csv",pairs)
save(out/"summary.json",summary)
print(summary)
