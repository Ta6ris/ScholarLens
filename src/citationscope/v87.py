"""One reader. Bind complete text before presentation and track rejected claims separately."""
import re
from .fulltext import clean
from .v71 import alias
from .v6 import digest

def expand(loc,blocks,edge):
    """Keep the original marker. Additional spans have explicit provenance and restricted uses."""
    if not loc.reference or not loc.excerpts:
        return []
    name=alias(edge.target)
    named=re.compile(r"(?<![\w-])"+re.escape(name)+r"(?![\w-])",re.I)
    body=[b for b in blocks if not b.reference]
    by_id={b.number:i for i,b in enumerate(body)}
    original=list(loc.excerpts)
    extra={}
    def bind(s,text,kind,b,end=None):
        if len(text)>950 or text in extra or any(text==z.quote for z in original):
            return
        extra[text]=s.model_copy(update=dict(span_id="S-"+digest([s.span_id,text,b.number])[:16],
            quote=text,context=text,probe_source=kind+":"+s.span_id,block=b.number,page=b.page,
            end_page=(end or b).page,blocks=list(dict.fromkeys([b.number,(end or b).number])),
            marker_grouped=kind!="continuation",location="body"))
    for s in original:
        if s.location!="body" or s.block not in by_id:
            continue
        i=by_id[s.block]
        b=body[i]
        text=clean(b.text)
        if text.count(s.quote)!=1:
            continue
        left,right=text.split(s.quote)
        if not s.marker_grouped and s.quote.endswith(".") and len(s.anchor.split("; "))==1:
            tail=re.split(r"(?<=[.!?])\s+(?=[A-Z])",right.strip())[:2]
            if tail and all(re.match(r"^(?:This|The|It|These|Its)\b",x) and x.endswith(".")
                            and not re.search(r"\[\d|et al\.|\b(?:our|we|they|another|other)\b",x,re.I) for x in tail):
                bind(s,s.quote+" "+" ".join(tail),"continuation",b)
        if not left.strip() and i and s.anchor in s.quote:
            for prev in reversed(body[max(0,i-4):i]):
                line=clean(prev.text)
                if prev.page==b.page and re.match(r"^(Published as |Figure \d|Table \d|[0-9]+$)",line):
                    continue
                if prev.page==b.page-1 and line.endswith(","):
                    first=re.split(r"(?<=[.!?])\s+",line)[-1]
                    rest=re.split(r"(?<=[.!?])\s+(?=[A-Z])",text)[0]
                    if re.search(r"\b(?:we|our)\b",first,re.I) and s.anchor in rest:
                        bind(s,first+" "+rest,"page_join",prev,b)
                break
    # A later unmarked mention can only corroborate ordinary use. Never create a citation marker.
    prior=next((s for s in original if named.search(s.quote) and s.anchor in s.quote
                and re.search(named.pattern+r"\s*\[",s.quote,re.I)),None)
    if prior and len(name)>=4 and len(re.findall("[A-Z]",name))>=2:
        for b in body:
            if b.number<=prior.block:
                continue
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])",clean(b.text)):
                if (named.search(sentence) and re.search(r"\bwe\b",sentence,re.I)
                    and not re.search(r"\[\d|et al\.",sentence) and sentence.endswith(".")):
                    bind(prior.model_copy(update={"anchor":named.search(sentence)[0]}),sentence,"named_use",b)
    loc.excerpts.extend(extra.values())
    return list(extra.values())


