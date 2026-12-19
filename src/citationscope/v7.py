"""V7 experiment. One policy and a durable, pre-debited request ledger."""
import argparse
import hashlib
import json
import random
import re
import time
import threading
from collections import Counter
from datetime import date
from pathlib import Path
import httpx
from .models import Settings, Paper, Citation, Scope, normalized, same_paper, Document, Evidence
from .store import Store
from .llm import Model
from .http import Web
from .scholarly import Scholarly, open_alex_paper, semantic_paper, S2_FIELDS
from .v6_audit import save, read, write_csv

ROOT=Path("outputs/v7-main-01")
TARGETS=Path("configs/v7.json")
MODEL="deepseek-v4.1-flash-1017"
LIMIT=dict(model=180,http=600)
V71=False
V72=False
V73=False
V81=False
SCHOLAR="Kai Yu"
AFFILIATION="jiao tong"
PER_WORK=15


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def lines(path):
    return [json.loads(s) for s in path.read_text("utf8").splitlines() if s] if path.exists() else []


def log(path,row):
    import os
    with path.open("a",encoding="utf8") as f:
        print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
        os.fsync(f.fileno())


class Ledger:
    lock=threading.Lock()
    def __init__(self,path):
        self.path=path
        self.rows=lines(path)
        self.tag="preflight"
        self.relation=""
        self.last=max([x["at"] for x in self.rows if x["kind"]=="model"] or [0])

    def count(self,kind):
        return sum(x["kind"]==kind for x in self.rows)

    def reserve(self,kind,host):
        with self.lock:
            self.rows=lines(self.path)
            self.last=max([x["at"] for x in self.rows if x["kind"]=="model"] or [0])
            return self._reserve(kind,host)

    def _reserve(self,kind,host):
        if self.count(kind)>=LIMIT[kind]:
            raise httpx.RequestError("global budget")
        if kind=="model":
            if self.relation and sum(x.get("relation")==self.relation and x["kind"]==kind for x in self.rows)>=12:
                raise httpx.RequestError("relation budget")
            time.sleep(max(0,self.last+getattr(self,"interval",0)-time.time()))
            self.last=time.time()
        row=dict(n=len(self.rows)+1,kind=kind,at=time.time(),host="model" if kind=="model" else host,
                 tag=self.tag,relation=self.relation)
        log(self.path,row)
        self.rows.append(row)
        return row["n"]


class Meter(httpx.BaseTransport):
    def __init__(self,ledger):
        self.ledger=ledger

    def handle_request(self,request):
        number=self.ledger.reserve("model",request.url.host)
        with httpx.HTTPTransport(retries=0) as transport:
            res=transport.handle_request(request)
            res.read()
            if res.status_code==200:
                data=res.json()
                with Ledger.lock:
                    log(ROOT/"usage.jsonl",dict(n=number,model=data.get("model"),usage=data.get("usage")))
            return httpx.Response(res.status_code,content=res.content,headers={k:v for k,v in res.headers.items()
                if k.lower() not in ("content-encoding","content-length","transfer-encoding")})


class Runtime:
    def __init__(self):
        self.store=Store(Path("data"),ROOT.name)
        self.ledger=Ledger(ROOT/"requests.jsonl")
        s=Settings(harness_version="V6.7",openai_model=MODEL,research_steps=8,research_workers=1,disable_thinking=False)
        self.ledger.interval=61/s.openai_requests_per_minute if s.openai_requests_per_minute else 0
        if globals().get("V86"):
            self.ledger.interval=61/IDENTITY_RPM
        self.web=Web(self.store,600,s.scholarly_email,health_rpm=s.openalex_requests_per_minute)
        self.web.client.event_hooks["request"].append(lambda req:self.ledger.reserve("http",req.url.host))
        self.sch=Scholarly(self.web,s)
        self.model=Model(s,self.store,LIMIT["model"]-self.ledger.count("model"),transport=Meter(self.ledger))

    def preflight(self):
        path=ROOT/"preflight.json"
        if not path.exists():
            s=self.model.settings
            reply=self.model.ask("v7_select",{"mode":"preflight","request":"Return only JSON {\"ok\":true}"})
            save(path,dict(requested=MODEL,ok=bool(reply and reply.get("ok")),rpm=s.openai_requests_per_minute,
                 disable_thinking=s.disable_thinking,timeout=s.model_timeout,retries=s.model_retries,
                 actual=lines(ROOT/"usage.jsonl")[-1:] ))
        print(read(path),flush=True)
        return read(path)["ok"]


