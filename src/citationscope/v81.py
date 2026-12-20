"""Additional public citation routes and versioned society directories."""
import re
from pathlib import Path
from bs4 import BeautifulSoup
from . import v7 as core,v8
from .v7 import read,save,Paper,normalized
from .retrieval import atom_rows,preprint

ACL="https://www.aclweb.org/aclwiki/ACL_Fellows"
ISCA="https://www.isca-speech.org/ISCA-Fellow-Program"


def directory(html,society):
    soup=BeautifulSoup(html,"html.parser")
    if society=="ISCA":
        for row in soup.select("tr"):
            cells=[x.get_text(" ",strip=True) for x in row.find_all("td",recursive=False)]
            if len(cells)>=6 and re.fullmatch("20[0-9]{2}",cells[5]) and cells[0] and cells[1]:
                yield cells[1]+" "+cells[0],cells[5],""," ".join(cells).strip()
        return
    for h in soup.select("h2"):
        y=re.search(r"(20\d\d) Fellows",h.get_text(" ",strip=True))
        if not y:
            continue
        heading=h.parent if "mw-heading" in h.parent.get("class",[]) else h
        for tag in heading.find_next_siblings():
            if tag.name=="h2" or tag.find("h2"):
                break
            if tag.name=="ul":
                for li in tag.find_all("li",recursive=False):
                    detail=li.find("ul")
                    if detail:
                        name=" ".join(li.find_all(string=True,recursive=False)).strip()
                        aff=detail.find("li").get_text(" ",strip=True)
                        if name:
                            yield name,y[1],aff,li.get_text(" ",strip=True)
            if tag.name=="p":
                raw=tag.get_text(" ",strip=True)
                following=tag.find_next_sibling()
                if not following or following.name!="ul" or following.find("ul"):
                    continue
                name,_,aff=raw.partition("(")
                if 2<=len(name.split())<=5 and not re.search(r"[:\d]",name):
                    yield name.strip(),y[1],aff.rstrip(")"),raw+" "+following.get_text(" ",strip=True)


def registry(rt):
    path=core.ROOT/"directory.json"
    if path.exists():
        return read(path)
    db={}
    rt.ledger.tag="directory"
    for soc,url in [("ACL",ACL),("ISCA",ISCA)]:
        page=rt.web.get(url,soc+" official Fellows")
        if page:
            for name,year,aff,raw in directory(page.data,soc):
                db.setdefault(normalized(name),[]).append(dict(name=name,year=year,affiliation=aff,
                    title=soc+" Fellow",source=page.url,snapshot=page.file,raw=raw,
                    retrieved_at=rt.web.last_fetched_at,time_basis="election year"))
    if getattr(core,"V83",False):
        from .v83 import extend_directory
        extend_directory(rt,db)
    save(path,db)
    return db


def expand(rt,key,*,snapshot=None):
    path=core.ROOT/(key+"-snapshot.json")
    d=read(path) if snapshot is None else snapshot
    if d.get("expanded"):
        return d
    if snapshot is None:rt.ledger.tag=key+"/expand"
    target=Paper.model_validate(d["target"])
    versions=[Paper.model_validate(v) for v in d["versions"]]
    def add(source,rows):
        before=len(d["pool"])
        core.ingest(target,versions,rows,d["pool"],source,1000,d["start"],d["raw"])
        d["notes"].append(dict(source=source,count=len(rows),added=len(d["pool"])-before,
                               status=rt.web.last_error or "ok"))
    for wid in dict.fromkeys(v.openalex_id.split("/")[-1] for v in versions if v.openalex_id):
        for sort in ("publication_date:desc","publication_date:asc","cited_by_count:desc"):
            payload=rt.sch.oa("/works",filter=f"cites:{wid}",sort=sort,per_page=200)
            add("OpenAlex "+sort,[core.open_alex_paper(x) for x in (payload or {}).get("results",[])])
        add("cached graph "+wid,[x for x,_ in rt.sch.cached_citation_pages(wid)])
    query=d["query"].replace('"',"")
    page=rt.web.get("https://export.arxiv.org/api/query","arXiv",
        params={"search_query":'all:"'+query+'"',"max_results":100,"sortBy":"submittedDate","sortOrder":"descending"})
    add("arXiv recent lead",[preprint(row,page.url) for row in atom_rows(page.data)] if page else [])
    d["expanded"]=True
    if snapshot is None:save(path,d)
    return d