def check(f,row,edge,problem,reason):
    """Interpret only grounded roles. New passages cannot silently bypass ordinary validation."""
    text=row["text"]
    mode=row.get("link","").split(":")[0]
    if mode in ("named_use","page_join"):
        if (f.kind in {"DATASET_REUSE","ACTUAL_USE"} and f.joint and f.clause==text
            and re.search(r"\b(?:we|our)\b",text,re.I)
            and re.search(r"\b(?:sampled?|selected|used?|adopted|collected|train(?:ed)?)\b",text,re.I)
            and re.search(r"\b(?:images|data(?:sets?)?|tasks|annotations|samples|screenshots|benchmarks)\b",text,re.I)
            and not re.search(r"\b(?:not|never|without|might|may|if|could|would|will|instead|except|unlike)\b",text,re.I)):
            return None
        return "joint_use_only:quote_complete_clause"
    if not mode and not problem:
        return None
    if mode and (mode!="continuation" or f.kind!="POSITIVE_EVALUATION"):
        return "use_original_anchor"
    if row.get("grouped") or f.joint or row.get("location")!="body":
        return problem or "independent_source_required"
    if problem not in (None,"advantage_unresolved","current_actor_required","comparison_object_missing"):
        return problem
    if not isinstance(reason,str) or len(reason.strip())<15:
        return problem or "explain_attribution"
    if re.search(r"\b(?:not|never|may|might|could|would|if|future|instead|unlike|however|whereas|but)\b",text,re.I):
        return problem or "ambiguous_scope"
    if f.kind=="POSITIVE_EVALUATION" and f.beneficiary=="target" and f.advantage and f.advantage in text:
        if (re.search(r"\b(?:we|our|proposed|other|than|outperform\w*)\b",text,re.I)
            or not re.search(r"(?<!\w)"+re.escape(alias(edge.target))+r"(?!\w)",text,re.I)):
            return problem or "ambiguous_beneficiary"
        if mode and (not re.search(r"\b(?:dataset|method|approach|framework|model|system|resource|benchmark|technique)\b",f.advantage,re.I)
                     or not text.endswith(f.advantage) or not re.match(r"^(?:The |This |It |Its )",f.advantage)):
            return "quote_complete_evaluation_sentence"
        if re.search(r"\b(?:valuable|beneficial|effective|useful|important|advantageous|essential)\s+(?:for|to|in)\s+\w+",f.advantage,re.I):
            return None
    if f.kind=="BENCHMARK_COMPARISON" and f.clause==text and f.beneficiary=="citing":
        actor=alias(edge.paper)
        if (len(actor)>=3 and actor in edge.paper.title and actor in text and alias(edge.target) in text
            and re.search(re.escape(actor)+r"\b.{0,200}?\b(?:improves over|outperforms|surpasses|exceeds)\b.{0,160}?"+
                          re.escape(alias(edge.target))+r"\b",text) and re.search(r"\d",text)):
            return None
    return problem or "unproven_attribution"


def guide(packet,st,idx):
    packet["pending"]=st.get("pending",{})
    packet["links"]={k:r["link"] for k,r in st["pool"].items() if k in packet["visible"] and r.get("link")}
    packet["closing_rule"]=(
        "Follow these special rules for linked spans even if general guidance is stricter. Use only submit_ids as primary sources. Linked sources are verbatim spans. continuation: only positive "
        "evaluation with unambiguous antecedent, copy the entire final evaluation sentence as advantage including period. "
        "named_use/page_join: only joint:true DATASET_REUSE or ACTUAL_USE with complete source.clause. "
        "Never infer a single model's result from a list. Explain concrete attribution in optional fact field reason "
        "(actor, action, object, beneficiary and how the wording proves this). For a named citing method comparison "
        "copy full source.clause and beneficiary=citing. Use search_document for gaps. Avoid speculative extras. "
        "If pending, decide for each ID whether to read, correct, or explicitly drop an unsupported hypothesis. "
        "On finish include top-level resolutions as {ID:{decision:'withdraw',reason:'specific evidentiary reason'}} "
        "or {ID:{decision:'correct',index:0}} pointing to a saved correction in this turn (zero-based). "
        "Never withdraw a material gap, contradiction or unread lead. List those as top-level gaps:[strings], "
        "otherwise gaps:[]. Stop when further reading has no concrete expected benefit.")
    packet.pop("linked_action",None)
    packet.pop("impact_check",None)
    packet["investigation"]["closing"]="Decide by material gaps. Prefer explicit withdrawal over repeating unsupported proposals."
    packet["investigation"]["review"]="Identify speaker, target contribution and beneficiary. Read a promising lead before declaring only background. Never transfer gains."


def settle(st,step,reply):
    pending=st.get("pending",{})
    resolutions=reply.get("resolutions",{})
    step["resolved"]={}
    for key,item in pending.items():
        a=resolutions.get(key) if isinstance(resolutions,dict) else None
        if not isinstance(a,dict):
            continue
        n=a.get("index")
        if a.get("decision")=="correct" and type(n)==int and 0<=n<len(step["reviews"]) and not step["reviews"][n]:
            q=step["proposals"][n]
            src=lambda f: f["source"].get("id") if isinstance(f.get("source"),dict) else f.get("source")
            if q.get("kind")==item["kind"] and src(q)==src(item) and src(q):
                step["resolved"][key]=a
        elif (a.get("decision")=="withdraw" and isinstance(a.get("reason"),str)
              and len(a["reason"].strip())>=20 and not item["error"].startswith(("conflicting","evidence:"))):
            step["resolved"][key]=a
    gaps=reply.get("gaps",None)
    step["open_gaps"]=gaps
    if pending and (set(pending)-set(step["resolved"]) or gaps!=[]):
        step["errors"].append("open_claims")
    if gaps:
        step["errors"].append("material_gap")