def bind(rt):
    """Resolve solely from public metadata, never from experiment output."""
    targets=read(TARGETS)
    cache={}
    for row in rt.store.db.execute("select body from cache where final_url like 'https://api.openalex.org/works%' order by fetched_at desc"):
        path=rt.store.directory/row[0]
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=path.name:
            continue
        obj=read(path)
        for x in obj.get("results",[obj]):
            doi=(x.get("doi") or "").lower().split("doi.org/")[-1]
            if doi in [t["doi"] for t in targets]:
                cache.setdefault(doi,open_alex_paper(x))
    for t in targets:
        key=t["key"]
        rt.ledger.tag=key+"/entity"
        path=ROOT/(key+"-target.json")
        if path.exists():
            continue
        paper=cache.get(t["doi"]) or rt.sch.lookup_doi(t["doi"])
        if not paper or paper.doi!=t["doi"] or normalized(paper.title)!=normalized(t["title"]) or not any(
                normalized(a.name)==normalized(SCHOLAR) for a in paper.authors):
            print(key,"unbound",flush=True)
            continue
        print(key,paper.openalex_id,paper.arxiv_id,paper.year,paper.abstract[:125],flush=True)
        save(path,paper.model_dump(mode="json"))


from .fulltext import known_links, try_links, read_document, fallback_links
from .discovery import sample_citations, author_overlap
from .v68 import verified_version
from .entities import independence, identify_record
from .locator import locate_detail, model_alias
from .analysis import inspect, TECHNICAL, METHOD
from .high_value import collect_high_value


def identical(a,b):
    if any(getattr(a,k) and getattr(a,k).casefold()==getattr(b,k).casefold()
           for k in ("doi","arxiv_id","openalex_id","semantic_id")):
        return True
    if normalized(a.title)!=normalized(b.title):
        # A missing short name before a colon requires matching authorship.
        def suffix(p):
            prefix,colon,title=p.title.partition(":")
            return normalized(title if colon and len(prefix.split())==1 else p.title)
        return bool(a.authors and b.authors and len(suffix(a).split())>=6 and suffix(a)==suffix(b)
                    and normalized(a.authors[0].name)==normalized(b.authors[0].name)
                    and a.year and b.year and abs(a.year-b.year)<=2)
    return (not a.authors or not b.authors or
            bool({normalized(x.name) for x in a.authors}&{normalized(x.name) for x in b.authors}))


def ingest(target,versions,rows,pool,source,limit,start,logrows):
    for p in rows:
        p=identify_record(p)
        record=dict(source=source,id=p.openalex_id or p.semantic_id or p.key,title=p.title,year=p.year)
        logrows.append(record)
        if any(identical(v,p) or normalized(v.title)==normalized(p.title) for v in versions):
            record["reason"]="target_mirror"
        elif not p.title or not p.year or p.year<int(start[:4]) or p.year>date.today().year or (
                p.published and not p.published.endswith("-01-01") and not p.arxiv_id and
                not start<=p.published<=date.today().isoformat()):
            record["reason"]="date_or_metadata"
        elif (dup:=next((x for x in pool if identical(Paper.model_validate(x["paper"]),p)),None)):
            record.update(reason="same_identifier_or_title_author",canonical=dup["id"])
            if source not in dup["sources"]:
                dup["sources"].append(source)
            if p.title!=dup["paper"]["title"]:
                dup.setdefault("aliases",[]).append(p.title)
        elif len(pool)>=limit:
            record["reason"]="pool_limit"
            break
        else:
            k=f"C{len(pool)+1:02d}"
            record.update(reason="included",canonical=k)
            pool.append(dict(id=k,paper=p.model_dump(mode="json"),sources=[source],
                             overlap=author_overlap(target,p),origin="initial" if limit==60 else "external"))


