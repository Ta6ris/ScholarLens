from __future__ import annotations

from contextlib import nullcontext
import json
import re
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from .discovery import discover, load_discovery
from .http import Web, public_url
from .llm import Model
from .models import Scope, Settings
from .scholarly import Scholarly
from .store import Store, timestamp

app = typer.Typer(no_args_is_help=True, help="CitationScope 学者影响力调研", pretty_exceptions_show_locals=False)


@app.callback()
def options(
    ctx: typer.Context,
    config: Annotated[Path | None, typer.Option(help="调研范围 JSON 文件")] = None,
    run_id: Annotated[str, typer.Option(help="断点续跑所使用的运行编号")] = "kaiyu",
    data_dir: Annotated[Path, typer.Option(help="SQLite 和原始响应文件目录")] = Path("data"),
    output_dir: Annotated[Path, typer.Option(help="报告根目录")] = Path("outputs"),
    reuse_from: Annotated[str | None, typer.Option(help="读取既有运行的学者、代表作、候选与缓存")] = None,
    same_sample: Annotated[bool, typer.Option(help="按既有运行的全文样本复算")] = False,
    cache_only: Annotated[bool, typer.Option(help="学术来源只读本地缓存")] = False,
    research_input: Annotated[Path | None, typer.Option(help="B 层固定代表作或 C 层固定文档输入")] = None,
    resume_repaired_harness: Annotated[bool, typer.Option(help="保留实验配置，记录修复后的代码版本并续跑")] = False,
) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise typer.BadParameter("仅允许字母、数字、下划线及连字符", param_hint="--run-id")
    try:
        settings = Settings()
        if "harness_version" not in settings.model_fields_set:
            settings = Settings(harness_version="V6.7" if research_input else
                                "V9.1" if reuse_from or cache_only or not settings.openai_api_key else "V9.8")
        raw = json.loads(config.read_bytes()) if config else None
        if isinstance(raw,dict) and raw.get("harness_version") in {"V9.2","V9.3","V9.4","V9.5","V9.6","V9.7","V9.8"}:
            settings=Settings(harness_version=raw["harness_version"])
        if isinstance(raw, dict) and settings.harness_version not in {"legacy", "V0"}:
            if not raw.get("scholar"):
                raise typer.BadParameter("新版调研配置须明确指定学者")
            raw = {"scholar_zh": "", "institution": "", "institution_zh": "", "homepage": None, **raw}
        if settings.harness_version in {"V9.2","V9.3","V9.4","V9.5","V9.6","V9.7","V9.8"} and isinstance(raw,dict):
            if raw.get("model"):
                settings=settings.model_copy(update={"openai_model":raw["model"]})
            raw.setdefault("pilot_works",8)
        scope = Scope.model_validate(raw) if config else None
    except (ValidationError, OSError, ValueError) as error:
        raise typer.BadParameter(f"配置读取失败 ({type(error).__name__})") from error
    if same_sample and not reuse_from:
        raise typer.BadParameter("--same-sample 需要 --reuse-from")
    if reuse_from == run_id:
        raise typer.BadParameter("--reuse-from 应使用不同运行编号")
    ctx.obj = (settings, scope, run_id, data_dir, output_dir / run_id, reuse_from, same_sample, cache_only, research_input,
               resume_repaired_harness)


def execute(ctx: typer.Context, phase: str) -> None:
    settings, _, run_id, data_dir, *_ = ctx.obj
    store = Store(data_dir, run_id)
    managed = settings.harness_version not in {"legacy", "V0"} and phase in {"run", "discover", "analyze"}
    lock = store.lease("run:" + run_id, ttl=45, wait=False, renew=True) if managed else nullcontext(True)
    try:
        with lock as acquired:
            if not acquired:
                raise typer.BadParameter("此运行编号已在执行，使用同一编号恢复前请等待当前进程结束")
            execute_run(ctx, phase, store)
    finally:
        store.close()


