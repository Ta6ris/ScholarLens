from __future__ import annotations

from contextlib import nullcontext
import json
import re
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from .models import Scope, Settings
from .store import Store, timestamp

app = typer.Typer(
    no_args_is_help=True, help="CitationScope 学者影响力调研", pretty_exceptions_show_locals=False
)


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
        scope = None
        if config:
            raw = json.loads(config.read_bytes())
            if not raw.get("scholar"):
                raise typer.BadParameter("请提供目标学者")
            if raw.get("model"):
                settings = settings.model_copy(update={"openai_model": raw["model"]})
            scope = Scope.model_validate(
                {
                    "institution": "",
                    "institution_zh": "",
                    "scholar_zh": "",
                    "homepage": None,
                    "pilot_works": 8,
                    **raw,
                }
            )
    except (ValidationError, OSError, ValueError) as error:
        raise typer.BadParameter(f"配置读取失败 ({type(error).__name__})") from error
    ctx.obj = (settings, scope, run_id, data_dir, output_dir / run_id)


def execute(ctx: typer.Context, phase: str) -> None:
    settings, _, run_id, data_dir, *_ = ctx.obj
    store = Store(data_dir, run_id)
    managed = phase in {"run", "discover", "analyze"}
    lock = store.lease("run:" + run_id, ttl=45, wait=False, renew=True) if managed else nullcontext(True)
    try:
        with lock as acquired:
            if not acquired:
                raise typer.BadParameter("此运行编号已在执行，使用同一编号恢复前请等待当前进程结束")
            execute_run(ctx, phase, store)
    finally:
        store.close()


def execute_run(ctx: typer.Context, phase: str, store: Store) -> None:
    from .pipeline import Pipeline
    from .export import report

    settings, scope, run_id, _, out = ctx.obj
    if phase in ("report", "stats"):
        report(out)
        return
    if not scope:
        if not (out / "scope.json").exists():
            raise typer.BadParameter("请指定 --config")
        spec = json.loads((out / "scope.json").read_bytes())
        scope = Scope.model_validate(spec["scope"])
        settings = settings.model_copy(update={"openai_model": spec["model"]})
    if scope.fulltext_limit < scope.representatives:
        raise typer.BadParameter("全文预算不足")
    scope = scope.model_copy(
        update={
            "candidates_per_work": min(
                scope.candidates_per_work, scope.fulltext_limit // scope.representatives
            )
        }
    )
    pipeline = Pipeline(out, scope, settings)
    store.put("manifest", dict(scope=scope.model_dump(mode="json"), started_at=timestamp()))
    pipeline.run(phase)
    store.event("phase_end", dict(phase=phase))
    typer.echo(str(out))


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


if __name__ == "__main__":
    app()