def source_pool(rt,key):
    path=ROOT/(key+"-pool.json")
    if path.exists():
        return read(path)
    rt.ledger.tag=key+"/discovery"
    t=Paper.model_validate(read(ROOT/(key+"-target.json")))
    versions=[t]
    notes=[]
    start=t.published or str(t.year)+"-01-01"
    if t.arxiv_id:
        matches=rt.sch.arxiv_search(t.title,t.arxiv_id)
        notes.append(dict(source="arXiv",status=rt.web.last_error or "ok",count=len(matches)))
        for other in matches:
            if verified_version(t,other):
                versions.append(other)
                start=min(start,other.published or start)
        if len(versions)==1:
            doc,blocks=try_links(t,[x for x in known_links(t) if x.source=="arXiv"],rt.sch,{})
            front=normalized(" ".join(b.text for b in blocks if b.page==1))
            if doc and normalized(t.title) in front and all(normalized(a.name) in front for a in t.authors[:2]):
                versions.append(t.model_copy(update={"doi":"","openalex_id":"","published":""}))
                notes.append(dict(source="arXiv frontmatter",sha=doc.sha256,status="matched"))
        if len(versions)>1:
            start=min(start,"20"+t.arxiv_id[:2]+"-"+t.arxiv_id[2:4]+"-01")
            alt=rt.sch.oa("/works/https://doi.org/10.48550/arxiv."+t.arxiv_id)
            if alt and alt.get("title"):
                candidate=open_alex_paper(alt)
                if candidate.doi=="10.48550/arxiv."+t.arxiv_id:
                    candidate=candidate.model_copy(update=dict(arxiv_id=t.arxiv_id))
                if verified_version(t,candidate):
                    versions.append(candidate)
            notes.append(dict(source="OpenAlex preprint",status=rt.web.last_error or "ok",count=int(bool(alt))))
    pool=[]
    raw=[]
    def add(source,items,err=""):
        notes.append(dict(source=source,count=len(items),status=err or ("ok" if items else "empty")))
        ingest(t,versions,items,pool,source,60,start,raw)
    ids=list(dict.fromkeys(v.openalex_id.split("/")[-1] for v in versions if v.openalex_id))
    for identifier in ["DOI:"+t.doi]+(["ARXIV:"+t.arxiv_id] if len(versions)>1 else []):
        reply=rt.sch.s2("/paper/"+identifier+"/citations",fields=S2_FIELDS,limit=10,offset=0)
        add("S2 "+identifier+" offset=0",[semantic_paper(x["citingPaper"]) for x in (reply or {}).get("data",[])
            if x.get("citingPaper")],rt.web.last_error)
    for page in [1,2]:
        for wid in ids:
            room=60-len(pool)
            if room<=0:
                break
            payload=rt.sch.oa("/works",filter=f"cites:{wid},from_publication_date:{start},to_publication_date:{date.today()}",
                           sort="cited_by_count:desc",page=page,per_page=30)
            items=[open_alex_paper(x) for x in (payload or {}).get("results",[])]
            add(f"OpenAlex cites:{wid} page={page}",items,rt.web.last_error)
            if not items and page==1:
                snapshots=list(rt.sch.cached_citation_pages(wid))
                from urllib.parse import urlsplit,parse_qs
                for p,url in snapshots:
                    args=parse_qs(urlsplit(url.split(" · ")[0]).query)
                    label=f"cached cites:{wid} page="+args.get("page",["cursor"])[0]+" size="+args.get("per_page",["?"])[0]
                    ingest(t,versions,[p],pool,label,60,start,raw)
                    if len(pool)>=60:
                        break
                notes.append(dict(source="cached cites:"+wid,count=len(pool)-(60-room),status="cached" if snapshots else "missing"))
    data=dict(key=key,target=t.model_dump(mode="json"),versions=[v.model_dump(mode="json") for v in versions],
              start=start,until=date.today().isoformat(),notes=notes,pool=pool,raw=raw)
    save(path,data)
    print(key,len(pool),notes,flush=True)
    return data


def sources(rt):
    bind(rt)
    for x in read(TARGETS):
        source_pool(rt,x["key"])


def freeze_pool(rt,key):
    path=ROOT/(key+"-snapshot.json")
    if path.exists():
        return read(path)
    data=source_pool(rt,key)
    rt.ledger.tag=key+"/check"
    versions=[Paper.model_validate(v) for v in data["versions"]]
    t=versions[0]
    assert any(normalized(a.name)==normalized(SCHOLAR) and any(AFFILIATION.casefold() in b.casefold() for b in a.affiliations)
               for a in t.authors) and t.abstract
    dates=[v.published for v in versions if v.published and not v.published.endswith("-01-01")]
    if dates:
        data["start"]=min(dates)
    raw,pool=[],[]
    # Retry bad field responses using the minimal citation schema.
    for n in list(data["notes"]):
        if n["status"]!="http_400":
            continue
        identifier=n["source"].split()[1]
        from urllib.parse import quote
        reply=rt.sch.s2("/paper/"+quote(identifier,safe=":")+"/citations",
                fields="title,year,authors,externalIds,openAccessPdf,citationCount",limit=10,offset=0)
        rows=[semantic_paper(q["citingPaper"]) for q in (reply or {}).get("data",[]) if q.get("citingPaper")]
        label="minimal "+n["source"]
        data["notes"].append(dict(source=label,status=rt.web.last_error or ("ok" if rows else "empty"),count=len(rows)))
        ingest(t,versions,rows,pool,label,60,data["start"],raw)
    for x in data["pool"]:
        if not x["sources"][0].startswith("cached"):
            ingest(t,versions,[Paper.model_validate(x["paper"])],pool,x["sources"][0],60,data["start"],raw)
    from urllib.parse import urlsplit,parse_qs
    for wid in dict.fromkeys(v.openalex_id.split("/")[-1] for v in versions if v.openalex_id):
        cached=list(rt.sch.cached_citation_pages(wid))
        def page_label(pair):
            args=parse_qs(urlsplit(pair[1].split(" · ")[0]).query)
            return (int(args.get("page",[1])[0]),-int(args.get("per_page",[1])[0]))
        for pair in sorted(cached,key=page_label):
            page,negsize=page_label(pair)
            ingest(t,versions,[pair[0]],pool,f"cached cites:{wid} page={page} size={-negsize}",60,data["start"],raw)
            if len(pool)==60:
                break
    data.update(raw=raw,pool=pool,seed=42)
    if V71:
        from .v71 import diversify
        diversify(rt,data)
    save(path,data)
    rt.store.put("verified_versions:"+t.key,data["versions"][1:])
    print(key,len(pool),data["notes"][-1],flush=True)
    return data


