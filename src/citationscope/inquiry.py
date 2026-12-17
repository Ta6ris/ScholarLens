"""Agent-selected publication, identity and discovery probes. Never use generated URLs."""
from .models import Paper, same_paper, Citation, Decision
from .scholarly import open_alex_paper, semantic_paper, S2_FIELDS


def enabled(model):
    settings = getattr(model,"settings",None)
    return getattr(settings,"research_level",0)>0 and settings.llm_enabled


def ask(model, task, **data):
    reply = model.ask("inquiry",dict(task=task,**data)) or {}
    model.store.event("inquiry",dict(task=task,reply=reply))
    return reply


def portfolio(model, rows, count, focus):
    candidates = [dict(key=x["key"],title=x["paper"]["title"],domain=x["domain"],
                       contribution=x["contribution_input"][:310],scores=x.get("axes",{}),
                       located=sum(p["located"] for p in x["probes"]),trials=len(x["probes"]),
                       samples=[p["quote"][:150] for p in x["probes"] if p["quote"]][:3]) for x in rows]
    answer = ask(model,"portfolio",count=count,focus=focus,candidates=candidates).get("choices")
    if not isinstance(answer,list):
        return []
    selected = {c["key"]:c["reason"][:300] for c in answer if isinstance(c,dict)
                and isinstance(c.get("key"),str) and isinstance(c.get("reason"),str) and c["reason"].strip()}
    by_key = {x["key"]:x for x in rows}
    if len(selected)!=count or not selected.keys()<=by_key.keys():
        return []
    for k,reason in selected.items():
        by_key[k]["agent_reason"] = reason
    return [by_key[k] for k in selected]


def resolve(model, scholarly, scope, home, matches):
    history = []
    options = [x for x in matches if x["institution_match"]]
    for _ in range(4):
        response = ask(model,"author",name=scope.scholar, candidates=options,
                       homepage=[p.title for p in home[:40]],history=history)
        if response.get("action")=="select":
            key = response.get("id")
            if any(x["id"]==key and x["homepage_title_matches"] for x in options):
                # At least one verified publication must distinguish this author.
                own = next(x for x in options if x["id"]==key)
                others = {t for x in options if x["id"]!=key for t in x["homepage_title_matches"]}
                if set(own["homepage_title_matches"])-others:
                    return key
            break
        idx = response.get("work")
        if response.get("action")!="check" or type(idx)!=int or idx not in range(min(40,len(home))) or idx in history:
            break
        history.append(idx)
        data = scholarly.oa("/works",search=home[idx].title,per_page=5) or {}
        for hit in data.get("results",[]):
            if not same_paper(home[idx],open_alex_paper(hit)):
                continue
            ids = {(a.get("author") or {}).get("id") for a in hit.get("authorships",[])}
            for x in options:
                if x["id"] in ids and home[idx].title not in x["homepage_title_matches"]:
                    x["homepage_title_matches"].append(home[idx].title)
    return ""


def expand(model, scholarly, scope, target, cohort):
    from .discovery import author_overlap
    known = [Citation.model_validate(x) for x in cohort["sample"]]
    pool = [(Paper.model_validate(x["paper"]),x["relations"]) for x in cohort["pool"]]
    results, queries = [], []
    for step in range(4):
        reply = ask(model,"retrieve", target=target.title, abstract=target.abstract[:1200],
                    existing=len(pool),queries=queries,remaining=3-step,
                    results=[dict(index=i,title=p.title,abstract=p.abstract[:240]) for i,p in enumerate(results)])
        if reply.get("action")=="select":
            ids = reply.get("indices")
            if not isinstance(ids,list):
                break
            leads = []
            for i in ids:
                if type(i)!=int or not 0<=i<len(results):
                    continue
                paper = results[i]
                entry = next(((p,links) for p,links in pool if same_paper(p,paper)),None)
                if not entry:
                    entry = (paper,["research_search_unverified"])
                    pool.append(entry)
                p,links = entry
                if not any(same_paper(p,e.paper) for e in leads):
                    leads.append(Citation(target=target,paper=p,relations=links,author_overlap=author_overlap(target,p),
                                          sample_reason="主动检索待核查："+str(reply.get("reason",""))[:250]))
            sample = leads+[x for x in known if not any(same_paper(x.paper,y.paper) for y in leads)]
            cohort["sample"] = [e.model_dump(mode="json") for e in sample[:scope.candidates_per_work]]
            cohort["pool"] = [dict(paper=p.model_dump(mode="json"),relations=v) for p,v in pool]
            cohort["deduplicated_pool"] = len(pool)
            cohort["source_counts"]["research_leads"] = len(leads)
            break
        q = str(reply.get("query","")).strip()[:160]
        if step==3 or not q or q in queries or reply.get("action")!="search":
            break
        queries.append(q)
        if reply.get("source")=="semantic":
            data = scholarly.s2("/paper/search",query=q,limit=10,fields=S2_FIELDS) or {}
            papers = map(semantic_paper,data.get("data") or [])
        else:
            data = scholarly.oa("/works",search=q,per_page=10) or {}
            papers = map(open_alex_paper,data.get("results") or [])
        for p in papers:
            if scholarly.eligible_citing(p,target,scope) and not any(same_paper(p,x) for x in results):
                results.append(p)
        model.store.decision(Decision(trigger="active_search",observation=target.title,action=q,
            tool=str(reply.get("source","openalex")),result=f"累计 {len(results)} 篇候选",
            decision="题名仅作线索，须回到原文核实引用。"))
    cohort["research_queries"] = queries
    return cohort


def people_leads(model, authors, limit):
    """Use actual author IDs only. Never treat a proposed distinction as evidence."""
    selected = {}
    ranked = sorted(authors.values(),key=lambda p:(-len(p["papers"]),p["person_id"]))
    for start in range(0,len(ranked),80):
        if len(selected)>=limit:
            break
        batch = ranked[start:start+80]
        ids = {a["person_id"] for a in batch}
        reply = ask(model,"people",limit=min(6,limit-len(selected)),
            candidates=[dict(id=a["person_id"],name=a["name"],affiliations=a["affiliations"][:2],
                             paper=a["papers"][0]["title"][:100],positions=[p["author_position"] for p in a["papers"][:5]],
                             orcid=bool(a["identifiers"].get("orcid"))) for a in batch])
        rows = reply.get("people")
        if isinstance(rows,list):
            for x in rows[:min(6,limit-len(selected))]:
                if (isinstance(x,dict) and isinstance(x.get("id"),str) and x["id"] in ids
                        and x.get("tool") in ("official","orcid")):
                    selected[x["id"]] = x
    return selected

