"""Identity checks on immutable selected papers. Only the harness assigns VERIFIED."""
from pathlib import Path
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from . import v7 as core,v81
from .v7 import read,save,digest,normalized,Paper
from .high_value import linked_profiles
from .research_profiles import person_key


def freeze(c):
    root=core.ROOT
    base=Path(c["frozen"])
    sel=read(base/"selection.json")
    audit=read(base/"selection-audit.json")
    if digest(sel)!=audit["selection"] or digest(read(base/"directory.json"))!=audit["directory"]:
        raise ValueError("unverified input")
    if sel["config"]["model"]!=core.MODEL or sel["works"]!=read(core.TARGETS):
        raise ValueError("scope changed")
    save(root/"directory.json",read(base/"directory.json"))
    for k,t in sel["targets"].items():
        for suffix,field in [("global","decision"),("ranked","ranking"),("snapshot","snapshot")]:
            path=k+"-"+suffix+".json"
            value=read(base/path)
            if digest(value)!=t[field]:
                raise ValueError(path)
            save(root/path,value)
        if [x["id"] for x in read(root/(k+"-ranked.json"))[:core.PER_WORK]]!=t["selected"]:
            raise ValueError("order mismatch")
    save(root/"selection.json",dict(sel,config=c,parent=digest(sel)))


def nominate(key):
    path=core.ROOT/(key+"-leads.json")
    if path.exists():
        return read(path)
    db=read(core.ROOT/"directory.json")
    authors={}
    for x in read(core.ROOT/(key+"-ranked.json"))[:core.PER_WORK]:
        for a in Paper.model_validate(x["paper"]).authors:
            if normalized(a.name)!=normalized(core.SCHOLAR):
                authors[a.name]=dict(orgs=a.affiliations,roster=[h["title"] for h in db.get(normalized(a.name),[])])
    rt=core.Runtime()
    rt.ledger.tag=key+"/identity"
    try:
        reply=rt.model.ask("v86_identity",dict(authors=authors))
        if not reply:
            raise RuntimeError("identity search planning failed")
        actions=[a for a in reply.get("actions",[]) if isinstance(a,dict) and
                 a.get("tool") in {"search_author_profile","lookup_distinction"} and a.get("author") in authors]
        save(path,actions)
        return actions
    finally:
        rt.store.close()
        rt.web.client.close()


def search_author_profile(name,catalog):
    return [h for h in catalog if normalized(h["name"])==normalized(name)]


def lookup_distinction(author,db,catalog):
    name=normalized(author.name)
    hits=db.get(name,[])
    result=[]
    for q in search_author_profile(name,catalog):
        matching=[r for r in hits if r["title"]==q["title"]]
        if matching:
            if len(matching)!=1 or q["year"] and matching[0]["year"]!=q["year"]:
                continue
            q=dict(q,roster=matching[0])
        result.append(q)
    return result+[r for r in hits if r["title"] not in {q["title"] for q in result}]


def org_matches(value,org):
    from .v85 import org_variants
    return any(" "+s+" " in " "+normalized(value)+" " for s in org_variants(v81.affiliation_key(org)) if len(s)>=5)


def byline(front,name,org):
    # Do not count names repeated in publisher citation footers.
    header=re.split(r"(?im)^(?:abstract\b|acm reference format|figure 1[:.]|introduction\b)",front)[0][:2100]
    header=re.sub(r"\S+@\S+","",header)
    pattern=r"(?<!\w)"+r"[\s\-‐‑–]*".join(map(re.escape,normalized(name).split()))+r"(?![a-zA-Z])"
    matches=list(re.finditer(pattern,header,re.I))
    if len(matches)!=1:
        return ""
    tail=header[matches[0].end():]
    symbol=re.match(r"(\d{1,2}(?:,\d{1,2})*|[†‡])",tail)
    if symbol:
        for label in symbol[1].split(","):
            sections=re.findall(r"(?:^|[\n, ]+)"+re.escape(label)+r"[ \t]*([A-Za-z][^\d\n†‡]{2,189})",tail[symbol.end():])
            if len(sections)==1 and org_matches(sections[0],org):
                return "affiliation marker "+label
        return ""
    # Unnumbered multi-line bylines must be local to the author.
    if tail.startswith("\n") and org_matches("\n".join(tail.splitlines()[1:4]),org):
        return "local byline"
    return ""


def intact(rt,h):
    path=rt.store.directory/h["snapshot"]
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==path.name