def edge_for(d,x):
    return Citation(target=d["target"],paper=x["paper"],relations=x["sources"],
                    sample_reason="frozen",author_overlap=x["overlap"])


def material(rt,d,x,alternate=False):
    edge=edge_for(d,x)
    cache="preview7:"+digest([edge.model_dump(mode="json"),alternate])
    doc=None
    if rt.store.get(cache):
        doc=Document.model_validate(rt.store.get(cache))
        blocks=read_document(doc,edge.paper,rt.store)
    else:
        tried={}
        links=fallback_links(edge.paper,rt.sch) if alternate else known_links(edge.paper)
        doc,blocks=try_links(edge.paper,links,rt.sch,tried)
        if V71 and not doc and not alternate:
            doc,blocks=try_links(edge.paper,fallback_links(edge.paper,rt.sch),rt.sch,tried)
        if doc:
            rt.store.put(cache,doc.model_dump(mode="json"))
        x["fetch"]=list(tried.values())[:8]
    x.update(doc=doc.model_dump(mode="json") if doc else None,spans=[],tier=2)
    if not doc:
        return
    from .v68 import alternate_location
    if V71:
        from .v71 import rebound as alternate_location
    loc=alternate_location(rt.store,blocks,edge.target,locate_detail(blocks,edge.target,expanded=True,relaxed=True))
    x["ref"]=loc.reference.method if loc.reference else loc.reason
    if V72:
        if V73:
            from .v73 import preview
        else:
            from .v72 import preview
        return preview(x,loc,blocks,doc.sha256)
    def tier(s):
        if V71:
            from .v71 import priority
            return priority(s)
        if TECHNICAL.search(s.quote) and not s.marker_grouped and s.location=="body":
            return 0
        if TECHNICAL.search(s.quote) or METHOD.search(s.section) or s.location=="table":
            return 1
        return 3
    seen=set()
    for s in sorted(loc.excerpts,key=lambda s:(tier(s),not METHOD.search(s.section),s.page,s.span_id)):
        scene=(s.section,s.location)
        if scene not in seen:
            seen.add(scene)
            x["spans"].append(dict(span_id=s.span_id,text=s.quote[:440],page=s.page,section=s.section,
                                   marker=s.anchor,grouped=s.marker_grouped,version=doc.sha256))
            if len(seen)==1:
                x["tier"]=tier(s)
            if len(seen)==2:
                break


def seed_order(d):
    if V71:
        from .v71 import order
        return order(d)
    t=Paper.model_validate(d["target"])
    aliases={a.casefold() for a in [model_alias(t),t.title.split(":")[0]] if a}
    out=[]
    for x in d["pool"]:
        p=Paper.model_validate(x["paper"])
        text=(p.title+" "+p.abstract).casefold()
        x["sort"]=[-int(any(a in text for a in aliases)),-int(bool(TECHNICAL.search(text))),
                   -int(bool(known_links(p))),-(p.cited_by_count or 0),x["id"]]
    remaining=sorted(d["pool"],key=lambda x:x["sort"])
    out.extend(remaining[:7])
    remaining=remaining[7:]
    def team(x):
        return tuple(a["name"] for a in x["paper"]["authors"][:1])
    for x in list(remaining):
        if len(out)==10:
            break
        if team(x) not in {team(y) for y in out}:
            out.append(x)
            remaining.remove(x)
    rng=random.Random(42)
    rng.shuffle(remaining)
    return out+remaining


def prepare(rt,key):
    path=ROOT/(key+"-preview.json")
    if path.exists():
        return read(path)
    d=freeze_pool(rt,key)
    rt.ledger.tag=key+"/preview"
    order=seed_order(d)
    for x in order[:12]:
        material(rt,d,x)
        if V71 and not x["spans"]:
            x["tier"]=4 if x["doc"] else 5
    ranked=sorted(order[:12],key=lambda x:(x["tier"],x["sort"]))
    d.update(order=[x["id"] for x in order],ranking=[x["id"] for x in ranked])
    save(path,d)
    print(key,"preview",Counter(x["tier"] for x in ranked),flush=True)
    return d


