import copy
from citationscope.v90 import bind,investigate

def test_quote_requires_real_visible_page():
    f=dict(intent='protocol',statement='Used settings',evidence=[dict(page=1,quote='Used settings from the paper')])
    pages={'1':'Used settings from the paper.'}
    assert bind(f,pages,[])
    view=[dict(page=1,text=pages['1'])]
    assert not bind(f,pages,view)
    assert bind(f,{'1':'Different text'},view)

def test_pair_and_withdraw():
    pages={'1':'We use the first system.','2':'We extend the first system.'}
    info=dict(initial=[dict(page=1,text=pages['1'])],credentials=[])
    def call(i,*_):
        return dict(next='page 2' if not i else 'finish',withdraw=['1.0'] if i else [],
            facts=[dict(intent='extension' if i else 'adoption',statement=pages[str(i+1)],
                    evidence=[dict(page=i+1,quote=pages[str(i+1)])])])
    results={}
    investigate(info,pages,call,lambda k,v:results.update({k:copy.deepcopy(v)}))
    assert list(results['direct']['facts'])==['1.0']
    assert list(results['agent']['facts'])==['2.0']

def test_repeat_stops():
    results={}
    investigate(dict(initial=[],credentials=[]),{},lambda *_:dict(next='search keyword'),
        lambda k,v:results.update({k:copy.deepcopy(v)}))
    assert len(results['agent']['trace'])==2



def test_live_cli_selects_then_reads(tmp_path, monkeypatch):
    import json
    from typer.testing import CliRunner
    from citationscope import analysis, cli, active_search
    from citationscope.models import Paper, Document
    from citationscope.fulltext import pdf_blocks
    import pymupdf, hashlib

    monkeypatch.setenv("HARNESS_VERSION", "V9.1")
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test")
    monkeypatch.setenv("OPENAI_MODEL", "offline-test")
    candidates = [Paper(title="Sample ranking "+str(i), year=2020, doi="10.5555/"+str(i),
                        cited_by_count=100-i) for i in range(3)]
    citing = Paper(title="Synthetic follow-up", year=2023, doi="10.5555/test")
    monkeypatch.setattr(cli.Scholarly, "homepage", lambda *_: ({}, candidates))
    monkeypatch.setattr(cli.Scholarly, "resolve_scholar", lambda *_: ("A123", []))
    monkeypatch.setattr(cli.Scholarly, "target_works", lambda *_: [(p, "profile") for p in candidates])
    monkeypatch.setattr(cli.Scholarly, "citations", lambda *_: ([(citing, ["OpenAlex"])], {}))
    monkeypatch.setattr(cli.Scholarly, "citation_gap", "", raising=False)
    monkeypatch.setattr(active_search, "expand", lambda *args: args[-1])
    monkeypatch.setattr(analysis,"enrich_contributions",lambda *_:None)
    monkeypatch.setattr(analysis.ResearchProfiles,"scan",lambda *args,**kw:dict(priorities={}))
    monkeypatch.setattr(analysis.Identities,"verify",lambda *_:[])
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((40,50),"Synthetic follow-up 10.5555/test")
        page.insert_textbox((40,90,500,650),"Synthetic document with no attributable reference. "*20)
        data = pdf.tobytes()
    (tmp_path/"data").mkdir()
    (tmp_path/"data"/"fixture.pdf").write_bytes(data)
    doc = Document(file="fixture.pdf",url="https://example.org/test",source="fixture",
                   sha256=hashlib.sha256(data).hexdigest())
    blocks,_ = pdf_blocks(data)
    monkeypatch.setattr(analysis,"try_links",lambda *_:(doc,blocks))
    calls=[]
    def ask(self,name,data):
        calls.append(name)
        if name=="representative_selection":
            return {"selected":[{"key":candidates[2].key,"reason":"relevant contribution"}]}
        if name=="portfolio_review":return None
        assert name=="facts_v91" and data["target"]==candidates[2].title
        return dict(next="finish",facts=[])
    monkeypatch.setattr(cli.Model,"ask",ask)
    config=tmp_path/"scope.json"
    config.write_text(json.dumps(dict(scholar="Example Researcher",institution="Test University",
                                     representatives=1,fulltext_limit=1)),encoding="utf8")
    result=CliRunner().invoke(cli.app,["--config",str(config),"--run-id","live",
        "--data-dir",str(tmp_path/"data"),"--output-dir",str(tmp_path),"run"],catch_exceptions=False)
    assert result.exit_code==0,result.output
    assert calls==["representative_selection","portfolio_review","facts_v91"]
    assert (tmp_path/"live"/"investigation_candidates.jsonl").is_file()

