"""Global comparison of raw preview cards and local evidence checks."""
from pathlib import Path
import random
import re
from . import v7 as core
from .v7 import read,save,digest


def candidates(root,key):
    # Use the raw, pre-ranking fields only. Discard lead, rank, old decisions and all labels.
    hashes=read(root/"freeze.json")
    for name in (key+"-snapshot.json",key+"-ranked.json"):
        if core.hashlib.sha256((root/name).read_bytes()).hexdigest()!=hashes[name]:
            raise ValueError("changed frozen inputs")
    data=read(root/(key+"-snapshot.json"))
    fields=("id","paper","sources","overlap","origin","institution_hint","doc","ref","spans","tier")
    rows=[{k:x[k] for k in fields if k in x} for x in read(root/(key+"-ranked.json"))]
    rows.sort(key=lambda x:x["id"])
    random.Random(42).shuffle(rows)
    return data,rows


def validated(reply,ids,count):
    if not isinstance(reply,dict):
        return False
    picks=reply.get("ids")
    return (isinstance(picks,list) and len(picks)==count and
            all(isinstance(x,str) and x in ids for x in picks) and len(set(picks))==count)


def order(job):
    t,c=job
    key=t["key"]
    root=core.ROOT
    if c.get("version")=="8.3":
        d=read(root/(key+"-snapshot.json"))
        rows=[read(root/"screen"/(key+"-"+x["id"]+".json")) for x in read(root/(key+"-shortlist.json"))]
        rows.sort(key=lambda x:x["id"])
        random.Random(42).shuffle(rows)
    else:
        d,rows=candidates(Path(c["inputs"]),key)
    if d["target"]["doi"]!=t["doi"] or (c.get("version")!="8.3" and len(rows)!=c["screen"]):
        raise ValueError("unpaired target")
    save(root/(key+"-snapshot.json"),d)
    cards=[dict(id=x["id"],title=x["paper"]["title"],profile=x["institution_hint"],
                passages=[dict(text=s["text"],group=s["grouped"],location=s["location"]) for s in x["spans"]])
           for x in rows if x["spans"]]
    ids={x["id"] for x in cards}
    path=root/(key+"-global.json")
    n=c["investigate"]
    if len(ids)<n:
        raise ValueError(f"{key}: only {len(ids)} anchored candidates")
    if not path.exists():
        rt=core.Runtime()
        rt.ledger.tag=key+"/rerank"
        rt.model.settings=rt.model.settings.model_copy(update={"model_timeout":300})
        try:
            request=dict(target=t["title"],count=n,cards=cards)
            for i in range(2):
                reply=rt.model.ask("v82_order",request)
                if validated(reply,ids,n):
                    save(path,reply)
                    break
                request["repair"]="Supply exactly count unique valid ids from the provided cards."
            else:
                raise RuntimeError("no valid global selection")
        finally:
            rt.web.client.close()
            rt.store.close()
    reply=read(path)
    assert validated(reply,ids,n)
    picks=reply["ids"]
    why=reply.get("reasons")
    for x in rows:
        i=picks.index(x["id"]) if x["id"] in picks else n
        x["lead"]=dict(route="global",why=why[i] if i<n and isinstance(why,list) and len(why)==n else "")
    # Only first n are ranked. Remaining records are retained for coverage audit.
    rows.sort(key=lambda x:picks.index(x["id"]) if x["id"] in picks else n)
    save(root/(key+"-ranked.json"),rows)
    return key,dict(snapshot=digest(d),ranking=digest(rows),selected=picks,compared=len(ids))


def select(rt,c):
    from .v81 import registry
    from concurrent.futures import ThreadPoolExecutor
    registry(rt)
    works=read(core.TARGETS)
    with ThreadPoolExecutor(max_workers=2) as pool:
        frozen=dict(pool.map(order,[(t,c)for t in works]))
    save(core.ROOT/"selection.json",dict(config=c,targets=frozen,works=works))