def first_screen(idx,spans):
    selected=[s["span_id"] for s in spans if s["version"]==idx.digest and s["span_id"] in idx.bound
              and idx.fragments[s["span_id"]]["text"].startswith(s["text"])]
    other=sorted(idx.bound,key=lambda k:(not METHOD.search(idx.fragments[k]["section"] or ""),
                                         idx.fragments[k].get("grouped",False)))
    return [idx.fragments[k] for k in list(dict.fromkeys(selected+other))[:5]]


def card(x):
    p=x["paper"]
    return dict(id=x["id"],title=p["title"],year=p["year"],authors=[a["name"] for a in p["authors"][:3]],
                risk=x["overlap"],edge=x["sources"][0],pdf=bool(x.get("doc")),clues=x.get("spans",[]))


def menu_valid(action,ids,limit,modes,fixed=False):
    if not isinstance(action,dict) or not isinstance(action.get("reason"),str) or not action["reason"].strip():
        return False
    if action.get("op")=="inspect":
        picks=action.get("ids")
        return (isinstance(picks,list) and 1<=len(picks)<=min(3,limit) and
                (not fixed or len(picks)==limit) and all(isinstance(i,str) and i in ids for i in picks)
                and len(set(picks))==len(picks))
    if fixed:
        return False
    if action.get("op")=="finish":
        return isinstance(action.get("remaining_gap"),str)
    mode=action.get("mode")
    if action.get("op")!="expand" or not isinstance(mode,str) or mode not in modes:
        return False
    if mode=="behavior_search":
        q=action.get("query")
        return isinstance(q,str) and 3<=len(q.strip())<=180 and not re.search(r"[<>]|placeholder|\.\.\.",q)
    return mode=="next_page" or action.get("id") in modes[mode]


def decide(rt,d,visible,results,limit,modes,growth,fixed=False):
    packet=dict(mode="fixed" if fixed else "autonomous",target=d["target"]["title"],
        contribution=d["target"]["abstract"][:1000],count=limit,available=modes,
        cards=[card(x) for x in visible[:6]],outcomes=results,
        changes=[{k:v for k,v in x.items() if k not in {"raw","profiles"}} for x in growth],
        model_remaining=180-rt.ledger.count("model"),http_remaining=600-rt.ledger.count("http"))
    if V72:
        if V73:
            from .v73 import advise
        else:
            from .v72 import advise
        advise(packet,visible,results,fixed)
    ids=[x["id"] for x in visible[:6]]
    for attempt in range(2):
        reply=rt.model.ask("v7_select",packet)
        if menu_valid(reply,ids,limit,modes,fixed):
            return reply
        if reply is None:
            break
        packet["repair"]="Invalid action. Choose only visible IDs and available tools, return one complete action."
    return dict(op="invalid",reason="model unavailable or malformed action")


def identity_check(rt,edge):
    from .identity import Identities
    from .high_value import linked_profiles
    from .research_profiles import person_key
    agent=Identities(rt.sch,0)
    people=[]
    for i,a in enumerate(edge.paper.authors,1):
        roles,_,review=agent.official_roles(a,a.affiliations)
        if not roles or review or not a.openalex_id:
            continue
        agent.load_authors([a])
        row=agent.directory.get(a.openalex_id.split("/")[-1]) or {}
        if normalized(row.get("display_name",""))!=normalized(a.name):
            continue
        from .identity import institutions
        claim=agent.fellow_claim(a,institutions(row))
        if claim:
            people.append(dict(status="VERIFIED",author_position=i,person_id=person_key(a),
                affiliations=a.affiliations,identifiers=[a.openalex_id],distinctions=[claim],evidence_id=edge.evidence_id))
    return linked_profiles(dict(people=people))


