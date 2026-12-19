"""Single investigator, paired on frozen bibliographic inputs only."""
import hashlib
import re
from pathlib import Path

from . import v7, v71
from .fulltext import clean
from .research_state import fragment_id


def inputs(rt,root,targets):
    base=Path("outputs/v71-main-01")
    hashes=v7.read(base/"freeze.json")
    for target in v7.read(targets):
        key=target["key"]
        for suffix in ("snapshot","preview"):
            name=f"{key}-{suffix}.json"
            path=base/name
            if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[name]:
                raise ValueError("changed input "+name)
            data=v7.read(path)
            if data["target"]["doi"]!=target["doi"]:
                raise ValueError("unpaired target")
            if suffix=="snapshot":
                v7.save(root/name,data)
                paper=v7.Paper.model_validate(data["target"])
                rt.store.put("verified_versions:"+paper.key,data["versions"][1:])
            else:
                for x in data["pool"]:
                    if x.get("doc"):
                        cache="preview7:"+v7.digest([v7.edge_for(data,x).model_dump(mode="json"),False])
                        rt.store.put(cache,x["doc"])


def adjacent(s,blocks):
    body=next((clean(b.text) for b in blocks if not b.reference and b.number==s.block and b.page==s.page),"")
    if body.count(s.quote)!=1:
        return ""
    tail=body.split(s.quote,1)[1].strip()
    match=re.match(r".{10,380}?[.!?](?=\s|$)",tail)
    return match[0] if match else ""


def attach(idx,blocks):
    idx.neighbors={}
    for ident,s in idx.bound.items():
        after=adjacent(s,blocks)
        if after and not s.marker_grouped and s.location=="body":
            text=s.quote+" "+after
            key=fragment_id(idx.digest,ident,text)
            row=dict(idx.fragments[ident],text=text,evidence_id=key,context_of=ident,same_block=True)
            idx.neighbors[ident]=idx.fragments[key]=row


def linked(f,row,edge,problem):
    if (problem not in {"current_actor_required","use_action_missing"}
            or f.kind not in {"ACTUAL_USE","METHOD_ADOPTION"} or f.joint or row.get("grouped")
            or row.get("location")!="body" or len(f.evidence)!=2):
        return False
    name=v71.alias(edge.target)
    action=row["following"]
    if (len(name)<3 or not re.search(r"(?<!\w)"+re.escape(name)+r"(?![\w-])",row["text"],re.I)
            or re.search(r"\b(?:not|no|without|never|if|might|may|could|would|will|but|rather|instead|except|only)\b|;|\[|\d{4}",action,re.I)
            or not re.match(r"^We (?:use|used|adopt|adopted|build on|built on|employ|employed) (?:the )?"
                            +re.escape(name)+r"(?: (?:as|for|to|in|with|architecture|backbone)\b|[.,])",action,re.I)):
        return False
    from .v64 import support
    return not support(f,dict(row,text=action),edge)


def preview(x,loc,blocks,version):
    options=[]
    for s in loc.excerpts:
        after=adjacent(s,blocks)
        actor=bool(re.search(r"\b(we|our)\b.{0,85}\b(use|adopt|build|extend|modify|train|implement|follow|base)",s.quote,re.I))
        tier=0 if actor and not s.marker_grouped and s.location=="body" else v71.priority(s)
        options.append(((tier,not actor,not v7.METHOD.search(s.section),s.page,s.span_id),s,after))
    seen=set()
    for rank,s,after in sorted(options,key=lambda item:item[0]):
        if s.quote in seen:
            continue
        seen.add(s.quote)
        if len(seen)==1:
            x["tier"]=rank[0]
        x["spans"].append(dict(span_id=s.span_id,text=s.quote,page=s.page,section=s.section,
            marker=s.anchor,grouped=s.marker_grouped,version=version,location=s.location,
            next_sentence=after,other_anchors=len(options)-1))
        if len(seen)==3:
            break


def revisit(ids,table,b):
    shown={i for a in b["actions"] for i in a["shown"]}
    fresh=[i for i in ids if i not in shown and table[i].get("spans")]
    return list(dict.fromkeys(ids[:3]+fresh[:3]+ids))


def advise(packet,visible,results,fixed):
    for card,x in zip(packet["cards"],visible):
        card["citing_abstract"]=str(x["paper"].get("abstract") or "")[:450]
    packet["selection_guidance"]=(
        "Separate the citing team's action from related work, rankings and lists. Compare the exact "
        "object, actor, change, measured advantage and independence. Next sentences are context only. "
        "Choose based on article text, not metadata alone.")
    if not fixed:
        packet["unfilled_slots"]=packet["count"]
        packet["strict_hits"]=[r["id"] for r in results if r["B"]]
        packet["decision_guidance"]=(
            "Compare marginal gain against accepted findings and unresolved gaps. Inspect ONE if its "
            "result could redirect the next choice. Batch only independent strong leads. When cards repeat "
            "weak background consider expanding for a different lead; stop if exhausted. Explain the "
            "specific visible evidence and alternative forgone. Expansion syntax: op=expand, mode from "
            "available, id for identity/public_version, query for behavior_search. Stay within count.")


def main():
    from . import v7_report
    v7.ROOT=Path("outputs/v72-main-01")
    v7.TARGETS=v7_report.TARGETS=Path("configs/v71.json")
    v7.MODEL="kimi-k3.1-pro"
    v7.V71=v7.V72=True
    v7.main()


if __name__=="__main__":
    main()
