"""Single-reader improvements for version 8.3."""
import re
from bs4 import BeautifulSoup
from . import v7 as core
from .v7 import normalized, read, save


def ellis_claim(html, name):
    soup=BeautifulSoup(html,"html.parser")
    desc=soup.select_one('meta[name="description"]')
    if not desc:
        return
    raw=desc.get("content","").strip()
    m=re.fullmatch(r"(.+?), Fellow at (.+?)\.?",raw)
    if not m or normalized(m[1])!=normalized(name):
        return
    if f"{m[1]} Fellow {m[2]}" not in " ".join(soup.get_text(" ",strip=True).split()):
        return
    return dict(name=m[1],affiliation=m[2],title="ELLIS Fellow",year="",raw=raw,
                time_basis="current directory only")


def extend_directory(rt,db):
    import xml.etree.ElementTree as ET
    rt.ledger.tag="directory/ELLIS"
    site=rt.web.get("https://ellis.eu/sitemap.xml","ELLIS directory")
    if not site:
        raise RuntimeError("ELLIS directory unavailable")
    urls={el.text for el in ET.fromstring(site.data).iterfind(".//{*}loc")}
    authors={a["name"] for t in read(core.TARGETS)
             for x in read(core.ROOT/(t["key"]+"-snapshot.json"))["pool"]
             for a in x["paper"]["authors"]}
    audit={}
    for name in sorted(authors):
        url="https://ellis.eu/person/"+normalized(name).replace(" ","-")
        if url not in urls or url in audit:
            continue
        page=rt.web.get(url,"ELLIS official profile")
        q=ellis_claim(page.data,name) if page and page.url==url else None
        audit[url]="Fellow" if q else rt.web.last_error or "no confirmed Fellow"
        if q:
            db.setdefault(normalized(name),[]).append(dict(q,source=url,snapshot=page.file,
                retrieved_at=rt.web.last_fetched_at))
    save(core.ROOT/"ellis-audit.json",audit)


def guide(packet,st):
    packet["linked_action"]=(
        "Inspect context_to_anchor. When the immediately following sentence explicitly uses or "
        "retrains the same target, use the marked source.id and outcome={id:context ID,quote:entire "
        "second sentence}. For 'We (re)train it on ...' require one unambiguous named subject in "
        "the marked sentence. Use BASELINE_RETRAINING, never infer inheritance from retraining.")
    packet["investigation"]["closing"]=(
        "Proposing a fact does not close a gap. Identify the strongest unaddressed action, advantage "
        "or counterexample across visible pairs and strongest_unread. If a specific new source could "
        "resolve it, choose its action in next now. Otherwise finish and explain why the best remaining "
        "lead is redundant or insufficient in question. Do not repeat refused claims.")
    st["alternatives"]=packet.get("strongest_unread",[]) if packet["remaining"]>1 else []


def linked_behavior(f,row,edge,problem):
    """Narrow same-block use or retraining only. Never upgrade this to a positive label."""
    from .v71 import alias
    if (problem not in {"current_actor_required","training_action_missing","use_action_missing","purpose_missing"}
            or f.kind not in {"BASELINE_RETRAINING","ACTUAL_USE"} or f.joint or row.get("grouped")
            or row.get("location")!="body" or len(f.evidence)!=2):
        return False
    target=alias(edge.target)
    if not target or len(target)<3 or not row["anchor"] or row["text"].count(row["anchor"])!=1:
        return False
    subject=row["text"].strip() if row["anchor"].casefold()==target.casefold() else row["text"].replace(row["anchor"]," ").strip()
    name=re.escape(target)
    if not re.match(r"^"+name+r"\s+is (?:an? |the )",subject,re.I) or re.search(r"[A-Z]|\d|[.!?]\s",subject[len(target):]):
        return False
    if re.search(r"\b(and|or|not|other|another|using|with|which uses|based on|unlike|but|compared|from|of|for|via|like|including)\b|[,;:\[\]]",subject,re.I):
        return False
    action=row["following"]
    if f.kind=="ACTUAL_USE":
        return bool(re.fullmatch(r"We (?:use|used|employ|employed) (?:it|this model|"+name+
            r") (?:as (?:a |the )?(?:baseline|backbone|encoder|decoder)|for [\w-]+ (?:generation|prediction|classification|synthesis))\.",action,re.I))
    return bool(re.fullmatch(r"We (?:re-?)?train(?:ed)? (?:it|this model|"+name+
        r") on (?:the )?[\w-]+ (?:dataset|corpus)\.",action,re.I))


def reconsider(step,st,paths):
    reply=step.get("repair")
    if not isinstance(reply,dict) or not step["errors"]:
        return
    token=reply.get("next")
    reason=reply.get("question")
    if (not isinstance(token,str) or token not in paths or not isinstance(reason,str)
            or not reason.strip() or token not in [x["action"] for x in st.get("alternatives",[])]):
        return
    step.update(initial_finish=step["question"],action="read",question=reason,where=token,menu_key=token)
    return dict(op="read",where=token,question=reason)


def numbered_byline(front,name,org):
    """Require a unique author suffix and matching numbered institution line."""
    people=re.sub(r"(?<=[^\W\d_])(\d{1,2})(?=[,;*\s]|$)",r" \1 ",front)
    text=normalized(people)
    matches=re.findall(r"(?<!\w)"+re.escape(name)+r" (\d{1,2})(?!\w)",text)
    if len(matches)!=1 or len(re.findall(r"(?<!\w)"+re.escape(name)+r"(?!\w)",text))!=1:
        return False
    labels=re.findall(r"(?m)^\s*"+matches[0]+r"\s*([^\d\n]{4,220})",front)
    return len(labels)==1 and " "+org+" " in " "+normalized(labels[0])+" "