def affiliation_key(text):
    return normalized(re.sub(r"\s*\([^)]*\)$","",text)).removeprefix("the ")


def aligned(person,claim):
    if getattr(core,"V85",False):
        from .v85 import byline_org
        return bool(byline_org(person,claim))
    label=affiliation_key(claim["affiliation"])
    return (normalized(person.name)==normalized(claim["name"]) and len(label)>=5
            and any(affiliation_key(a)==label for a in person.affiliations))


def shortlist(d,c,db,*,scholar=None):
    from .v71 import order
    order(d)
    eligible=[]
    target=Paper.model_validate(d["target"])
    for x in d["pool"]:
        paper=Paper.model_validate(x["paper"])
        if not c["years"][0]<=paper.year<=c["years"][1]:
            continue
        hints=[(a,row) for a in paper.authors if normalized(a.name)!=normalized(core.SCHOLAR if scholar is None else scholar)
               for row in db.get(normalized(a.name),[])]
        x["role_hint"]=bool(hints)
        x["institution_hint"]=any(aligned(a,row) for a,row in hints)
        x["review_hint"]=bool(re.search(r"survey|review|benchmark|evaluat",paper.title,re.I))
        x["resource_hint"]=bool(re.search(r"open.source|checkpoint|github",paper.abstract or "",re.I))
        eligible.append(x)
    relevant=sorted(eligible,key=lambda x:(x["sort"][:-1],-int(x["paper"]["cited_by_count"] or 0),x["id"]))
    central=sorted(eligible,key=lambda x:-(x["paper"]["cited_by_count"] or 0))
    # Interleave evidence channels. Include the whole direct-mention stratum when it fits.
    queues={"profile":sorted([x for x in relevant if x["role_hint"]],key=lambda x:not x["institution_hint"]),
            "early":[x for x in relevant if x["paper"]["year"]<=target.year+1],
            "impact":central,"technical":relevant,
            "review":[x for x in central if x["review_hint"] or x["resource_hint"]]}
    selected={}
    def take(x,route):
        x["entry"]=route
        selected[x["id"]]=x
    for x in [x for x in relevant if x["route"]=="direct"][:int(c["screen"]*.65)]:
        take(x,"direct")
    while len(selected)<min(c["screen"],len(eligible)):
        for route,queue in queues.items():
            x=next((x for x in queue if x["id"] not in selected),None)
            if x:
                take(x,route)
                if len(selected)==c["screen"]:
                    break
    return list(selected.values())


def screen(rt,c):
    if getattr(core,"V83",False):
        for t in read(core.TARGETS):
            core.freeze_pool(rt,t["key"])
            expand(rt,t["key"])
    db=registry(rt)
    jobs=[]
    for t in read(core.TARGETS):
        key=t["key"]
        core.freeze_pool(rt,key)
        d=expand(rt,key)
        path=core.ROOT/(key+"-shortlist.json")
        if not path.exists():
            save(path,shortlist(d,c,db))
        jobs.extend(("screen",d,x) for x in read(path))
    with v8.ThreadPoolExecutor(c["workers"]) as pool:
        for i,x in enumerate(pool.map(v8.worker,jobs),1):
            if i%10==0:
                print("screened",i,flush=True)


def profiles(rt,edge,doc,*,directory_db=None):
    """Require an independent official distinction, institutional match, byline and identifier."""
    from .high_value import linked_profiles
    from .research_profiles import person_key
    from .v85 import byline_org
    match=aligned if directory_db is None else byline_org
    db=registry(rt) if directory_db is None else directory_db
    modern=directory_db is not None or getattr(core,"V83",False)
    front=("\n" if modern else " ").join(b.text for b in core.read_document(doc,edge.paper,rt.store) if b.page==1)[:2000]
    if modern:
        from .v83 import numbered_byline
    text=" "+normalized(front)+" "
    people=[]
    for i,a in enumerate(edge.paper.authors,1):
        name=normalized(a.name)
        ids=[v for v in (a.openalex_id,a.orcid) if v]
        if (not ids or not name or (not modern and text.count(" "+name+" ")!=1) or
                sum(normalized(b.name)==name for b in edge.paper.authors)!=1):
            continue
        verified=[]
        for q in db.get(name,[]):
            if not match(a,q):
                continue
            org=affiliation_key(q["affiliation"])
            if directory_db is not None or getattr(core,"V85",False):
                from .v85 import byline_org
                org=byline_org(a,q)
            plain=text.count(" "+name+" ")==1 and " "+org+" " in text
            if not plain and not (modern and numbered_byline(front,name,org)):
                continue
            if sum(bool(match(a,h)) for h in db[name] if h["title"]==q["title"])!=1:
                continue
            path=rt.store.directory/q["snapshot"]
            if not path.is_file() or core.hashlib.sha256(path.read_bytes()).hexdigest()!=path.name:
                continue
            verified.append(dict(q,after_publication=bool(edge.paper.year and int(q["year"])>edge.paper.year) if q["year"] else None))
        if verified:
            people.append(dict(author_position=i,name=a.name,status="VERIFIED",person_id=person_key(a),
                evidence_id=edge.evidence_id,identifiers=ids,affiliations=a.affiliations,
                byline_page=1,byline_hash=doc.sha256,distinctions=verified))
    return linked_profiles(dict(people=people))


