"""One-pass contribution-aware selection from frozen, unlabelled preview inputs."""
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from . import v7 as core, v81, v82
from .v7 import read, save, digest, normalized
from .fulltext import clean

ROLES={"method","model","dataset","benchmark","tool","task","theory"}


def preceding(span,blocks):
    hits=[clean(b.text) for b in blocks if not b.reference and b.page==span["page"]
          and span["text"] in clean(b.text)]
    if len(hits)!=1 or hits[0].count(span["text"])!=1:
        return ""
    head=hits[0].split(span["text"],1)[0].strip()
    return re.split(r"(?<=[.!?])\s+",head)[-1][-220:]


def card(rt,d,x,db,*,scholar=None,people=None):
    edge=core.edge_for(d,x)
    doc=core.Document.model_validate(x["doc"])
    if not all(s["version"]==doc.sha256 for s in x["spans"]):
        raise ValueError("preview version mismatch")
    blocks=core.read_document(doc,edge.paper,rt.store)
    hints=[]
    for i,a in enumerate(edge.paper.authors,1):
        if normalized(a.name)==normalized(core.SCHOLAR if scholar is None else scholar):
            continue
        for claim in db.get(normalized(a.name),[]):
            hints.append(dict(position=i,name=a.name,title=claim["title"],
                match="institution" if v81.aligned(a,claim) else "name only"))
    if hints:
        verified={(q["author_position"],h["title"]) for q in (v81.profiles(rt,edge,doc) if people is None else people)
                  for h in q["distinctions"]}
        for h in hints:
            if (h["position"],h["title"]) in verified:
                h["match"]="verified"
    return dict(id=x["id"],title=edge.paper.title,abstract=(edge.paper.abstract or "")[:420],
        distinctions=hints,anchors=max(s["other_anchors"] for s in x["spans"])+1,
        passages=[dict(section=s["section"][:90],group=s["grouped"],location=s["location"],
            before=preceding(s,blocks),text=s["text"],after=s["next_sentence"]) for s in x["spans"]])


def order(t,c,db):
    key=t["key"]
    modern=c.get("version")=="8.5"
    d,rows=v82.candidates(Path(c["inputs"][key] if modern else c["inputs"]),key)
    if d["target"]["doi"]!=t["doi"] or len(rows)!=c["screen"]:
        raise ValueError("unpaired inputs")
    rt=core.Runtime()
    root=core.ROOT
    try:
        if modern:
            from .v85 import restore
            restore(rt,d,rows)
        cards=[card(rt,d,x,db) for x in rows if x["spans"]]
        ids={x["id"] for x in cards}
        n=c["investigate"]
        if len(ids)<n or len(ids)!=len(cards):
            raise ValueError("invalid candidate pool")
        request=dict(target=t["title"],abstract=d["target"]["abstract"],count=n,cards=cards)
        path=root/(key+"-global.json")
        inputs=root/(key+"-cards.json")
        if path.exists():
            if read(inputs)!=request:
                raise ValueError("changed cards")
            result=read(path)
        else:
            save(inputs,request)
            rt.ledger.tag=key+"/global"
            rt.model.settings=rt.model.settings.model_copy(update={"model_timeout":420,"model_retries":0})
            result=rt.model.ask("v85_order" if modern else "v84_order",request)
        if (not v82.validated(result,ids,n) or not isinstance(result.get("contributions"),list)
                or not result["contributions"] or any(not isinstance(v,str) or v.partition(":")[0].strip().lower() not in ROLES
                       for v in result["contributions"])
                or not isinstance(result.get("reasons"),list) or len(result["reasons"])!=n):
            raise RuntimeError("invalid single global decision for "+key)
        save(path,result)
    finally:
        rt.web.client.close()
        rt.store.close()
    picks=result["ids"]
    reasons=dict(zip(picks,result["reasons"]))
    rows.sort(key=lambda x:picks.index(x["id"]) if x["id"] in picks else n)
    for x in rows:
        x["lead"]=dict(route="global",why=reasons.get(x["id"],""))
    save(root/(key+"-ranked.json"),rows)
    save(root/(key+"-snapshot.json"),d)
    return key,dict(snapshot=digest(d),ranking=digest(rows),selected=picks,compared=len(ids),
                    decision=digest(result),inputs=digest(request))


def select(c):
    works=read(core.TARGETS)
    if c.get("version")=="8.5":
        from .v85 import directory
        rt=core.Runtime()
        try:
            db=directory(rt,c)
        finally:
            rt.web.client.close()
            rt.store.close()
    else:
        db=read(Path(c["inputs"])/"directory.json")
    save(core.ROOT/"directory.json",db)
    with ThreadPoolExecutor(max_workers=2) as pool:
        targets=dict(pool.map(lambda t:order(t,c,db),works))
    save(core.ROOT/"selection.json",dict(config=c,targets=targets,works=works))


