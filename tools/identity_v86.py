"""Build the identity sidecar before starting a V8.6 investigation."""
import argparse
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from bs4 import BeautifulSoup
from citationscope import v7 as core, v8, v86
from citationscope.v7 import read,save,normalized
from citationscope.retrieval import Retrieval
from citationscope.person_research import official_url


def validate_catalog(rt,profiles):
    # Catalog entries are curated evidence, never an automatic decision.
    for h in profiles:
        if not v86.intact(rt,h):
            raise ValueError("missing public source")
        text=" ".join(BeautifulSoup((rt.store.directory/h["snapshot"]).read_bytes(),
                                   "html.parser").get_text(" ",strip=True).split())
        if (not h["raw"] or h["raw"] not in text or not h["affiliation"]
                or not all(normalized(h[k]) in normalized(text) for k in ("name","affiliation"))):
            raise ValueError("unbound public source")
    return profiles


def search(rt,actions,profiles):
    db=read(core.ROOT/"directory.json")
    web=Retrieval(rt.sch)
    provider=web.settings.web_search_provider
    available=web.catalog("search_public_web")[provider]["available"]
    for a in actions:
        name=a["author"]
        local=v86.search_author_profile(name,profiles)
        result=dict(a,sources=[h["source"] for h in local],
                    directory=[h["source"] for h in db.get(normalized(name),[])])
        if not local and a["tool"]=="search_author_profile":
            if available:
                query=(name+" "+str(a.get("query","")))[:240]
                response=web.search(provider,query,6,operation="search_public_web")
                result["unverified_leads"]=[x["url"] for x in response.results if official_url(x["url"])]
            else:
                result["search"]="provider unavailable"
        yield result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config",type=Path,default=Path("configs/v86.json"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--reuse-leads",action="store_true")
    opt=p.parse_args()
    c=read(opt.config)
    root=opt.out
    root.mkdir(parents=True,exist_ok=True)
    if c["version"]!="8.6" or any((root/n).exists() for n in ("manifest.json","identity-freeze.json","relations")):
        raise RuntimeError("need new V8.6 directory")
    v8.configure(root,c)
    v86.freeze(c)
    rt=core.Runtime()
    try:
        profiles=validate_catalog(rt,read(opt.catalog/"public-profiles.json"))
        save(root/"public-profiles.json",profiles)
        save(root/"bibliographic-links.json",read(opt.catalog/"bibliographic-links.json"))
        keys=list(read(root/"selection.json")["targets"])
        if opt.reuse_leads:
            if read(opt.catalog/"selection.json")["targets"]!=read(root/"selection.json")["targets"]:
                raise ValueError("different frozen papers")
            for key in keys:
                shutil.copyfile(opt.catalog/(key+"-leads.json"),root/(key+"-leads.json"))
        with ThreadPoolExecutor(3) as pool:
            actions=[a for batch in pool.map(v86.nominate,keys) for a in batch]
        if not opt.reuse_leads:
            save(root/"queries.json",list(search(rt,actions,profiles)))
        v86.audit(c)
    finally:
        rt.web.client.close()
        rt.store.close()


if __name__=="__main__":
    main()
