"""Expose complementary passages and navigable evidence, without assigning verdicts."""
import re
from pathlib import Path
from . import v7, v72

# Retrieval hints only. No change to admissibility, labels or high-value rules.
FACETS = [
    re.compile(r"\b(?:strong\w*|superior|advantage\w*|improv\w*|better|effectiv\w*|outperform\w*|efficien\w*|robust\w*|excel\w*|benefit\w*|best)\b", re.I),
    re.compile(r"\b(?:adopt\w*|extend\w*|based on|backbone|built|build|architect\w*|modif\w*|derived|follow\w*|base model)\b", re.I),
    re.compile(r"\b(?:use[ds]?|code|implementation|checkpoint|train\w*|fine.tun\w*|baseline|compar\w*)\b", re.I)
]


def diverse(spans):
    ranked=sorted(spans,key=lambda s:(s.location!="body",s.marker_grouped,
                  not v7.METHOD.search(s.section),s.page,s.span_id))
    ordered=[]
    for pattern in FACETS:
        hit=next((s for s in ranked if not s.marker_grouped and s.location=="body"
                  and pattern.search(s.quote) and s.quote not in {x.quote for x in ordered}),None)
        if hit:
            ordered.append(hit)
    seen=set()
    for s in ordered+ranked:
        if s.quote not in seen:
            seen.add(s.quote)
            yield s


def preview(x,loc,blocks,version):
    # Preserve the previous rule ranking even when a different passage leads the card.
    v72.preview(x,loc,blocks,version)
    x["spans"]=[dict(span_id=s.span_id,text=s.quote,page=s.page,section=s.section,
        marker=s.anchor,grouped=s.marker_grouped,version=version,location=s.location,
        next_sentence=v72.adjacent(s,blocks),other_anchors=len(loc.excerpts)-1)
        for s in list(diverse(loc.excerpts))[:3]]


def advise(packet,visible,results,fixed):
    v72.advise(packet,visible,results,fixed)
    packet["selection_guidance"]=(
        "Assess each card by its strongest directly attributable passage. Prefer a concrete benefit "
        "explicitly credited to the target, actual methodological inheritance, or a specific extension. "
        "A substantive assessment can occur in related work. Do not equate a complex application, "
        "benchmark, fine-tune or code reuse alone with endorsement. Check who benefits and any caveat. "
        "In reason cite short verbatim clues for your priorities and address the strongest omitted "
        "alternative using its text. A preview is a lead, never a verdict.")
    if not fixed:
        packet["decision_guidance"]+=(
            " Consider whether another reading could change your priorities. Check overlooked "
            "assessments even when reuse was already found. Avoid spending all slots on similar leads.")


def guide(packet,paths,idx):
    packet["unseen"]={key:dict(page=idx.bound[arg].page,section=idx.bound[arg].section[:90],
        grouped=idx.bound[arg].marker_grouped,location=idx.bound[arg].location,
        excerpt=idx.bound[arg].quote[:180],tail=idx.bound[arg].quote[-100:] if len(idx.bound[arg].quote)>180 else "")
        for key,(op,arg) in paths.items() if op=="anchor"}
    # Reconnect validation feedback to the original evidence instead of silent repetition.
    packet["open_issues"]=[dict(kind=kind,source=source,issue=issue)
        for kind,source,issue in packet.get("declined",[])
        if issue and not issue.startswith(("duplicate","unchanged"))][-3:]
    packet["evidence_check"]=(
        "Use unseen as a navigation index only. Open its exact anchor:N via next before citing it. "
        "Review all visible marked sentences for explicit target advantages, inheritance, limitations "
        "and changes, even after saving ordinary use. For an assessment copy the exact advantage and "
        "confirm that it belongs to the target, not the new system. For a passive or implicit action "
        "look for a corroborating marked sentence identifying actor and object. Resolve ambiguous "
        "subjects using read_context. Never infer praise from use. In question give one specific "
        "gap that a named passage could resolve or state why no further material evidence is available. "
        "Prefer opening that anchor over rereading pages. If nothing could change the finding finish "
        "with the unresolved limitation. Do not claim unseen evidence or force a positive result.")


def main():
    from . import v7_report
    v7.ROOT=Path("outputs/v73-main-01")
    v7.TARGETS=v7_report.TARGETS=Path("configs/v71.json")
    v7.MODEL="deepseek-v4.1-flash-1017"
    v7.V71=v7.V72=v7.V73=True
    v7.main()


if __name__=="__main__":
    main()
