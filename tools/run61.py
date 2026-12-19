"""Frozen C-only regression. No access to graph or identity services."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from importlib.resources import files
from pathlib import Path
from citationscope import v61
from citationscope.v6_pair import read, save, sha, run_one, costs, Settings, v6
from replay61 import OLD, ROOT


def freeze(cfg):
    src=Path(v61.__file__).parent
    m=dict(base=read(OLD/"manifest.json")["base"],source=sha(b"".join(p.read_bytes() for p in sorted(src.glob("*.py")))),
           runner=sha(Path(__file__).read_bytes()),prompt=sha(files("citationscope.prompts").joinpath("facts_v61.md").read_bytes()),
           model=cfg.openai_model,endpoint_hash=sha(str(cfg.openai_base_url).encode()),rpm=cfg.openai_requests_per_minute,
           retries=cfg.model_retries,timeout=cfg.model_timeout,thinking="provider default",layer="C",steps=8,
           cap=96,per_relation=12,workers=2,order=[1,8,4,2,3,5,6,7],samples=[])
    for s in read(OLD/"manifest.json")["samples"]:
        snap=read(OLD/"inputs"/(s["id"]+".json"))
        assert s["input"]==v6.digest(snap)
        pdf=s["pdf"]
        assert sha((Path("data/blobs")/pdf[:2]/pdf).read_bytes())==pdf
        file=ROOT/"inputs"/(s["id"]+".json")
        if not file.exists():
            save(file,snap)
        assert v6.digest(read(file))==s["input"]
        m["samples"].append({k:s[k] for k in ["id","pdf","input","anchors"]})
    f=ROOT/"manifest.json"
    if f.exists() and read(f)!=m and (ROOT/"ledger.sqlite").exists():
        raise RuntimeError("fingerprint mismatch")
    save(f,m)
    return m


def main(mode):
    cfg=Settings(openai_model="deepseek-v4.1-flash-1017",harness_version="V6.1",research_steps=8,
                 openai_requests_per_minute=min(10,Settings().openai_requests_per_minute or 10),
                 model_retries=min(2,Settings().model_retries),model_timeout=120,disable_thinking=False)
    m=freeze(cfg)
    if mode=="dry-run":
        print(len(m["samples"]),m["source"])
        return
    def execute(n):
        s=m["samples"][n-1]
        r=run_one(ROOT,s,"V6.1",cfg=cfg,runtime=v61,cap=96)
        trace=read(ROOT/"V6.1"/s["id"]/"trace.json")
        assert r["input"]==s["input"] and r["record"]["pdf"]==s["pdf"]
        assert all(x["model"]==cfg.openai_model and x["prompt"]=="facts_v61" for x in trace)
        assert len(trace)==sum(x["arm"]=="V6.1/"+s["id"] for x in costs(ROOT))<=12
        if not r["parsed"] and any(x.get("status") in (400,401,402,403,404) for x in trace):
            raise RuntimeError("gateway rejected")
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(execute,m["order"][:3]))
        if mode!="smoke":
            list(pool.map(execute,m["order"][3:]))
    save(ROOT/"ledger.json",costs(ROOT))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["dry-run","smoke","quick","resume"])
    main(p.parse_args().mode)