def rerank(rows):
    """Rank direct body evidence ahead of title prestige. Do not promote a name alone."""
    def key(x):
        lead=x["lead"]
        body=[s for s in x["spans"] if not s["grouped"] and s["location"]=="body"]
        strength=lead["priority"]
        if not body:
            strength=min(strength,1)
        kinds=set()
        for s in body:
            for j,pattern in enumerate(SIGNALS):
                if pattern.search(s["text"]):
                    kinds.add(j)
        return (-strength,not x["institution_hint"],not bool(kinds & {0,1}),
                -len(kinds),-min(3,len(body)),not x["role_hint"],lead["position"])
    return sorted(rows,key=key)


SIGNALS=[
    re.compile(r"\b(?:strong\w*|superior|outperform\w*|more \w+|better|improv\w*|benefit\w*|efficien\w*|effective\w*|robust\w*)\b",re.I),
    re.compile(r"\b(?:adopt\w*|based on|built (?:on|upon)|build on|backbone|extend\w*|inher\w*|follow\w*|base model|proposed model)\b",re.I),
    re.compile(r"\b(?:fine.tun\w*|reus\w*|pretrained|implementation|code|checkpoint)\b",re.I)]


def semantic(f,row,edge,problem):
    """Recover complete comparative predications only, with the original marker as subject."""
    from .v68 import semantic as comparative
    if f.kind!="POSITIVE_EVALUATION":
        return problem
    if not problem and re.search(r"\b(?:never|not|hardly|might|could|would|may|potentially)\b",row["text"],re.I):
        return "benefit_negated_or_hypothetical"
    if problem!="advantage_unresolved":
        return problem
    text=row["text"].strip()
    if row.get("location")!="body" or not row["anchor"] or text.count(row["anchor"])!=1:
        return problem
    if f.clause and f.clause.strip()!=text:
        return problem
    if re.search(r"\b(?:another|unlike|other|than|except|however|although|potentially|designed|rather)\b",text,re.I):
        return problem
    return comparative(f.model_copy(update={"clause":row["text"]}),row,edge,problem)


def before_finish(packet,idx,paths):
    pending=[]
    for key,(op,arg) in paths.items():
        if op!="anchor":
            continue
        s=idx.bound[arg]
        if not s.marker_grouped and s.location=="body" and any(r.search(s.quote) for r in SIGNALS[:2]):
            pending.append((key,s.quote))
    guide=packet["investigation"]
    guide["review"]+=" For a direct comparative assessment use the independent marked sentence and copy the exact predicate. Do not treat coauthorship as endorsement."
    guide["unread_candidates"]=[k for k,_ in pending]
    if pending and packet["remaining"]>1:
        packet["strongest_unread"]=[dict(action=k,quote=text[:500]) for k,text in
            sorted(pending,key=lambda pair:(not SIGNALS[0].search(pair[1]),not SIGNALS[1].search(pair[1])))[:2]]
        guide["closing"]=(
            "Before finishing check the unread candidates against saved facts. Prefer opening the strongest "
            "distinct passage via anchor:N if it might change the conclusion. When stopping explain why "
            "the strongest alternative is redundant or inadequate. Repeated wording is not new evidence.")
    elif packet["remaining"]==1:
        guide["closing"]="Last turn. Finish with grounded new facts only. Explicitly report unresolved issues."

