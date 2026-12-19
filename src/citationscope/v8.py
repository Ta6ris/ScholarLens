"""One retrieval, one frozen portfolio, one investigator per independent relation."""
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import v7 as core, v71
from .identity import Identities
from .v7 import Paper, normalized, read, save, digest, lines

CONFIG=Path("configs/v8.json")


def configure(root,config):
    core.V88=config.get("version")=="8.8"
    core.V89=config.get("version")=="8.9"
    core.V87=core.V89 or core.V88 or config.get("version")=="8.7"
    core.V86=core.V87 or config.get("version")=="8.6"
    core.IDENTITY_RPM=config.get("rpm",20)
    core.V85=core.V86 or config.get("version")=="8.5"
    core.V84=core.V85 or config.get("version")=="8.4"
    core.V83=core.V84 or config.get("version")=="8.3"
    core.V82=core.V83 or config.get("version")=="8.2"
    core.V81=core.V82 or config.get("version")=="8.1"
    core.ROOT=root
    core.TARGETS=Path(config["works"])
    core.MODEL=config["model"]
    core.SCHOLAR=config["scholar"]["name"]
    core.AFFILIATION=config["scholar"]["affiliation"]
    core.LIMIT=config["budget"]
    core.PER_WORK=config["investigate"]
    core.V71=core.V72=core.V73=True
    if (not 10<=core.PER_WORK<=20 or core.PER_WORK>config["screen"] or
        len(read(core.TARGETS))*core.PER_WORK>(60 if core.V85 else 45) or config["sources"]!=["OpenAlex","Semantic Scholar","arXiv","Crossref"]):
        raise ValueError("Unsupported scope")


def shortlist(d,c,roles):
    """Interleave independent routes before touching PDFs."""
    v71.order(d)
    lo,hi=c["years"]
    rows=[x for x in d["pool"] if lo<=x["paper"]["year"]<=hi]
    for x in rows:
        p=Paper.model_validate(x["paper"])
        text=p.title+" "+(p.abstract or "")
        x["role_hint"]=any(roles.official_roles(a,a.affiliations)[1] for a in p.authors)
        x["resource_hint"]=bool(re.search(r"github\.com|huggingface\.co|open.source|checkpoint|released code",text,re.I))
        x["review_hint"]=bool(re.search(r"survey|review|benchmark|assessment|evaluat|comparison",p.title,re.I))
    rows.sort(key=lambda x:x["sort"])
    queues={
        "direct":[x for x in rows if x["route"]=="direct"],
        "technical":[x for x in rows if x["route"]=="technical"],
        "profile":[x for x in rows if x["role_hint"]],
        "resource":[x for x in rows if x["resource_hint"]],
        "survey":[x for x in rows if x["review_hint"]],
        "impact":sorted(rows,key=lambda x:-(x["paper"]["cited_by_count"] or 0)),
        "relevance":rows}
    chosen={}
    while len(chosen)<min(c["screen"],len(rows)):
        for route,queue in queues.items():
            x=next((x for x in queue if x["id"] not in chosen),None)
            if x:
                x["entry"]=route
                chosen[x["id"]]=x
                if len(chosen)==c["screen"]:
                    break
    return list(chosen.values())


def worker(job):
    mode,d,x=job
    rt=core.Runtime()
    rt.ledger.tag=d["key"]+"/"+mode
    try:
        if mode=="read":
            rt.model.portfolio=True
            rt.model.global_order=core.V82
            rt.model.close_review=core.V83
            if core.V84:
                result=read(core.ROOT/(d["key"]+"-global.json"))
                if digest(result)!=read(core.ROOT/"selection.json")["targets"][d["key"]]["decision"]:
                    raise ValueError("changed contribution profile")
                rt.model.contributions=result["contributions"]
                rt.model.v89=getattr(core,"V89",False)
                rt.model.v88=getattr(core,"V88",False)
                rt.model.v87=getattr(core,"V87",False)
                rt.model.evidence_chain=core.V85
                rt.model.restored=core.V85 and bool(x.get("restored"))
            return core.deep(rt,d,x)
        path=core.ROOT/"screen"/(d["key"]+"-"+x["id"]+".json")
        if not path.exists():
            core.material(rt,d,x)
            save(path,x)
        return read(path)
    finally:
        rt.web.client.close()
        rt.store.close()