def deep(rt,d,x):
    k=d["key"]
    edge=edge_for(d,x)
    fp=digest([edge.model_dump(mode="json"),(x.get("doc") or {}).get("sha256"),x["spans"],MODEL,
               read(ROOT/"manifest.json")["reader"]])
    path=ROOT/"relations"/(fp+".json")
    if path.exists():
        return read(path)
    if rt.ledger.count("model")>=LIMIT["model"] or rt.model.blocked:
        raise RuntimeError("model unavailable or global budget")
    folders=list((ROOT/"relations").glob("*.json"))
    if len(folders)>=(60 if globals().get("V85") else 45) or sum(read(f)["key"]==k for f in folders)>=PER_WORK:
        raise RuntimeError("relationship limit")
    begin=time.time()
    rt.ledger.relation=fp
    result=dict(key=k,id=x["id"],fp=fp,title=edge.paper.title,eid=edge.evidence_id,origin=x["origin"],
        stage="fulltext_unavailable",stop="NO_DOCUMENT",claims=[],shown=[],B=False,A=False,independent=False,
        snippets=x["spans"],cases=[],status="UNKNOWN",issues=["no full text"],steps=[])
    if x.get("doc"):
        rt.store.put("fixed_document:"+edge.evidence_id,x["doc"])
        rt.model.preview_handoff=x["spans"]
        rt.model.recover_numbered=V71
        rt.model.link_actions=V72
        rt.model.evidence_guide=V73
        rt.model.society_check=V81
        ev=inspect(edge,rt.sch,rt.model,None,edge.target.abstract)
        trace=rt.store.get("research:"+edge.evidence_id)
        rt.store.save_evidence(ev,[])
        rows=trace["evidence_map"]
        shown=[rows[i]["evidence_id"] for i in trace["steps"][0]["visible"]] if trace["steps"] else []
        assert ev.document.sha256==x["doc"]["sha256"]
        basis=independence(edge,{"scholar":SCHOLAR}, " ".join(b.text for b in
                        read_document(ev.document,edge.paper,rt.store) if b.page==1)[:2600])
        cases=collect_high_value({ev.evidence_id:ev},[])
        if V81:
            from .v81 import profiles as verify_people
            if globals().get("V86"):
                from .v86 import profiles as frozen_profiles
                profiles=frozen_profiles(edge,ev.document)
            else:
                profiles=verify_people(rt,edge,ev.document)
        else:
            profiles=identity_check(rt,edge) if cases else []
        if profiles:
            cases=collect_high_value({ev.evidence_id:ev},profiles)
        result.update(stage=ev.stage,stop=trace["stop"],claims=trace["claims"],shown=shown,
                visible=all(s["span_id"] in shown for s in x["spans"]) if x["spans"] else None,
                B=bool(cases),A=any(c.evidence_type.value.startswith("DISTINGUISHED") for c in cases),
                cases=[c.model_dump(mode="json") for c in cases],profiles=profiles,
                independent=basis["status"]=="INDEPENDENT",status=basis["status"],basis=basis,
                evidence=ev.model_dump(mode="json"),issues=trace["issues"],steps=trace["steps"],map=rows)
    if getattr(rt.model,"v89",False):
        from .v89 import disposition
        result["assessment"]=disposition(result)
    result.update(seconds=round(time.time()-begin,2),cost=Counter(q["kind"] for q in rt.ledger.rows if q["relation"]==fp))
    save(path,result)
    rt.ledger.relation=""
    print(k,x["id"],result["stop"],result["stage"],result["B"],rt.ledger.count("model"),flush=True)
    return result


def summary(r):
    return dict(id=r["id"],accepted=[c["statement"][:200] for c in r["claims"][:5]],
                B=r["B"],A=r["A"],independence=r["status"],state=r["stop"],gap=r["issues"][-2:])


def action_key(a):
    return (a.get("mode"),normalized(a.get("query","")) if a.get("mode")=="behavior_search" else a.get("id"))


def experiment(rt,key,mode):
    import copy
    d=prepare(rt,key)
    def index(data):
        return {x["id"]:x for x in data["pool"]}
    table=index(d)
    rank=d["ranking"]
    target=Paper.model_validate(d["target"])
    def branch(name,initial=None):
        path=ROOT/(key+"-"+name+".json")
        b=read(path) if path.exists() else dict(name=name,key=key,actions=[],read=[],stop="",extra=[],pending=[],
                                                initial=initial or [],material={},growth=[])
        rt.ledger.tag=key+"/"+name
        return b,path
    def execute(b,path,lookup):
        batch=[]
        for i in b["pending"]:
            x=copy.deepcopy(lookup[i])
            if i in b["material"]:
                x=b["material"][i]
            if "spans" not in x:
                material(rt,d,x)
                b["material"][i]=x
                save(path,b)
            batch.append(x)
        def work(x):
            local=Runtime()
            local.ledger.tag=rt.ledger.tag
            try:
                return deep(local,d,x)
            finally:
                local.web.client.close()
                local.store.db.close()
        def record(r):
            assert r["id"]==b["pending"][0]
            b["read"].append(r["fp"])
            b["pending"].pop(0)
            save(path,b)
        if len(batch)>1 and b["name"] not in ("Adaptive","Auto"):
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=3) as pool:
                for result in pool.map(work,batch):
                    record(result)
        else:
            for x in batch:
                record(deep(rt,d,x))
        rt.ledger.rows=lines(rt.ledger.path)
    def action(b,path,a,shown):
        b["actions"].append(dict(action=a,shown=shown,at=time.time(),after=list(b["read"])))
        if a["op"]=="inspect":
            b["pending"]=a["ids"].copy()
        if a["op"] in ("finish","invalid"):
            b["stop"]=a["op"]
        save(path,b)
    def loadrefs(b):
        return [read(ROOT/"relations"/(f+".json")) for f in b["initial"]+b["read"]]
    if mode!="auto":
        for name in ("M2","M0","M1"):
            b,path=branch(name)
            if not b["actions"]:
                shown=rank[:6]
                if name=="M2":
                    random.Random(42).shuffle(shown)
                    a=decide(rt,d,[table[i] for i in shown],[],min(3,len(shown)),{},[],True) if shown else dict(op="invalid",reason="empty")
                elif name=="M1":
                    a=dict(op="inspect",ids=rank[:3],reason="frozen tier then metadata order")
                else:
                    pool=[(Paper.model_validate(x["paper"]),x["sources"]) for x in d["pool"]]
                    selected=sample_citations(target,pool,Scope(candidates_per_work=3,pilot_works=0,all_candidates=False,seed=42))
                    shown=[]
                    a=dict(op="inspect",ids=[next(x["id"] for x in d["pool"] if x["paper"]==p.paper.model_dump(mode="json")) for p in selected],
                           reason=[p.sample_reason for p in selected])
                action(b,path,a,shown)
            execute(b,path,table)
            if name=="M2":
                shared=b["read"]
        if mode=="e1" or not shared:
            return
        b,path=branch("Fixed",shared)
        if not b["actions"]:
            used={r["id"] for r in loadrefs(b)}
            action(b,path,dict(op="inspect",ids=[i for i in rank if i not in used][:3],reason="remaining rule order"),[])
        execute(b,path,table)
    else:
        shared=[]
    b,path=branch("Auto" if mode=="auto" else "Adaptive",shared)
    adaptive(rt,d,b,path,execute,action,loadrefs)


