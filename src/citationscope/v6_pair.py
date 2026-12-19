"""Bounded fixed-PDF comparison. Only smoke/quick/resume are networked."""
import argparse
import hashlib
import json
import sqlite3
import time
from dataclasses import asdict
from pathlib import Path
from importlib.resources import files

import httpx

from . import research_runtime, v6
from .fulltext import Block, pdf_blocks
from .high_value import collect_high_value
from .llm import Model
from .models import Citation, Document, Evidence, Settings, Status
from .store import Store
from .v6_audit import H, V, audit, last, read, save

ROOT = Path("outputs/v6-glm54-pair01")
IDS = ["E-"+s for s in "05de2af97f94 1607cb20e490 3dd00f7ba352 e181c5877f17 cb6c87b9d202 1feeeaf37c0d 1fe7c837f0d7 f81b492770dc".split()]
BRANCHES = ["V5-R","V6"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def settings(branch):
    return Settings(harness_version="V5" if branch=="V5-R" else "V6", openai_model="glm-5.4",
                    disable_thinking=False,research_steps=8,research_workers=1,openai_requests_per_minute=min(
                        Settings().openai_requests_per_minute or 10,10),harness_disable=set())


def freeze(root):
    h,v,e = last(H),last(V),last(V,"evidence")
    config=settings("V6")
    prompts={n:sha(files("citationscope.prompts").joinpath(n+".md").read_bytes())
             for n in ("facts_v6","relation_research","claim_review")}
    source=sha(b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.glob("*.py"))))
    manifest=dict(layer="C",protocol="paired fixed PDF",model=config.openai_model,
        endpoint=str(config.openai_base_url),rpm=config.openai_requests_per_minute,
        timeout=config.model_timeout,retries=config.model_retries,disable_thinking=config.disable_thinking,
        source=source,prompts=prompts,base="d45d6c0957ddb01d54a00dce3fc9517659c7cc94",
        tools="fixed local PDF; common search, pages, sections, context and tables; no external lookups",
        branches=BRANCHES,steps=8,requests_per_arm=12,total_cap=192,samples=[],missing=[])
    snapshots={}
    for i in IDS:
        if i not in h or i not in v or i not in e or not h[i]["pdf"] or h[i]["pdf"]!=v[i]["pdf"]:
            manifest["missing"].append(i)
            continue
        raw=e[i]
        doc=Document.model_validate(raw["document"])
        path=Path("data/blobs")/doc.sha256[:2]/doc.sha256
        if not path.exists() or sha(path.read_bytes())!=v[i]["pdf"]:
            manifest["missing"].append(i)
            continue
        edge=Citation(target=raw["target"],paper=raw["citing"],relations=["fixed"])
        assert edge.evidence_id==i
        blocks,_=pdf_blocks(path.read_bytes())
        loc=research_runtime.find_location(blocks,edge)
        contribution=next((x["contribution"] for x in read(V/"representatives.json")
                           if x["paper"]["title"]==edge.target.title),edge.target.abstract or "")
        snap=dict(edge=edge.model_dump(mode="json"),document=doc.model_dump(mode="json"),
                  blocks=[asdict(b) for b in blocks],contribution=contribution,
                  anchors=[s.model_dump(mode="json") for s in loc.excerpts])
        snapshots[i]=snap
        manifest["samples"].append(dict(id=i,pdf=doc.sha256,input=v6.digest(snap),
               anchors=len(loc.excerpts),order=BRANCHES if len(snapshots)%2 else BRANCHES[::-1]))
    file=root/"manifest.json"
    if file.exists() and read(file)!=manifest and (root/"ledger.sqlite").exists():
        raise RuntimeError("frozen run mismatch")
    for i,snap in snapshots.items():
        target=root/"inputs"/(i+".json")
        if not target.exists():
            save(target,snap)
        if v6.digest(read(target))!=v6.digest(snap):
            raise RuntimeError("input changed")
    save(file,manifest)
    return manifest


class Ledger(httpx.BaseTransport):
    """One durable pre-send reservation per HTTP attempt, across processes/restarts."""
    def __init__(self,root,arm,rpm,inner=None):
        self.path=root/"ledger.sqlite"
        self.arm=arm
        self.interval=61/min(rpm,10)
        self.inner=inner or httpx.HTTPTransport(retries=0)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, arm TEXT, at REAL, status TEXT, elapsed REAL, tokens_in INT, tokens_out INT)")

    def reserve(self):
        with sqlite3.connect(self.path,timeout=120) as db:
            db.execute("BEGIN IMMEDIATE")
            total,used,prev=db.execute("SELECT count(*),sum(arm=?),max(at) FROM calls",(self.arm,)).fetchone()
            if total>=getattr(self,"total_cap",192) or (used or 0)>=12:
                raise RuntimeError("request cap")
            time.sleep(max(0,(prev or 0)+self.interval-time.time()))
            return db.execute("INSERT INTO calls(arm,at,status) VALUES(?,?,'reserved')",(self.arm,time.time())).lastrowid

    def handle_request(self,request):
        idx=self.reserve()
        t=time.monotonic()
        status="transport_error"
        usage={}
        try:
            response=self.inner.handle_request(request)
            status=str(response.status_code)
            response.read()
            try:
                usage=response.json().get("usage") or {}
            except (ValueError,AttributeError):
                pass
            return response
        finally:
            with sqlite3.connect(self.path,timeout=120) as db:
                db.execute("UPDATE calls SET status=?,elapsed=?,tokens_in=?,tokens_out=? WHERE id=?",
                           (status,time.monotonic()-t,usage.get("prompt_tokens"),usage.get("completion_tokens"),idx))


