"""Offline screening audit. Never queries the model or alters the order."""
import csv
from collections import Counter
from pathlib import Path
from citationscope import v7 as core, v8, v81
from citationscope.v7 import read,save,write_csv,digest,normalized

root=Path("outputs/v85-select-01")
sel=read(root/"selection.json")
v8.configure(root,sel["config"])
def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

refs=rows(root/"coverage-detail.csv")
rt=core.Runtime()
db=read(root/"directory.json")
all_rows=[]
verified=[]
sources=[]
for key,t in sel["targets"].items():
    decision=read(root/(key+"-global.json"))
    request=read(root/(key+"-cards.json"))
    ranked=read(root/(key+"-ranked.json"))
    d=read(root/(key+"-snapshot.json"))
    assert digest(decision)==t["decision"] and digest(request)==t["inputs"]
    assert digest(d)==t["snapshot"] and digest(ranked)==t["ranking"]
    ids=decision["ids"]
    assert ids==t["selected"]==[x["id"] for x in ranked[:20]] and len(set(ids))==20
    assert len({x["doc"]["sha256"] for x in ranked[:20]})==20
    cards={x["id"]:x for x in request["cards"]}
    for rank,x in enumerate(ranked[:20],1):
        i=x["id"]
        card=cards[i]
        edge=core.edge_for(d,x)
        doc=core.Document.model_validate(x["doc"])
        people=[person for person in v81.profiles(rt,edge,doc)
                if normalized(person["name"])!=normalized(core.SCHOLAR)]
        hints=card["distinctions"]
        assert {(h["position"],h["title"]) for h in hints if h["match"]=="verified"}=={
            (q["author_position"],a["title"]) for q in people for a in q["distinctions"]}
        for h in hints:
            author=edge.paper.authors[h["position"]-1]
            for claim in db[normalized(author.name)]:
                if claim["title"]==h["title"]:
                    sources.append(dict(target=key,rank=rank,id=i,**h,
                        official_org=claim["affiliation"],paper_org=author.affiliations,
                        year=claim["year"],source=claim["source"],pdf=doc.url))
        if people:
            verified.append(dict(target=key,id=i,paper=edge.paper.title,people=people))
        hits=[r["prior"] for r in refs if r["target"]==key and r["id"]==i]
        strongest=next((v for v in ["verified","institution","name only"]
                        if any(h["match"]==v for h in hints)),"none")
        all_rows.append(dict(target=key,rank=rank,id=i,title=edge.paper.title,
            identity=strongest,authors=" | ".join(h["name"]+" "+h["title"]+" ("+h["match"]+")" for h in hints),
            historical_B=any(h.startswith("V8.") for h in hits),external="External" in hits,
            references=", ".join(hits),pdf=doc.url))
    print(key,Counter(x["identity"] for x in all_rows if x["target"]==key))
write_csv(root/"top20.csv",all_rows)
write_csv(root/"identity.csv",sources)
save(root/"verified.json",verified)
calls=[q for q in core.lines(root/"requests.jsonl") if q["kind"]=="model"]
assert len(calls)==3 and all(not q["relation"] for q in calls) and not (root/"relations").exists()
save(root/"selection-audit.json",dict(selection=digest(sel),directory=digest(db),calls=calls))