def manifest():
    files=sorted(Path("src/citationscope").glob("*.py"))+sorted(Path("prompts").glob("*.md"))+[TARGETS]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    import subprocess
    data=dict(head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        model=MODEL,reader=digest([hashes[str(Path("src/citationscope")/(k+".py"))] for k in
            (("v61","v62","v63","v64","v65","v66","v67","analysis","locator","high_value") + (("v72","v7") if V72 else ()) + (("v73",) if V73 else ()))]+
            [hashes[str(Path("prompts/facts_v67.md"))]]),files=hashes,limits=LIMIT,seed=42,workers=1,
            max_relations=45,max_per_target=15,per_relation_steps=8,per_relation_requests=12,
            initial_pool=60,previews=12,display=6,adaptive_pool=100,adaptive_previews=18)
    path=ROOT/"manifest.json"
    if not path.exists():
        save(path,data)
    if read(path)["reader"]!=data["reader"]:
        if not list(ROOT.glob("*-M2.json")) and not list(ROOT.glob("*-Auto.json")):
            save(ROOT/"precheck-manifest.json",read(path))
            save(path,data)
        elif not (ROOT/"freeze.json").exists():
            raise RuntimeError("Reader changed after selection. Use a new output directory.")
    if not (ROOT/"freeze.json").exists():
        save(ROOT/"execution.json",dict(current=data,original=read(path)["reader"],
                  model_rpm=Settings().openai_requests_per_minute,fixed_workers=6,adaptive_workers=2))
    print("plan", {k:v for k,v in data.items() if k!="files"})


