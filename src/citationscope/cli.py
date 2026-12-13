from __future__ import annotations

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
) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise typer.BadParameter("仅允许字母、数字、下划线及连字符", param_hint="--run-id")
    try:
        settings = Settings()
        scope = Scope.model_validate_json(config.read_bytes()) if config else None
    except (ValidationError, OSError) as error:
        raise typer.BadParameter(f"配置读取失败 ({type(error).__name__})") from error
    ctx.obj = (settings, scope, run_id, data_dir, output_dir / run_id)


def execute(ctx: typer.Context, phase: str) -> None:
    settings, scope, run_id, data_dir, output_dir = ctx.obj
    store = Store(data_dir, run_id)
    web = None
    try:
        prior = store.get("manifest")
        if prior:
            if scope and scope.model_dump(mode="json") != prior["scope"]:
                raise typer.BadParameter("该运行编号已有不同范围，请换用新的 --run-id。")
            scope = Scope.model_validate(prior["scope"])
        elif phase in {"report", "stats", "analyze"}:
            typer.echo("未找到调研记录，请先运行 discover 或 run。", err=True)
            raise typer.Exit(2)
        else:
            scope = scope or Scope()
            store.put("manifest", {"run_id": run_id, "scope": scope.model_dump(mode="json"),
                                   "started_at": timestamp(), "engine_version": version("citationscope")})
        if phase in {"discover", "analyze", "run", "preflight"}:
            runtime = {"llm_enabled": settings.llm_enabled, "model": settings.openai_model,
                       "llm_endpoint": public_url(str(settings.openai_base_url)) if settings.llm_enabled else "",
                       "openalex_key_present": bool(settings.openalex_api_key and settings.openalex_api_key.get_secret_value()),
                       "semantic_scholar_key_present": bool(settings.semantic_scholar_api_key and settings.semantic_scholar_api_key.get_secret_value()),
                       "unpaywall_enabled": bool(settings.scholarly_email)}
            store.event("phase_start", {"phase": phase, **runtime})
            web = Web(store, scope.http_budget, settings.scholarly_email)
            scholarly = Scholarly(web, settings)
            model = Model(settings, store, scope.llm_budget)
            if phase == "preflight":
                from .reporting import preflight
                preflight(store, scholarly, scope, output_dir)
            if phase in {"discover", "run"}:
                discover(store, scholarly, model, scope)
                works, _, edges = load_discovery(store)
                typer.echo(f"已登记 {len(works)} 篇代表作、{len(edges)} 条后续引用候选。")
            if phase in {"analyze", "run"}:
                from .analysis import analyze
                analyze(store, scholarly, model, scope)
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
        store.close()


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
