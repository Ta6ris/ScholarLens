"""Version 8.5. Resolve duplicate references and provide traceable identity signals."""
from dataclasses import replace
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from . import v7 as core, v81, v82, v83
from .v7 import read, save, normalized
from .locator import entries, match_entry, locate_detail, Location


def directory(rt,c):
    path=core.ROOT/"directory.json"
    if path.exists():
        return read(path)
    db=read(Path(c["directory_source"]))
    rt.ledger.tag="directory/ELLIS"
    site=rt.web.get("https://ellis.eu/sitemap.xml","ELLIS directory")
    audit={}
    if site:
        urls={e.text for e in ET.fromstring(site.data).iterfind(".//{*}loc")}
        names={normalized(a["name"]) for key,root in c["inputs"].items()
               for x in v82.candidates(Path(root),key)[1] if x.get("doc")
               for a in x["paper"]["authors"] if normalized(a["name"])!=normalized(core.SCHOLAR)}
        for name in sorted(names):
            url="https://ellis.eu/person/"+name.replace(" ","-")
            if url not in urls or any(h["source"]==url for h in db.get(name,[])):
                continue
            page=rt.web.get(url,"ELLIS official profile")
            q=v83.ellis_claim(page.data,name) if page and page.url==url else None
            audit[url]="confirmed profile" if q else rt.web.last_error or "unconfirmed"
            if q:
                db.setdefault(name,[]).append(dict(q,source=url,snapshot=page.file,
                    retrieved_at=rt.web.last_fetched_at))
    else:
        audit["sitemap"]=rt.web.last_error
    save(core.ROOT/"ellis-audit.json",audit)
    save(path,db)
    return db


def appendix(blocks):
    """Only reopen explicit post-bibliography appendix headings."""
    result=[]
    section=""
    refs=0
    for b in blocks:
        heading=b.text.strip()
        if b.reference and refs>=3 and re.fullmatch(
                r"(?:Appendix(?: [A-Z])?|[A-Z]\.?\s+(?:Implementation|Experiment(?:al)?|Additional|Training|Dataset|Evaluation|Supplementary))"
                r"(?: [\w-]+){0,6}",heading):
            section=heading
        if heading.lower() in {"references","bibliography"}:
            section=""
        if b.reference and not section:
            refs+=1
        result.append(replace(b,reference=False,section=section) if section and b.reference else b)
    return result


def duplicate_refs(bib,target):
    """Only identical full entries modulo a publication-year suffix can share a work."""
    hits=[]
    for e in bib:
        ref,_=match_entry([e],target,False)
        if ref and ref.method in {"title_author","doi","arxiv_id"}:
            hits.append((e,ref))
    if len(hits)<2 or any(e.number is not None or not e.author or
            not re.fullmatch(r"\d{4}[a-z]",e.year or "") for e,_ in hits):
        return []
    if len({e.year for e,_ in hits})!=len(hits):
        return []
    if len({(e.author,re.sub(r"\b"+e.year+r"\b",e.year[:4],e.text,count=1)) for e,_ in hits})!=1:
        return []
    if any(sum(b.author==e.author and b.year==e.year for b in bib)!=1 for e,_ in hits):
        return []
    return [r for _,r in hits]


def resolve(blocks,target):
    loc=locate_detail(blocks,target,expanded=True,relaxed=True)
    if loc.reason!="reference_ambiguous":
        return loc,[]
    refs=duplicate_refs(entries(blocks),target)
    if not refs:
        return loc,[]
    excerpts={}
    for ref in refs:
        part=locate_detail(blocks,target,expanded=True,relaxed=True,binding=ref)
        for s in part.excerpts:
            excerpts.setdefault(s.span_id,s)
    return Location(list(excerpts.values()),refs[0],"duplicate_resolved"),refs