def adaptive(rt,d,b,path,execute,action,loadrefs):
    import copy
    from .retrieval import Retrieval
    seen={action_key(x["action"]) for x in b["actions"] if x["action"]["op"]=="expand"}
    table={x["id"]:copy.deepcopy(x) for x in d["pool"]+b["extra"]}
    table.update(b["material"])
    ready=d["ranking"]+[i for i in b["material"] if i not in d["ranking"]]
    while not b["stop"]:
        execute(b,path,table)
        results=loadrefs(b)
        used={r["id"] for r in results}
        remaining=6-len(results)
        if not remaining or len(b["actions"])>=5 or rt.ledger.count("model")>=180:
            b["stop"]="reading_cap" if not remaining else "decision_or_request_cap"
            break
        ids=[i for i in ready if i not in used]
        if V72:
            from .v72 import revisit
            ids=revisit(ids,table,b)
        modes={}
        if sum(x["action"]["op"]=="expand" for x in b["actions"])<2:
            if len(ready)<18:
                if set(d["order"])-set(ready):
                    modes["next_page"]="preview remaining metadata"
                if len(table)<100:
                    modes["behavior_search"]="query from current target and unresolved need"
            eligible=[i for i in ids[:6] if not table[i].get("spans") and ("public_version",i) not in seen]
            if eligible:
                modes["public_version"]=eligible
            people=[r["id"] for r in results if ("identity",r["id"]) not in seen and not r["A"]]
            if people:
                modes["identity"]=people
        if not ids and not modes:
            b["stop"]="tools_exhausted"
            break
        a=decide(rt,d,[table[i] for i in ids[:6]],[summary(r) for r in results],remaining,modes,b["growth"][-2:])
        action(b,path,a,ids[:6])
        if a["op"]!="expand":
            continue
        mode=a["mode"]
        key=action_key(a)
        change=dict(mode=mode,external=0,previewed=[],remaining=18-len(ready))
        if key in seen and mode!="next_page":
            change["status"]="duplicate_no_request"
        elif mode=="identity":
            edge=edge_for(d,table[a["id"]])
            change["id"]=a["id"]
            change["profiles"]=identity_check(rt,edge)
            change["status"]="verified" if change["profiles"] else "unresolved"
        elif mode=="public_version":
            i=a["id"]
            new=copy.deepcopy(table[i])
            material(rt,d,new,True)
            if new["doc"] and new["doc"]!=table[i]["doc"]:
                table[i]=b["material"][i]=new
                change["status"]="relocalized"
                ids.remove(i)
                ready.remove(i)
                ready.insert(0,i)
            else:
                change["status"]="no_alternate_document"
        else:
            choices=[i for i in d["order"] if i not in ready]
            if mode=="behavior_search":
                pool=list(table.values())
                choices=[]
                raw=[]
                target=Paper.model_validate(d["target"])
                tools=Retrieval(rt.sch)
                source=next((s for s in ("openalex","arxiv","crossref") if tools.catalog().get(s,{}).get("available")),None)
                if source:
                    resp=tools.search(source,a["query"])
                    change.update(source=source,status=str(resp.status))
                    ingest(target,[Paper.model_validate(v) for v in d["versions"]],
                           [Paper.model_validate(v) for v in resp.results],pool,source+" search lead",100,d["start"],raw)
                    for x in pool[len(table):]:
                        b["extra"].append(x)
                        table[x["id"]]=x
                        choices.append(x["id"])
                else:
                    change["status"]="unavailable"
                change.update(external=len(choices),raw=raw)
            for i in choices[:min(6,18-len(ready))]:
                material(rt,d,table[i])
                b["material"][i]=table[i]
                change["previewed"].append(i)
            ready=change["previewed"]+ready
        seen.add(key)
        b["growth"].append(change)
        save(path,b)
    save(path,b)


def dry():
    manifest()
    data=[]
    for t in read(TARGETS):
        path=ROOT/(t["key"]+"-snapshot.json")
        if path.exists():
            d=read(path)
            for n in d["notes"]:
                data.append(dict(key=t["key"],source=n["source"],status=n["status"],count=n.get("count"),pool=len(d["pool"])))
    write_csv(ROOT/"sources.csv",data)
    save(ROOT/"dry-run.json",dict(targets=len(read(TARGETS)),initial=60,preview=12,show=6,
        E1=dict(M0=3,M1=3,M2=3),E2=dict(shared="M2",fixed_extra=3,adaptive_extra=3),limits=LIMIT,
        reserved=Counter(x["kind"] for x in lines(ROOT/"requests.jsonl"))))


def main():
    global ROOT
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["dry","sources","smoke","paired","resume","auto","report"])
    parser.add_argument("--out",type=Path,default=ROOT)
    opts=parser.parse_args()
    ROOT=opts.out
    ROOT.mkdir(exist_ok=True,parents=True)
    if (ROOT/"freeze.json").exists() and opts.mode not in {"dry","report"}:
        print("Already frozen. Use report to recompute or a fresh --out.")
        return
    if opts.mode=="report":
        from .v7_report import report
        return report(ROOT)
    if opts.mode=="dry":
        return dry()
    if opts.mode=="auto" and any(ROOT.glob("*-M2.json")):
        parser.error("Use a new --out for autonomous investigation")
    rt=Runtime()
    with rt.store.lease("v7:"+ROOT.name,ttl=60,wait=False,renew=True) as acquired:
        if not acquired:
            raise RuntimeError("already running")
        if not rt.preflight():
            raise RuntimeError("preflight failed")
        if V72:
            from .v72 import inputs
            inputs(rt,ROOT,TARGETS)
        else:
            sources(rt)
        targets=[t["key"] for t in read(TARGETS)]
        for key in targets:
            freeze_pool(rt,key)
        dry()
        if opts.mode=="sources":
            return
        if opts.mode=="auto":
            for key in targets:
                experiment(rt,key,"auto")
            return
        if opts.mode=="smoke" or not V71:
            experiment(rt,targets[0],"paired")
        if opts.mode=="smoke":
            return
        from concurrent.futures import ThreadPoolExecutor
        def worker(key):
            local=Runtime()
            try:
                experiment(local,key,phase)
            finally:
                local.web.client.close()
                local.store.db.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            for phase in ("e1","paired"):
                list(executor.map(worker,targets if V71 else targets[1:]))


if __name__=="__main__":
    main()