def inheritance(f,row,edge,problem):
    """Require a direct actor -> inheritance predicate -> named target in one bound sentence."""
    if (problem not in {"current_actor_required","inheritance_missing","use_action_missing"}
            or f.kind not in {"METHOD_ADOPTION","METHOD_EXTENSION"} or f.joint
            or row.get("grouped") or row.get("location")!="body"):
        return problem
    from .v71 import alias
    target=alias(edge.target)
    text=row["text"]
    marker=row["anchor"]
    if (len(target)<3 or not marker or text.count(marker)!=1 or f.clause and f.clause!=text
            or re.search(r"\b(?:not|without|no|never|may|might|could|would|will|if|plan|intend|future|"
                         r"potentially|unlike|instead|rather|baseline|compare\w*|but|whereas|while)\b|;",text,re.I)):
        return problem
    name=edge.paper.title.partition(":")[0].strip()
    actor=r"(?i:our (?:proposed )?(?:model|architecture|approach|system|framework|method))"
    if (re.fullmatch(r"[A-Za-z][\w-]{2,32}",name) and ":" in edge.paper.title
            and name.casefold()!=target.casefold() and sum(c.isupper() for c in name)>=2):
        actor+="|"+re.escape(name)
    predicate=r"(?i:built (?:on|upon)|based on|derived from)"
    obj=r"(?i:(?:the )?(?:pretrained )?"+re.escape(target)+r")(?![\w-])"
    direct=r"(?<![\w-])(?:"+actor+r")\s+(?:(?:is|was) )?"+predicate+" "+obj
    inverted=r"^\s*"+predicate+" "+obj+r"[^.;,]{0,110},\s*(?:"+actor+r")\s+[a-z]+"
    match=re.search(direct+"|"+inverted,text)
    if not match or marker not in text[match.start():match.end()+len(marker)+2]:
        return problem
    if re.search(r"\b(?:and|or|except|versus|vs)\b",match[0],re.I):
        return problem
    if f.kind=="METHOD_EXTENSION":
        mod=f.modification
        if (len(mod.split())<3 or text.count(mod)!=1 or not re.search(
                r"\b(?:modif|adapt(?:ation|ed|ing|s?\b)|replac|reformulat|add(?:ed|ing|ition|s?\b)|introduc|inject|integrat|extend|augment|chang)",mod,re.I)):
            return "modification_missing"
    return None


def priority(text,name):
    from .v81 import SIGNALS
    mentioned=bool(name and re.search(r"(?<!\w)"+re.escape(name)+r"(?![\w-])",text,re.I))
    value=bool(SIGNALS[0].search(text))
    method=bool(SIGNALS[1].search(text))
    return (not mentioned,not value,not method,not bool(SIGNALS[2].search(text)))


def screen(idx,handoff,target):
    """Preserve all preview anchors. Use spare slots for the strongest other body passages."""
    from .v71 import alias
    previous=core.first_screen(idx,handoff)
    keep={x["span_id"] for x in handoff}
    selected=[r for r in previous if r["evidence_id"] in keep]
    name=alias(target)
    other=[r for r in idx.fragments.values() if r["evidence_id"] in idx.bound and r["evidence_id"] not in keep and not r.get("link")]
    other.sort(key=lambda r:(r["location"]!="body",r["grouped"],priority(r["text"],name)))
    return (selected+other)[:5]


def check_gaps(packet,idx,paths,edge):
    from .v71 import alias
    name=alias(edge.target)
    guide=packet["investigation"]
    pending=guide.get("unread_candidates",[])
    candidates=sorted(pending,key=lambda k:priority(idx.bound[paths[k][1]].quote,name))
    packet["strongest_unread"]=[dict(action=k,quote=idx.bound[paths[k][1]].quote[:500]) for k in candidates[:3]]
    guide["review"]+=(
        " Distinguish named current systems from cited baselines. Direct 'our model is based on' "
        "or the citing system itself built on the target may support METHOD_ADOPTION. "
        "For METHOD_EXTENSION require an explicit change and copy the precise modification, including "
        "the change verb. A passive benchmark is not inheritance. Do not invent source fields.")
    if candidates and packet["remaining"]>1:
        guide["closing"]=(
            "Before finish contrast the strongest unread quote with your saved and proposed facts. "
            "If it adds a new target-specific advantage, direct inheritance or limitation, open its "
            "anchor:N now. Otherwise explain the specific overlap or ambiguity in question and stop. "
            "Do not keep opening similar passages once the same claim is covered.")