def screen(rt,c):
    if core.V81:
        from .v81 import screen as expanded_screen
        return expanded_screen(rt,c)
    roles=Identities(rt.sch,0)
    jobs=[]
    for t in read(core.TARGETS):
        key=t["key"]
        d=core.freeze_pool(rt,key)
        if not c["years"][0]<=d["target"]["year"]<=c["years"][1]:
            raise ValueError("target outside scope")
        path=core.ROOT/(key+"-shortlist.json")
        if not path.exists():
            rt.ledger.tag=key+"/metadata"
            save(path,shortlist(d,c,roles))
        jobs.extend(("screen",d,x) for x in read(path))
    with ThreadPoolExecutor(c["workers"]) as pool:
        for x in pool.map(worker,jobs):
            print(x["id"],bool(x["doc"]),len(x["spans"]),flush=True)

def triage(job):
    key,title,n,batch=job
    path=core.ROOT/"batches"/f"{key}-{n}.json"
    if path.exists():
        return read(path)
    rt=core.Runtime()
    try:
        rt.ledger.tag=key+"/triage"
        cards=[dict(id=x["id"],title=x["paper"]["title"],profile_lead=x["role_hint"],
                    passages=[dict(text=s["text"],section=s["section"],grouped=s["grouped"],
                                   location=s["location"]) for s in x["spans"]]) for x in batch]
        request=dict(target=title,cards=cards)
        if core.V81:
            request["scope"]=("Assess evidence potential, not final positivity. Distinguish a concrete downstream "
                "adaptation or controlled intervention tested directly on the target from a passing benchmark. "
                "A concrete change with measured outcomes is worth investigating even if its benefits belong "
                "to the citing authors. Do not infer a distinction or a benefit from a name alone.")
        reply=rt.model.ask("v8_screen",request)
        if reply is None:
            raise RuntimeError("triage unavailable")
        save(path,reply)
        return reply
    finally:
        rt.web.client.close()
        rt.store.close()


def rank(rows,replies):
    by_id={x["id"]:x for x in rows}
    for batch,reply in replies:
        allowed={x["id"] for x in batch}
        for i,a in enumerate(reply.get("items") or []):
            if not isinstance(a,dict) or not isinstance(a.get("id"),str) or a["id"] not in allowed:
                continue
            x=by_id[a["id"]]
            if (type(a.get("priority"))!=int or not 0<=a["priority"]<=3 or
                type(a.get("span"))!=int or not 1<=a["span"]<=len(x["spans"]) or
                a.get("route") not in ("method","evaluation","resource","profile","survey","other")):
                continue
            x["lead"]=dict(a,position=i)
            allowed.remove(a["id"])
    quotas=dict(method=4,evaluation=4,resource=2,profile=3,survey=2,other=1)
    counts=core.Counter()
    for x in rows:
        x.setdefault("lead",dict(priority=1 if x["spans"] else -1,route="other",position=99,why="fallback"))
    ranked=[]
    while rows:
        def order(x):
            a=x["lead"]
            route=a["route"]
            return (-a["priority"],counts[route]>=quotas[route],not x["role_hint"],
                    a["position"],x["tier"],x["sort"])
        x=min(rows,key=order)
        counts[x["lead"]["route"]]+=1
        rows.remove(x)
        ranked.append(x)
    return ranked


def portfolio(c):
    root=core.ROOT
    if (root/"selection.json").exists():
        return
    jobs=[]
    pools={}
    for t in read(core.TARGETS):
        key=t["key"]
        rows=[read(root/"screen"/(key+"-"+x["id"]+".json")) for x in read(root/(key+"-shortlist.json"))]
        pools[key]=rows
        visible=[x for x in rows if x["spans"]]
        jobs.extend((key,t["title"],i,visible[i:i+6]) for i in range(0,len(visible),6))
    with ThreadPoolExecutor(c["workers"]) as pool:
        replies=list(pool.map(triage,jobs))
    frozen={}
    for key,rows in pools.items():
        ordered=rank(rows,[(j[3],a) for j,a in zip(jobs,replies) if j[0]==key])
        if core.V81:
            from .v81 import rerank
            ordered=rerank(ordered)
        if len(ordered)<max(c["cutoffs"]):
            raise ValueError("scope too small")
        save(root/(key+"-ranked.json"),ordered)
        frozen[key]=dict(snapshot=digest(read(root/(key+"-snapshot.json"))),ranking=digest(ordered),
                         selected=[x["id"] for x in ordered[:c["investigate"]]])
    save(root/"selection.json",dict(config=c,targets=frozen,works=read(core.TARGETS)))