def execute_run(ctx: typer.Context, phase: str, store: Store) -> None:
    settings, scope, run_id, data_dir, output_dir, reuse_from, same_sample, cache_only, research_input, resume_repaired = ctx.obj
    if settings.harness_version in {"V9.2","V9.3","V9.4","V9.5","V9.6","V9.7","V9.8"} and phase in {"run","discover"} and not scope and not (output_dir/"scope.json").exists() and not store.get("manifest"):
        raise typer.BadParameter("请使用 --config 指定目标学者与调查范围")
    if settings.harness_version in {"V9.2","V9.3","V9.4","V9.5","V9.6","V9.7","V9.8"} and phase in {"run","discover","analyze","report","stats"} and (
            scope or (output_dir/"scope.json").exists()):
        from .v92 import Pipeline
        from .report92 import report
        if phase in {"report","stats"}:
            report(output_dir)
            typer.echo(str(output_dir/"coverage.json"))
            return
        if not scope:
            spec=json.loads((output_dir/"scope.json").read_bytes())
            scope=Scope.model_validate(spec["scope"])
            settings=Settings(harness_version="V"+spec["version"],openai_model=spec["model"])
        if reuse_from or research_input or cache_only or not scope.pilot_works:
            raise typer.BadParameter("在线调查需要全新来源和代表作试调查")
        if scope.fulltext_limit < scope.representatives:
            raise typer.BadParameter("正式调查预算少于代表作数")
        scope=scope.model_copy(update={"candidates_per_work":min(scope.candidates_per_work,
                              scope.fulltext_limit//scope.representatives)})
        if store.get("manifest") and not (output_dir/"scope.json").exists():
            raise typer.BadParameter("请为新版调查使用新运行编号")
        pipeline=Pipeline(output_dir,scope,settings)
        if not store.get("manifest"):
            store.put("manifest",dict(scope=scope.model_dump(mode="json"),started_at=timestamp()))
        pipeline.run(phase)
        store.event("phase_end",dict(phase=phase))
        return
    web, source = None, None
    try:
        config = {"level":settings.research_level, "model":settings.openai_model, "steps":settings.research_steps}
        managed = settings.harness_version not in {"legacy", "V0"}
        fixture = None
        if research_input:
            if reuse_from or settings.harness_version == "legacy":
                raise typer.BadParameter("--research-input 需要启用研究模式，且不能与 --reuse-from 组合")
            from .research_experiments import LabInput
            try:
                fixture = LabInput.model_validate_json(research_input.read_bytes())
            except (ValidationError, OSError) as error:
                raise typer.BadParameter(f"固定实验输入无法读取或校验 ({type(error).__name__})") from error
            cache_only = cache_only or fixture.layer == "C"
        if settings.harness_version != "legacy":
            from .research_experiments import signature
            config.update(signature(settings, fixture))
        if resume_repaired and (not managed or phase != "analyze" or not store.get("analysis_plan")):
            raise typer.BadParameter("修复续跑仅适用于已有调查计划的新版 analyze")
        revision = {}
        if settings.research_level and phase in {"run","discover","analyze"}:
            if not settings.llm_enabled:
                raise typer.BadParameter("自主调查需要配置模型")
            saved = store.get("research_config") or {}
            if saved.get("input_sha256") and not fixture:
                config.update({key: saved[key] for key in ("input_sha256", "layer")})
            previous = {k: v for k, v in saved.items() if k != "scope_sha256"}
            if store.get("manifest") and previous != config:
                changed = {k for k in previous.keys() | config.keys() if previous.get(k) != config.get(k)}
                if not resume_repaired or not changed <= {"git_commit", "source_sha256", "tool_version"}:
                    raise typer.BadParameter("请使用新的运行编号，避免不同研究配置混用")
                revision = {k: {"before": previous.get(k), "after": config.get(k)} for k in sorted(changed)}
        elif phase in {"run","discover","analyze"} and store.get("research_config"):
            raise typer.BadParameter("请使用原自主调查配置或新的运行编号")
        prior = store.get("manifest")
        if prior:
            if scope and scope != Scope.model_validate(prior["scope"]):
                raise typer.BadParameter("该运行编号已有不同范围，请换用新的 --run-id。")
            scope = Scope.model_validate(prior["scope"])
            if reuse_from and (reuse_from != prior.get("reuse_from") or same_sample != prior.get("same_sample")):
                raise typer.BadParameter("运行已绑定其他复算配置")
            reuse_from, same_sample = prior.get("reuse_from"), prior.get("same_sample", False)
            cache_only = prior.get("cache_only", False) or cache_only
        elif phase in {"report", "stats", "analyze"}:
            typer.echo("未找到调研记录，请先运行 discover 或 run。", err=True)
            raise typer.Exit(2)
        else:
            if reuse_from:
                if managed:
                    raise typer.BadParameter("新版固定样本实验请使用 --research-input")
                source = Store(data_dir, reuse_from)
                if not source.get("representatives"):
                    raise typer.BadParameter("来源运行没有代表作")
                if same_sample and source.get("analysis_plan") is None:
                    raise typer.BadParameter("来源运行没有全文样本")
                scope = scope or Scope.model_validate(source.get("manifest")["scope"])
                if scope != Scope.model_validate(source.get("manifest")["scope"]):
                    raise typer.BadParameter("复算配置须沿用原始调研范围")
            scope = scope or Scope()
            if managed and config["layer"] == "A" and not ctx.obj[1]:
                raise typer.BadParameter("新版 A 层研究请显式提供学者范围配置")
            if managed and config["layer"] == "A" and (scope.representative_overrides or scope.representative_exclusions):
                raise typer.BadParameter("A 层固定代表作请使用 B 层输入")
            if fixture and not ctx.obj[1]:
                scope = Scope(scholar="Fixed study", scholar_zh="", institution="", institution_zh="", homepage=None,
                              representatives=len(fixture.works))
            store.put("manifest", {"run_id": run_id, "scope": scope.model_dump(mode="json"),
                                   "started_at": timestamp(), "engine_version": version("citationscope"),
                                   "reuse_from": reuse_from, "same_sample": same_sample, "cache_only": cache_only})
        if settings.research_level and phase in {"run", "discover", "analyze"}:
            if settings.harness_version != "legacy":
                import hashlib
                exclude = {"scholar_impact"}
                if scope.ecosystem_impact is None:
                    exclude.add("ecosystem_impact")
                config["scope_sha256"] = hashlib.sha256(scope.model_dump_json(exclude=exclude).encode()).hexdigest()
            if revision:
                store.event("harness_repair_resume", {"changes": revision, "completed_evidence_retained": True})
            store.put("research_config", config)
        if reuse_from:
            source = source or Store(data_dir, reuse_from)
            store.discovery_snapshot(source)
            if same_sample and store.get("analysis_plan") is None:
                store.put("analysis_plan", source.get("analysis_plan"))
        if phase in {"discover", "analyze", "run", "preflight"}:
            runtime = {"llm_enabled": settings.llm_enabled, "model": settings.openai_model,
                       "llm_requests_per_minute": settings.openai_requests_per_minute,
                       "llm_endpoint": public_url(str(settings.openai_base_url)) if settings.llm_enabled else "",
                       "openalex_key_present": bool(settings.openalex_api_key and settings.openalex_api_key.get_secret_value()),
                       "semantic_scholar_key_present": bool(settings.semantic_scholar_api_key and settings.semantic_scholar_api_key.get_secret_value()),
                       "web_search_provider": settings.web_search_provider,
                       "tavily_key_present": bool(settings.tavily_api_key and settings.tavily_api_key.get_secret_value()),
                       "unpaywall_enabled": bool(settings.scholarly_email)}
            store.event("phase_start", {"phase": phase, **runtime})
            web = Web(store, scope.http_budget, settings.scholarly_email, cache_only=cache_only,
                      health_rpm=settings.openalex_requests_per_minute if settings.mechanism("retrieval") else None)
            scholarly = Scholarly(web, settings)
            model = Model(settings, store, scope.llm_budget)
            if fixture:
                fixture.install(store, research_input.parent)
                if store.get("scholar") is None:
                    store.put("scholar", {"scholar": scope.scholar, "scholar_zh": scope.scholar_zh,
                                          "configured_orcid": scope.orcid, "institution": scope.institution})
            if source:
                from .discovery import enrich_snapshot
                enrich_snapshot(store, source, scope)
            if phase == "preflight":
                from .reporting import preflight
                preflight(store, scholarly, scope, output_dir)
            if phase in {"discover", "run"} and config.get("layer") != "C":
                if not managed or not model.blocked:
                    discover(store, scholarly, model, scope)
                works, _, edges = load_discovery(store)
                typer.echo(f"已登记 {len(works)} 篇代表作、{len(edges)} 条后续引用候选。")
            if phase in {"analyze", "run"}:
                from .analysis import analyze
                analyze(store, scholarly, model, scope, source=source, fixed=same_sample or config.get("layer") == "C")
            store.event("phase_end", {"phase": phase, "http_calls": web.calls, "llm_calls": model.calls})
        if phase == "stats":
            from .reporting import statistics
            typer.echo(json.dumps(statistics(store), ensure_ascii=False, indent=2))
        elif phase != "preflight":
            from .reporting import export
            export(store, output_dir)
            typer.echo(f"产物目录 {output_dir.resolve()}")
    finally:
        if web:
            web.client.close()
        if source:
            source.close()


@app.command("run")
def run_command(ctx: typer.Context) -> None:
    """检索、核查并导出报告。"""
    execute(ctx, "run")


@app.command("discover")
def discover_command(ctx: typer.Context) -> None:
    """识别学者、筛选代表作并检索后续引用。"""
    execute(ctx, "discover")


@app.command("analyze")
def analyze_command(ctx: typer.Context) -> None:
    """继续核查已检索的引用论文。"""
    execute(ctx, "analyze")


@app.command("report")
def report_command(ctx: typer.Context) -> None:
    """从本地 SQLite 重新生成报告。"""
    execute(ctx, "report")


@app.command("stats")
def stats_command(ctx: typer.Context) -> None:
    """显示已保存的覆盖统计。"""
    execute(ctx, "stats")


@app.command("preflight")
def preflight_command(ctx: typer.Context) -> None:
    """记录公开来源可访问性。"""
    execute(ctx, "preflight")


if __name__ == "__main__":
    app()
