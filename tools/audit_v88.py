"""Audit unchanged V8.6 and V8.7 archives against a V8.8 run."""
import audit_v87 as audit
from pathlib import Path

def main():
    out = Path("outputs/v88-main-01")
    prior = out.parent/"v87-main-01"
    for name,sha in audit.read(prior/"freeze.json").items():
        assert audit.sha(prior/Path(name.replace(chr(92),"/")))==sha
    audit.root = out
    audit.main()
    groups = [audit.relations(p) for p in [audit.old,prior,out]]
    sel = audit.read(out/"selection.json")
    rows=[]
    for key,scope in sel["targets"].items():
        assert scope==audit.read(prior/"selection.json")["targets"][key]
        for n,i in enumerate(scope["selected"],1):
            group=[d[key,i] for d in groups]
            assert len({r["eid"] for r in group})==len({r["evidence"]["document"]["sha256"] for r in group})==1
            assert group[1]["profiles"]==group[2]["profiles"]
            row=dict(target=key,rank=n,id=i,title=group[-1]["title"])
            for j,r in enumerate(group,86):
                row.update({f"{k}_{j}":v for k,v in dict(B=r["B"],A=r["A"],positive=audit.positive(r),
                    facts=audit.kinds(r),stop=r["stop"],steps=len(r["steps"])).items()})
            row.update(legacy=audit.legacy(group[-1]),optional=group[-1]["steps"][-1].get("optional"),
                       url=r["evidence"]["document"]["url"],trace="relations/"+r["fp"]+".json")
            rows.append(row)
    audit.write_csv(out/"three-way.csv",rows)

if __name__=="__main__":
    main()
