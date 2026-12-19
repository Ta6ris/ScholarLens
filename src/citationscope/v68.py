"""V6.8: give one investigator a joint shortlist and reproducible version bindings."""
import re
import sys

from . import v61, v67
from .models import Paper, normalized
from .v67 import initial, window, normalize, feedback, finalize

prefix = "v68:"


def verified_version(target, other):
    """The target's recorded preprint id is necessary, never infer it from a name."""
    from .entities import stable_id
    if not target.arxiv_id or not other.arxiv_id or not target.authors or not other.authors:
        return False
    if stable_id("arxiv_id",target.arxiv_id) != stable_id("arxiv_id",other.arxiv_id):
        return False
    a,b = ([normalized(x.name) for x in p.authors if normalized(x.name)] for p in (target,other))
    return bool(a and b and a[0]==b[0] and len(set(a)&set(b))>=min(2,len(a),len(b))
                and (not target.year or not other.year or abs(target.year-other.year)<=3))


def versions(scholarly, target, store):
    from .scholarly import open_alex_paper
    key = "verified_versions:"+target.key
    if store.get(key) is None:
        found=[]
        if target.arxiv_id:
            identifier=re.sub(r"v\d+$","",target.arxiv_id)
            data=scholarly.oa("/works/https://doi.org/10.48550/arxiv."+identifier)
            if data and data.get("title"):
                other=open_alex_paper(data)
                if other.doi.casefold()=="10.48550/arxiv."+identifier.casefold():
                    other=other.model_copy(update={"arxiv_id":identifier})
                if verified_version(target,other):
                    found.append(other)
            if not found or normalized(found[0].title)==normalized(target.title):
                for p in scholarly.arxiv_search(target.title,identifier):
                    if verified_version(target,p) and all(normalized(p.title)!=normalized(q.title) for q in found):
                        found.append(p)
        store.put(key,[p.model_dump(mode="json") for p in found])
        store.event("version_lookup",dict(target=target.key,arxiv=target.arxiv_id,
                    matches=[dict(title=p.title,year=p.year,source=p.openalex_id or p.arxiv_id) for p in found]))
    return [Paper.model_validate(row) for row in store.get(key)]


def alternate_location(store, blocks, target, original):
    from .locator import locate_detail
    if original.reference or original.reason!="reference_not_found":
        return original
    hits={}
    for raw in store.get("verified_versions:"+target.key) or []:
        alt=Paper.model_validate(raw)
        if not verified_version(target,alt):
            continue
        loc=locate_detail(blocks,alt)
        ref=loc.reference
        if ref and ref.method in {"doi","arxiv_id","title_author"}:
            hits[ref.reference_id]=ref
    if len(hits)!=1:
        return original
    ref=next(iter(hits.values()))
    return locate_detail(blocks,target,expanded=True,relaxed=True,
                         binding=ref.model_copy(update={"method":"version:"+ref.method}))


def shortlist(graph,target,limit):
    """Avoid repeated editions taking slots, without merging their evidence."""
    aliases=v61.names(target.title)
    def rank(p):
        title=p.title.casefold()
        body=p.abstract.casefold()
        return (any(a in title for a in aliases),any(a in body for a in aliases),
                bool(p.pdf_links or p.arxiv_id),p.cited_by_count or 0)
    seen=set()
    result=[]
    for p in sorted(graph,key=rank,reverse=True):
        key=(normalized(p.title),normalized(p.authors[0].name) if p.authors else p.key)
        if key not in seen:
            seen.add(key)
            result.append(p)
    return result[:limit]


def semantic(f,row,edge,problem):
    """Check a comparative predicate on the cited subject, excluding shifts of actor."""
    if f.kind=="POSITIVE_EVALUATION" and re.search(
            r"\b(?:not|never|hardly|might|could|would|may|potentially|aims? to|designed to)\b",row["text"],re.I):
        return "benefit_negated_or_hypothetical"
    if problem!="advantage_unresolved" or f.kind!="POSITIVE_EVALUATION" or f.beneficiary!="target":
        return problem
    text=row["text"]
    if (row.get("grouped") or f.joint or not f.clause or f.clause not in text
            or f.advantage not in f.clause or not f.advantage or text.count(f.advantage)!=1
            or re.search(r"\b(?:we|our|not|never|no|without|might|may|could|would|if|but|whereas|while|than ours)\b|;",text,re.I)):
        return problem
    if f.clause.strip()!=text.strip():
        return problem
    before=f.clause.split(f.advantage)[0]
    if not any(a and a in before for a in row["anchor"].split("; ")):
        return problem
    tail=before.rsplit(next(a for a in row["anchor"].split("; ") if a and a in before),1)[1]
    if (re.fullmatch(r"\s*,?\s*(?:(?:that|which)\s+)?(?:is|are|was|were|proved|remains?)\s+",tail,re.I)
            and re.match(r"more (?:scalable|reliable|precise|consistent|stable|flexible|generalizable|interpretable)\b",f.advantage,re.I)):
        return None
    return problem


def ask(model,packet,paths,st,idx,ref,edge):
    packet["evidence_guidance"]=(
        "Use a marked source for each fact. A context-only ID cannot prove the action. "
        "For positive evaluation copy the entire anchored sentence as source.clause and exact "
        "predicate as source.advantage. Check who benefits, negation and competing subjects. "
        "Distinguish design intent from achieved benefits. Record actual model or code reuse independently. "
        "If repeated reading yields no new anchor or fact, change direction or finish with explicit gaps.")
    if ref and ref.method.startswith("version:"):
        packet["version_note"]="Matched verified preprint edition. Attribute only what is stated for this edition."
    return v67.ask(model,packet,paths,st,idx,ref,edge)


def review(raw,st,visible,idx,ref,edge):
    st["version"]="V6.8"
    errors,detail=v67.review(raw,st,visible,idx,ref,edge)
    if not errors:
        list(st["records"].values())[-1]["verification_method"]="v68_local"
    return errors,detail


def repair(step,st,visible,idx,ref,edge,model):
    from .v65 import repair as correct
    correct(step,st,visible,idx,ref,edge,model,reviewer=review,prompt="facts_v67")


def investigate(*args,**kwargs):
    return v61.investigate(*args,**kwargs,adapter=sys.modules[__name__])
