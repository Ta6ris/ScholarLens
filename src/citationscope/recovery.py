"""Second pass for late-arriving PDFs. Keep the sample frozen and archive prior decisions."""
import sys
from pathlib import Path

from .analysis import inspect
from .discovery import load_discovery
from .http import Web
from .llm import Model
from .locator import numeric_setting, named_usage
from .models import Decision, Settings
from .scholarly import Scholarly
from .store import Store


def repair(run, *, export_result=True, retry=False):
    store = Store(Path("data"), run)
    if not store.events("analysis_stop"):
        raise RuntimeError("Finish analysis first")
    settings = Settings()
    scope = store.get("manifest")["scope"]
    existing, people = store.read_evidence()
    folder = Path("outputs") / run
    initial = folder / "initial_coverage.json"
    if not initial.exists() and (folder / "coverage.json").exists():
        initial.write_bytes((folder / "coverage.json").read_bytes())
    works, _, edges = load_discovery(store)
    contributions = {r.paper.key:r.contribution for r in works}
    if retry:
        from .prefetch import prefetch
        late = Store(Path("data"), "retry-" + run)
        client = Web(late, 100)
        prefetch(client, [e.citing for e in existing.values() if not e.document], workers=2, transfer_timeout=120)
        client.client.close()
        late.close()
    web = Web(store, 1, cache_only=True)
    model = Model(settings, store, max(0, scope["llm_budget"] - len(store.events("llm"))))
    scholarly = Scholarly(web, settings)
    recovered = 0
    for edge in edges:
        key = edge.evidence_id
        old = existing.get(key)
        if not old:
            continue
        revisit = any(numeric_setting(s.quote, a) or (s.marker_grouped and named_usage(s.quote, old.target))
                      for s in old.excerpts for a in s.anchor.split("; "))
        if old.document and (not revisit or store.get("relocated:" + key)):
            continue
        result = inspect(edge, scholarly, model, old, contributions.get(edge.target.key,""))
        if result.document:
            if old.document:
                store.put("relocated:" + key, True)
            store.event("span_review" if old.document else "late_pdf", {"evidence_id":key, "previous":old.model_dump(mode="json"),
                                     "sha256":result.document.sha256, "stage":result.stage})
            store.save_evidence(result, [p for p in people if p.evidence_id == key])
            store.decision(Decision(trigger="span_review" if revisit else "late_pdf",
                                    observation="检查单位数值或多来源独立引用。" if revisit else "首轮未取得可用 PDF，重新检查本地缓存。",
                                    action="重新定位并复核全文", tool="本地缓存和引用核查流程",
                                    result=result.stage, decision="保留原有身份核查及样本编号，归档前一版本。",
                                    evidence_ids=[key]))
            recovered += int(not old.document)
    from .audit import audit
    audit(store, model)
    store.event("phase_end", {"phase":"repair", "llm_calls":model.calls,"recovered":recovered})
    print("Recovered documents:",recovered,flush=True)
    if export_result:
        from .reporting import export
        export(store, Path("outputs") / run)
    web.client.close()
    store.close()


if __name__ == "__main__":
    repair(sys.argv[1], retry="--retry" in sys.argv)
