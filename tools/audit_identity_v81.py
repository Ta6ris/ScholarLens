"""Trace identity losses and timing without revealing private contact details."""
from pathlib import Path
from collections import Counter
import hashlib
from citationscope.v81 import aligned,normalized,Paper,read,core

import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--v83",action="store_true")
parser.add_argument("--v82",action="store_true")
options=parser.parse_args()
p=Path("outputs/v83-main-01" if options.v83 else "outputs/v82-main-01" if options.v82 else "outputs/v81-main-01")
db=read(p/"directory.json")
rows=[]
links=[]
selection=read(p/"selection.json")
for f in sorted((p/"relations").glob("*.json")):
    r=read(f)
    ev=r["evidence"]
    paper=Paper.model_validate(ev["citing"])
    for i,a in enumerate(paper.authors,1):
        hints=db.get(normalized(a.name),[])
        if not hints:
            continue
        person=next((q for q in r["profiles"] if q["author_position"]==i),None)
        for h in hints:
            snapshot=Path("data")/h["snapshot"]
            assert hashlib.sha256(snapshot.read_bytes()).hexdigest()==snapshot.name
            valid=bool(person and any(q["source"]==h["source"] and q["year"]==h["year"] for q in person["distinctions"]))
            if valid:
                assert aligned(a,h) and person["byline_hash"]==ev["document"]["sha256"]
            reason=("verified" if valid else "no_official_affiliation" if not h["affiliation"] else
                    "institution_mismatch_or_missing" if not aligned(a,h) else "insufficient_identifier_or_byline")
            rows.append(dict(target=r["key"],id=r["id"],paper=paper.title,author=a.name,position=i,
                hint=h["title"],elected=h["year"],citing_year=paper.year,corroborated=valid,reason=reason,
                official=h["source"],affiliation=h["affiliation"],byline=ev["document"]["url"],A=valid and r["A"]))
            if valid and r["A"]:
                links.append(dict(person=person,year=paper.year,work=paper.title,byline=ev["document"]["url"],
                    independence=r["basis"],cases=[x for x in r["cases"] if x["case_id"].startswith("A-")]))
assert len(links)>=sum(read(f)["A"] for f in (p/"relations").glob("*.json"))
core.write_csv(p/"identity.csv",rows)
core.save(p/"distinguished.json",links)
print(Counter(x["reason"] for x in rows))
print([(x["person"]["name"],x["work"],x["year"])for x in links])