def verify_author_identity(rt,edge,doc,front,i,h,links,*,extra_binding=None):
    a=edge.paper.authors[i-1]
    org=h["affiliation"]
    if (not org or not intact(rt,h) or ("roster" in h and not intact(rt,h["roster"]))
            or sum(normalized(x.name)==normalized(a.name) for x in edge.paper.authors)!=1):
        return None
    loc=byline(front,a.name,org)
    if not loc and extra_binding:loc=extra_binding(front,a.name,org)
    if not loc:
        return None
    ids=[v for v in (a.openalex_id,a.orcid,a.semantic_id) if v]
    matched=any(org_matches(b,org) for b in a.affiliations)
    link=None
    if not ids or not matched:
        evidence=[q for q in links if q["work"]==edge.paper.title and q["author"]==a.name
                  and q["position"]==i and q["arxiv"] and q["arxiv"]==edge.paper.arxiv_id
                  and org_matches(q["affiliation"],org) and q["identifier"].startswith("https://dblp.org/pid/")]
        if len(evidence)!=1 or (a.affiliations and not matched):
            return None
        link=evidence[0]
        ids.append(link["identifier"])
    return dict(author_position=i,name=a.name,status="VERIFIED",person_id=person_key(a),
        evidence_id=edge.evidence_id,identifiers=ids,affiliations=a.affiliations or [org],
        byline_page=1,byline_hash=doc.sha256,binding=loc,bibliographic_link=link,
        distinctions=[dict(h,after_publication=int(h["year"])>edge.paper.year if h["year"] and edge.paper.year else None)])


def audit(c):
    import pymupdf
    root=core.ROOT
    rt=core.Runtime()
    db=read(root/"directory.json")
    profiles=read(root/"public-profiles.json")
    links=read(root/"bibliographic-links.json")
    summary=[]
    verified={}
    for key in read(root/"selection.json")["targets"]:
        d=read(root/(key+"-snapshot.json"))
        actions={normalized(a["author"]):a for a in nominate(key)}
        for x in read(root/(key+"-ranked.json"))[:core.PER_WORK]:
            edge=core.edge_for(d,x)
            doc=core.Document.model_validate(x["doc"])
            path=rt.store.directory/doc.file
            assert hashlib.sha256(path.read_bytes()).hexdigest()==doc.sha256
            with pymupdf.open(path) as pdf:
                front=pdf[0].get_text()
            people={q["author_position"]:q for q in v81.profiles(rt,edge,doc)
                    if normalized(q["name"])!=normalized(core.SCHOLAR)}
            for i,a in enumerate(edge.paper.authors,1):
                name=normalized(a.name)
                if name==normalized(core.SCHOLAR):
                    continue
                hints=lookup_distinction(a,db,profiles)
                action=actions.get(name,{})
                for h in hints:
                    q=verify_author_identity(rt,edge,doc,front,i,h,links)
                    if not q:
                        continue
                    if i not in people:
                        people[i]=linked_profiles(dict(people=[q]))[0]
                    elif h["title"] not in {j["title"] for j in people[i]["distinctions"]}:
                        people[i]["distinctions"]+=q["distinctions"]
                matched=any(h["affiliation"] and any(org_matches(b,h["affiliation"]) for b in a.affiliations) for h in hints)
                conflict=bool(hints and (sum(normalized(z.name)==name for z in edge.paper.authors)>1
                    or (not matched and a.affiliations and all(h["affiliation"] for h in hints))))
                state="VERIFIED" if i in people else "CONFLICT" if conflict else "IDENTITY_MATCHED" if matched else "NAME_MATCH" if hints else "UNKNOWN"
                summary.append(dict(target=key,id=x["id"],position=i,name=a.name,status=state,
                    titles=[h["title"] for h in people.get(i,{}).get("distinctions",[])],
                    hints=[h["title"] for h in hints],tool=action.get("tool","directory"),
                    query=action.get("query",""),binding=people.get(i,{}).get("binding","")))
            verified[edge.evidence_id]=dict(pdf=doc.sha256,people=list(people.values()))
    if len(verified)!=sum(len(t["selected"]) for t in read(root/"selection.json")["targets"].values()):
        raise ValueError("relation collision")
    core.write_csv(root/"identity.csv",summary)
    save(root/"identity.json",verified)
    save(root/"identity-freeze.json",dict(selection=digest(read(root/"selection.json")),identity=digest(verified)))
    rt.store.close()
    rt.web.client.close()


def profiles(edge,doc):
    data=read(core.ROOT/"identity.json")
    if digest(data)!=read(core.ROOT/"identity-freeze.json")["identity"]:
        raise ValueError("identity records changed")
    q=data[edge.evidence_id]
    if q["pdf"]!=doc.sha256:
        raise ValueError("unpaired byline")
    return q["people"]
