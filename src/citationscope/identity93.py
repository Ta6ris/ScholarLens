"""Bind an official roster entry to the exact publication and its byline."""
import re, unicodedata
from . import v86
from .models import normalized
from .high_value import linked_profiles

def marked_org(front,name,org):
    """Support superscript and space-separated numbered author/organization pairs."""
    if not org or not name:return ''
    header=re.split(r'(?im)^\s*(?:abstract\b|introduction\b|acm reference format)',unicodedata.normalize('NFKC',front))[0][:2200]
    header=re.sub(r'[\u2010-\u2015-]',' ',header)
    label=r'(\d{1,2}(?:,\d{1,2})*)'
    person=r'(?<!\w)'+r'\s+'.join(map(re.escape,normalized(name).split()))+r'(?![a-zA-Z])'
    if len(re.findall(person,header,re.I))!=1:return ''
    hit=re.search(person+r'[ \t]*[*†‡]*[ \t]*'+label+r'(?!\d)',header,re.I)
    if not hit:return ''
    for code in hit[1].split(','):
        lines=re.findall(r'(?m)(?:^|[,;]\s*)[ \t]*'+code+r'[ \t]*([A-Za-z][^\d\n;]{3,180})',header[hit.end():])
        if len(lines)==1 and v86.org_matches(lines[0],org):return 'numbered institution '+code
    return ''

def bind(rt,edge,doc,front,pos,h,links):
    if not h.get('affiliation'):return None
    # The same-title distinction cannot migrate between two homonyms.
    a=edge.paper.authors[pos-1]
    if normalized(h['name'])!=normalized(a.name):return None
    return v86.verify_author_identity(rt,edge,doc,front,pos,h,links,extra_binding=marked_org)

def roster_people(rt,edge,doc,db):
    import pymupdf
    hints=[(i,h) for i,a in enumerate(edge.paper.authors,1) for h in db.get(normalized(a.name),[]) if h['affiliation']]
    if not hints:return []
    with pymupdf.open(rt.store.directory/doc.file) as f:front=f[0].get_text()
    people={}
    for pos,h in hints:
        if sum(r['title']==h['title'] and normalized(r['name'])==normalized(h['name']) for _,r in hints)!=1:continue
        q=bind(rt,edge,doc,front,pos,h,[])
        if q:
            if pos in people:people[pos]['distinctions'].extend(q['distinctions'])
            else:people[pos]=q
    return linked_profiles(dict(people=list(people.values())))

def author_record(rt,a):
    """Use only the exact OpenAlex id. Reject conflicting names or ORCIDs."""
    if not re.fullmatch(r'https://openalex.org/A\d+',a.openalex_id or ''):return None
    record=rt.s.oa('/authors/'+a.openalex_id.split('/')[-1]) or {}
    if record.get('id')!=a.openalex_id or normalized(record.get('display_name') or '')!=normalized(a.name):return None
    if a.orcid and record.get('orcid') and a.orcid!=record['orcid']:return None
    return record

def supplement(rt,edge,pos,front,hints):
    """Recover missing affiliations only if the PDF and a dated author record agree."""
    a=edge.paper.authors[pos-1]
    if not hints and a.orcid:return edge,{}
    rec=author_record(rt,a)
    if not rec:return edge,{}
    orgs=[]
    for item in rec.get('affiliations') or []:
        org=(item.get('institution') or {}).get('display_name','')
        if (org and edge.paper.year in (item.get('years') or []) and
                (marked_org(front,a.name,org) or v86.byline(front,a.name,org))):
            orgs.append(org)
    people=list(edge.paper.authors)
    people[pos-1]=a.model_copy(update=dict(affiliations=a.affiliations or orgs,orcid=a.orcid or rec.get('orcid') or ''))
    return edge.model_copy(update=dict(paper=edge.paper.model_copy(update=dict(authors=people)))),dict(
        source=rec['id'],orcid=rec.get('orcid'),year=edge.paper.year,matched_orgs=orgs)


def corroborate(page,src,a,hints):
    """An ORCID bio supplements a matching society honor, never establishes it alone."""
    name=page.get('name') or {}
    full=' '.join((name.get(k) or {}).get('value','') for k in ('given-names','family-name'))
    bio=(page.get('biography') or {}).get('content') or ''
    if normalized(full)!=normalized(a.name) or not bio:return []
    rows=[]
    for hint in hints:
        society=hint['title'].split()[0]
        if not re.search(r'\b(?:'+re.escape(a.name)+r'|I|He|She)\s+(?:is|am|was|became|has been elected)\s+(?:an? )?(?:'+re.escape(society)+r' Fellow|Fellow of (?:the )?'+re.escape(society)+r')\b',bio,re.I):continue
        for org in a.affiliations:
            if v86.org_matches(bio,org) and (not hint['affiliation'] or v86.org_matches(org,hint['affiliation'])):
                rows.append(dict(name=a.name,title=hint['title'],year=hint['year'],affiliation=org,
                                 source=src.url,snapshot=src.file,raw=bio))
    return rows