def costs(root):
    with sqlite3.connect(root/"ledger.sqlite") as db:
        db.row_factory=sqlite3.Row
        return [dict(x) for x in db.execute("SELECT * FROM calls ORDER BY id")]


def run_one(root,sample,branch,*,cfg=None,runtime=None,cap=192,resuming=False):
    i=sample["id"]
    arm=branch+"/"+i
    folder=root/arm
    checkpoint=folder
    if resuming:
        folder=folder/"continued"
    dest=folder/"result.json"
    if dest.exists():
        return read(dest)
    snap=read(root/"inputs"/(i+".json"))
    assert v6.digest(snap)==sample["input"]
    edge=Citation.model_validate(snap["edge"])
    doc=Document.model_validate(snap["document"])
    blocks=[Block(**b) for b in snap["blocks"]]
    loc=research_runtime.find_location(blocks,edge)
    assert [x.model_dump(mode="json") for x in loc.excerpts]==snap["anchors"]
    if not loc.excerpts:
        raise RuntimeError("unmatched snapshot: freeze identical recovery tools first")
    cfg=cfg or settings(branch)
    if not cfg.llm_enabled:
        raise RuntimeError("credentials missing")
    store=Store(checkpoint,arm)
    store.put("fixed_document:"+i,True)
    transport=Ledger(root,arm,cfg.openai_requests_per_minute)
    transport.total_cap=cap
    used=sum(x["arm"]==arm for x in costs(root))
    model=Model(cfg,store,12-used,transport=transport)
    runtime=runtime or (v6 if branch=="V6" else research_runtime)
    start=time.monotonic()
    try:
        _,spans,ref,findings,reason=runtime.investigate(edge,None,model,doc,blocks,{},snap["contribution"])
        record=store.get("research:"+i)
        ev=Evidence(evidence_id=i,target=edge.target,citing=edge.paper,relations=edge.relations,
                    document=doc,excerpts=spans,findings=findings,reference=ref,
                    reason=reason,status=Status.VERIFIED if findings else Status.NEEDS_REVIEW)
        cases=collect_high_value({i:ev},[])
        events=store.events("llm")
        result=dict(branch=branch,id=i,input=sample["input"],record=record,
              native=[x.model_dump(mode="json") for x in findings],cases=[x.model_dump(mode="json") for x in cases],
              cached=len(store.events("model_cache")),elapsed=time.monotonic()-start,
              parsed=sum(x["result"]=="parsed" for x in events))
        save(dest,result)
        print(arm,record["stop"],len(record["claims"]),model.calls,flush=True)
        return result
    except Exception as exc:
        save(folder/"failure.json",dict(error=type(exc).__name__,calls=model.calls))
        raise
    finally:
        save(folder/"trace.json",store.events("llm"))
        save(root/"ledger.json",costs(root))
        transport.inner.close()
        store.close()


def execute(root,mode):
    manifest=freeze(root)
    if mode=="dry-run":
        print(manifest["samples"])
        return
    for n,sample in enumerate(manifest["samples"]):
        if n==2 and mode=="smoke":
            break
        for branch in sample["order"]:
            result=run_one(root,sample,branch)
            ledger=costs(root)
            if result["input"]!=sample["input"] or len(ledger)>192:
                raise RuntimeError("integrity")
            if not result["parsed"] and ledger and ledger[-1]["status"] not in ("200","reserved"):
                raise RuntimeError("gateway unavailable: "+ledger[-1]["status"])
        if n==1:
            for s in manifest["samples"][:2]:
                for b in BRANCHES:
                    folder=root/b/s["id"]
                    rr=read(folder/"result.json")
                    assert rr["parsed"] and rr["record"]["pdf"]==s["pdf"]
                    assert len(rr["record"]["steps"])<=8
                    previous=root/"preflight400"/"ledger.json"
                    prior=read(previous) if previous.exists() else []
                    assert len(read(folder/"trace.json"))==sum(x["arm"]==b+"/"+s["id"] and x not in prior for x in costs(root))
                    assert all(x["prompt"] in (["facts_v6"] if b=="V6" else ["relation_research","claim_review"])
                               for x in read(folder/"trace.json"))
            save(root/"smoke.json",dict(checked=4,requests=len(costs(root))))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["audit","dry-run","smoke","quick","resume"])
    mode=parser.parse_args().mode
    if mode=="audit":
        audit(ROOT)
    else:
        execute(ROOT,mode)
