"""Offline named reference audit only. No reader imports or model calls."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

def read(p):
    return json.loads(p.read_text(encoding="utf8"))

def norm(x):
    return re.sub(r"[\W_]+"," ",x.casefold()).strip()

def audit(root,source):
    for f,h in read(root/"freeze.json").items():
        assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h
    text=source.read_text("utf8")
    flow=list(csv.DictReader((root/"candidates.csv").open(encoding="utf-8-sig")))
    rows=[]
    for section in re.split(r"(?m)^### P\d+ — ",text)[1:]:
        target=section.splitlines()[0].strip()
        candidates=[x for x in flow if x["key"]==target]
        if not candidates:
            continue
        for key,title,body in re.findall(r"(?ms)^#### (E\d+) — ([^（\n]+).*?\n(.*?)(?=^#### |^## |\Z)",section):
            category=re.search(r"(?m)^- 类型：(.*)",body)
            matches=[x for x in candidates if norm(x["title"])==norm(title)]
            if len(matches)>1:
                state="ambiguous"
            elif not matches:
                state="not_in_snapshot"
            else:
                state=matches[0]["loss"]
            row=matches[0] if len(matches)==1 else {}
            rows.append(dict(key=key,target=target,title=title,reference=category[1] if category else "",
                       candidate=row.get("id",""),rank=row.get("rule_rank",""),groups=row.get("selected",""),state=state))
    with (root/"named_references.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print([(r["key"],r["candidate"],r["state"]) for r in rows])

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("reference",type=Path)
    args=parser.parse_args()
    audit(args.root,args.reference)