def restore(rt,d,rows):
    from .v73 import preview
    for x in rows:
        if x["spans"] or not x.get("doc"):
            continue
        edge=core.edge_for(d,x)
        doc=core.Document.model_validate(x["doc"])
        blocks=appendix(core.read_document(doc,edge.paper,rt.store))
        loc,refs=resolve(blocks,edge.target)
        if not loc.reference or not loc.excerpts:
            continue
        x["restored"]=True
        x["equivalent_entries"]=[r.model_dump(mode="json") for r in refs]
        x["ref"]=loc.reference.method
        preview(x,loc,blocks,doc.sha256)


def org_variants(org):
    """Reversible word order for the same university name, never fuzzy matching."""
    variants={org}
    if org.startswith("university of "):
        variants.add(org[14:]+" university")
    if org.endswith(" university") and not org.startswith("university of "):
        variants.add("university of "+org[:-11])
    return variants


def byline_org(person,claim):
    label=v81.affiliation_key(claim["affiliation"])
    if not label or len(label)<5 or normalized(person.name)!=normalized(claim["name"]):
        return ""
    return next((v81.affiliation_key(a) for a in person.affiliations
                 if v81.affiliation_key(a) in org_variants(label)),"")


def guide(packet,st):
    """Expose gaps, never require another read or infer benefits from adoption."""
    saved={r["kind"] for r in st["records"].values()}
    substantive=saved-{"BACKGROUND_MENTION"}
    packet["impact_check"]=dict(
        accepted=sorted(substantive),
        check=("Identify the target contribution, who used what, actual change, baseline, result and "
               "limitations. Look for concrete settings, protocol, tables or metrics when they would "
               "complete a material gap. Explain whose results improved. A new method's gains are not "
               "target praise. Check joint benchmark use separately from inheritance. For passive "
               "adoption copy the complete marked source.clause. Never fabricate missing links."),
        stop=("Only background or no claim saved. Recheck specific visible and unread methods, "
              "experiments and appendix passages before giving up." if not substantive else
              "Consider the strongest uncovered modification, outcome or caveat before closing."))
    if st["steps"] and st["steps"][-1].get("review_close"):
        packet["impact_check"]["receipt"]="Resolve the actual rejection or leave it explicit. No forced read."
    packet["investigation"]["closing"]+=" Use impact_check and last_receipt, then decide autonomously."


def explicit_action(f,row,edge,problem):
    """Only complete, locally attributable clauses. Never infer extensions from evaluation."""
    from .v71 import alias
    if (problem not in {"current_actor_required","use_action_missing","inheritance_missing",
                        "specific_resource_missing","purpose_missing"}
            or f.joint or row.get("grouped") or row.get("location")!="body"):
        return problem
    name=alias(edge.target)
    marker=row["anchor"]
    text=row["text"]
    if not name or len(name)<3 or not marker or text.count(marker)!=1 or f.clause!=text:
        return problem
    if marker.casefold()!=name.casefold():
        text=text.replace(marker," ").replace("( "," ")
    text=" ".join(text.split())
    obj=re.escape(name)
    if re.search(r"\b(?:not|no|without|only|may|if|would|could|instead|but|rather|unlike|except|plan|future|baseline)\b",text,re.I):
        return problem
    patterns={
        "METHOD_ADOPTION":obj+r" (?:is|was) (?:adopted|used|selected) as (?:the |a )?(?:backbone|base model|foundation) (?:of|for|in) our (?:model|system|method|framework|modifications|experiments)\.",
        "PROTOCOL_REUSE":r"(?:For "+obj+r", we follow the original (?:dataset splits|evaluation protocol)|We (?:adopt|follow|use) the (?:evaluation metrics|evaluation protocol|dataset splits) (?:from|of) "+obj+r"(?: to assess [\w-]+ quality)?)\.",
        "ACTUAL_USE":r"(?:In our experiments, )?"+obj+r" (?:is|was) (?:used|applied) (?:in|for) our (?:training|evaluation|experiments)\."
    }
    if f.kind in patterns and re.fullmatch(patterns[f.kind],text,re.I):
        return None
    return problem