def guide(packet,st):
    packet["target_contributions"]=st["contributions"]
    packet["investigation"]["review"]+=(
        " Separate task, dataset, evaluation, tool and method. For explicitly coordinated "
        "benchmarks sharing a first-party evaluation predicate, submit ACTUAL_USE with joint:true "
        "and the whole source sentence in source.clause. Never distribute a collective advantage. "
        "For retraining with a single antecedent quote the complete immediate outcome sentence, "
        "including a dataset reference if present. Do not infer inheritance from retraining.")
    if st["steps"] and st["steps"][-1].get("review_close"):
        packet["investigation"]["closing"]=(
            "Your proposed finish had rejections. Only saved records count. Inspect last_receipt. "
            "Correct a grounded error, read for a particular gap, or explicitly leave unsupported "
            "facts unresolved and finish. Do not repeat the same proposal.")


def review_close(st,step,remaining,model):
    """Give the same reader a single post-validation decision within its existing budget."""
    if st.get("before_review") is not None or remaining<2 or model.calls>=model.budget:
        return False
    rejects=[q.get("kind","invalid") for q,issues in zip(step["proposals"],step["reviews"])
             if isinstance(q,dict) and issues and issues[0]!="duplicate_fact"]
    if not rejects:
        return False
    st["before_review"]=list(st["records"])
    st["pending_kinds"]=[k if isinstance(k,str) else "invalid" for k in rejects]
    step["review_close"]=True
    return True


def shared_use(f,row,edge):
    """Accept coordinated benchmark use only, without promoting a collective result."""
    from .v71 import alias
    if (f.kind!="ACTUAL_USE" or not f.joint or not row.get("grouped")
            or row.get("location")!="body" or f.clause!=row["text"] or len(f.evidence)!=1):
        return False
    name=alias(edge.target)
    marker=row["anchor"]
    if not name or not marker or len(name)<3 or f.clause.count(marker)!=1:
        return False
    if re.search(r"\b(?:no|not|except|never|only|instead|without|neither|either|hypothetical)\b",f.clause,re.I):
        return False
    # Require a literal target-marker pair as one of the two coordinated objects.
    prefix=r"\(" if marker.endswith(")") and "(" not in marker else ""
    obj=re.escape(name)+r"\s*"+prefix+re.escape(marker)
    peer=r"[\w-]+(?:\s*(?:\[\d+\]|\([^()]{1,55}\d{4}[a-z]?\)))?"
    predicate=(r"(?:Also, )?we (?:(?:evaluated?|test(?:ed)?|benchmark(?:ed)?) our "
               r"(?:model|method|system|approach)|confirm [\w-]+[’']s effectiveness) on "
               r"(?:(?:both|two) (?:(?:well-established|[A-Z]{2,6}) ){0,2}(?:datasets|benchmarks):? )?")
    return bool(re.fullmatch(predicate+"(?:"+obj+" and "+peer+"|"+peer+" and "+obj+r")\.",
                             f.clause,re.I))


def adjacent_use(f,row,edge,problem):
    from .v71 import alias
    if (problem not in {"current_actor_required","training_action_missing","use_action_missing","purpose_missing"}
            or f.kind not in {"ACTUAL_USE","BASELINE_RETRAINING"} or f.joint or row.get("grouped")
            or row.get("location")!="body" or len(f.evidence)!=2):
        return False
    name=alias(edge.target)
    if not name or len(name)<3 or not row["anchor"] or row["text"].count(row["anchor"])!=1:
        return False
    subject=row["text"].strip()
    if row["anchor"].casefold()!=name.casefold():
        subject=subject.replace(row["anchor"]," ").strip()
    if not re.fullmatch(re.escape(name)+r"\s+is (?:an?|the) (?:[\w-]+ ){0,6}"
                        r"(?:model|agent|system|network|architecture|framework)"
                        r"(?: (?:on|for|that|which) [\w -]+)?\.",subject,re.I):
        return False
    if re.search(r"\b(and|or|other|another|using|with|uses?|based on|extends?|adapts?|unlike|not|without|may|could|would|if|instead|compared|via|including|implements?|replaces?|from|against|like|contains?|combines?|supports?)\b",subject,re.I):
        return False
    if f.kind=="BASELINE_RETRAINING":
        return bool(re.fullmatch(r"We (?:re-?)?train(?:ed)? (?:it|this model) on (?:the )?"
                                 r"[\w-]+(?: \[\d+\])? (?:dataset|corpus)\.",row["following"],re.I))
    return bool(re.fullmatch(r"We (?:used?|employ(?:ed)?) (?:it|this model) as (?:a|the) "
                             r"(?:baseline|backbone|encoder|decoder)\.",row["following"],re.I))
