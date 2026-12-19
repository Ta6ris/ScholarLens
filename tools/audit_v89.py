"""Audit unchanged V8.6 and V8.7 archives against a V8.9 run."""
import audit_v87 as audit
from pathlib import Path

def main():
    out = Path("outputs/v89-main-01")
    prior = out.parent/"v87-main-01"
    for name,sha in audit.read(prior/"freeze.json").items():
        assert audit.sha(prior/Path(name.replace(chr(92),"/")))==sha
    last=out.parent/"v88-main-01"
    for name,sha in audit.read(last/"freeze.json").items():
        assert audit.sha(last/Path(name.replace(chr(92),"/")))==sha
    audit.root = out
    audit.main()
    groups = [audit.relations(p) for p in [audit.old,prior,last,out]]
    sel = audit.read(out/"selection.json")
    rows=[]
    summary={}
    for key,scope in sel["targets"].items():
        assert scope==audit.read(prior/"selection.json")["targets"][key]
        assert scope==audit.read(last/"selection.json")["targets"][key]
        versions=[[d[key,i] for i in scope["selected"]] for d in groups]
        summary[key]={}
        for v,g in enumerate(versions,86):
            summary[key][v]=audit.metrics(g)
            summary[key][v].update(retained_B=sum(r["B"] and t["B"] for r,t in zip(g,versions[-1])),
                types=sum(len(audit.positive(r))for r in g),retained_types=sum(len(set(audit.positive(r))&set(audit.positive(t))) for r,t in zip(g,versions[-1])))
        for n,i in enumerate(scope["selected"],1):
            group=[d[key,i] for d in groups]
            assert len({r["eid"] for r in group})==len({r["evidence"]["document"]["sha256"] for r in group})==1
            assert group[1]["profiles"]==group[2]["profiles"]==group[3]["profiles"]
            row=dict(target=key,rank=n,id=i,title=group[-1]["title"])
            for j,r in enumerate(group,86):
                row.update({f"{k}_{j}":v for k,v in dict(B=r["B"],A=r["A"],positive=audit.positive(r),
                    facts=audit.kinds(r),stop=r["stop"],steps=len(r["steps"])).items()})
            row.update(assessment=r["assessment"]["state"],moves=sum(len(s["field_moves"]) for s in r["steps"] if "field_moves" in s),legacy=audit.legacy(group[-1]),optional=group[-1]["steps"][-1].get("optional"),
                       url=r["evidence"]["document"]["url"],trace="relations/"+r["fp"]+".json")
            rows.append(row)
    audit.write_csv(out/"four-way.csv",rows)
    audit.write_csv(out/"metrics.csv",[dict(target=k,version=v,**d)for k,items in summary.items() for v,d in items.items()])

if __name__=="__main__":
    main()