def focus(packet,st):
    """Decisions stay with the reader. Never rewrite a rejected proposal as valid."""
    steps=st["steps"]
    saved=st["records"]
    stale=0
    for s in reversed(steps):
        if s.get("new"):
            break
        stale+=1
    packet.pop("evidence_check",None)
    packet["investigation"]=dict(
        steps_left=packet["remaining"],turns_without_saved_fact=stale,
        verified_kinds=sorted({r["kind"] for r in saved.values()}),
        review=("Identify speaker, precise object and beneficiary before submitting. "
                "Check whether the citing authors, the cited work, or a whole family produced a result. "
                "In each statement name the actor, action and target explicitly. Use only supported "
                "fields. For an assessment require an advantage specific to the target, not a benefit "
                "of the new method or generic class. A result against the target is not target praise. "
                "For a passive clause or ambiguous pronoun use a marked corroborating passage or leave "
                "the attribution unresolved. A benchmark or code dependency alone does not imply inheritance."),
        decision=("Save well-supported facts now. Check visible claims and the unseen index for a distinct "
                  "positive, limitation or substantive change. Open anchor:N only if the identified passage "
                  "could change a concrete conclusion. Navigation hints cannot support facts. Once sufficient, "
                  "finish with facts=[] if no new claim and note any remaining uncertainty in question. "
                  "Do not re-propose rejected or saved facts to fill the final turn. "
                  "Explicitly separate missing evidence from negative evidence."),
        closing=("You have saved evidence. Prefer a clean finish unless one specific material gap has "
                 "a new, identified source. A failed submission is not itself a reason to keep searching."
                 if saved and (stale>=1 or packet["remaining"]<=2) else
                 "On the last available turn finish and give only supported facts or abstain."))


def run(c):
    root=core.ROOT
    selection=read(root/"selection.json")
    if c!=selection["config"] or read(core.TARGETS)!=selection["works"]:
        raise ValueError("scope changed")
    if core.V86:
        if read(root/"identity-freeze.json")["selection"]!=digest(selection):
            raise ValueError("identity audit does not match")
    reader=digest({str(f):core.hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in [*Path("src/citationscope").glob("*.py"),*Path("prompts").glob("*.md")]})
    manifest=dict(reader=reader,selection=digest(selection),model=core.MODEL,limits=core.LIMIT)
    path=root/"manifest.json"
    if path.exists() and read(path)!=manifest:
        raise RuntimeError("changed reader or selection")
    save(path,manifest)
    jobs=[]
    for key,freeze in selection["targets"].items():
        d=read(root/(key+"-snapshot.json"))
        ranked=read(root/(key+"-ranked.json"))
        if digest(d)!=freeze["snapshot"] or digest(ranked)!=freeze["ranking"]:
            raise ValueError("input changed")
        rows=ranked[:c["investigate"]]
        if [x["id"] for x in rows]!=freeze["selected"]:
            raise ValueError("selection mismatch")
        jobs.append([("read",d,x) for x in rows])
    with ThreadPoolExecutor(c["workers"]) as pool:
        list(pool.map(worker,[job for batch in zip(*jobs,strict=True) for job in batch]))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["select","read"])
    parser.add_argument("--config",type=Path,default=CONFIG)
    parser.add_argument("--out",type=Path,default=Path("outputs/v8-main-01"))
    args=parser.parse_args()
    c=read(args.config)
    root=args.out
    root.mkdir(exist_ok=True,parents=True)
    configure(root,c)
    if (root/"freeze.json").exists():
        raise RuntimeError("run already frozen")
    rt=core.Runtime()
    with rt.store.lease("v8:"+root.name,ttl=90,wait=False,renew=True) as ok:
        if not ok:
            raise RuntimeError("already running")
        if core.V86 and args.mode=="select":
            raise ValueError("Use the frozen identity audit, never reselect.")
        if args.mode=="select":
            if (root/"selection.json").exists():
                return
            if core.V84:
                from .v84 import select
                return select(c)
            if not rt.preflight():
                raise RuntimeError("preflight failed")
            if core.V83:
                core.sources(rt)
                screen(rt,c)
            if core.V82:
                from .v82 import select
                return select(rt,c)
            core.sources(rt)
            screen(rt,c)
            portfolio(c)
        else:
            run(c)


if __name__=="__main__":
    main()
