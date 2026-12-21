"""Collect public ecosystem evidence for an existing representative-work portfolio."""

from collections import Counter
import json
import os
from pathlib import Path
import re
import ssl
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal

import typer

from . import github_forks, github_issues, hf_derivatives, web_impact_search
from .ecosystem import investigate
from .http import Web
from .impact_common import Collector, EcosystemImpactCase, ImpactConfig, as_dict, items, project_names, slug
from .llm import Model
from .models import Paper, Settings
from .store import Store, timestamp

app = typer.Typer(add_completion=False)
MODULES = ("github_fork", "github_issue", "huggingface_model", "web_article")
SELECTIONS = {"github": MODULES[:2], "huggingface": MODULES[2:3], "web": MODULES[3:]}


def load(path, default):
    return json.loads(path.read_bytes()) if path.is_file() else default


def inputs(folder, store):
    ranking = load(folder / "representative_ranking.json", None)
    if ranking is None:
        ranking = store.get("representative_ranking") or []
    representatives = load(folder / "representatives.json", store.get("representatives") or [])
    selected = [row for row in items(ranking) if row.get("selected")]
    papers = {
        paper.key: paper
        for row in items(representatives) or selected
        for paper in [Paper.model_validate(row["paper"])]
    }
    if not papers:
        raise ValueError("运行缺少正式代表作，请先完成代表作选择")
    by_title = {paper.title: paper.key for paper in papers.values()}
    assets = {key: {} for key in papers}
    for row in selected:
        paper = Paper.model_validate(row["paper"])
        if paper.key in assets:
            for asset in items(row.get("resources")):
                if slug(asset.get("name")) and asset.get("platform") in {
                    "GitHub",
                    "models",
                    "datasets",
                    "spaces",
                }:
                    assets[paper.key][(asset["platform"], asset["name"].casefold())] = asset
    for asset in items(load(folder / "ecosystem.json", [])):
        key = by_title.get(asset.get("target"))
        if (
            key
            and asset.get("selected", True)
            and slug(asset.get("name"))
            and asset.get("platform") in {"GitHub", "models", "datasets", "spaces"}
        ):
            assets[key][(asset["platform"], asset["name"].casefold())] = asset
    prior = load(folder / "adoption.json", [])
    return [
        (
            paper,
            list(assets[key].values()),
            {
                asset["name"].casefold()
                for asset in items(prior)
                if asset.get("target") == paper.title and slug(asset.get("name"))
            },
        )
        for key, paper in papers.items()
    ]


def write(path, value):
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, encoding="utf-8", mode="w", delete=False) as file:
            temp = Path(file.name)
            json.dump(value, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def collect(folder, ctx, works, *, only=None, discover_missing=True):
    active = SELECTIONS[only] if only else MODULES
    output = folder / "ecosystem_impact.json"
    previous = load(output, {})
    active_papers = {paper.key for paper, _, _ in works}
    cases = [
        EcosystemImpactCase.model_validate(case)
        for case in previous.get("cases", [])
        if case["source_type"] not in active and case["target_work_id"] in active_papers
    ]
    modules = {name: value for name, value in previous.get("modules", {}).items() if name not in active}
    lookup_errors = []
    before = ctx.web.store.events("http")
    event_cursor = before[-1]["event_id"] if before else 0
    prepared = []
    for paper, assets, old_derivatives in works:
        find_github = only in {None, "github"} and not any(x["platform"] == "GitHub" for x in assets)
        find_models = only in {None, "huggingface"} and not any(x["platform"] == "models" for x in assets)
        if discover_missing and (find_github or find_models):
            try:
                new = investigate(ctx.web, paper, github=find_github, huggingface=find_models)
                combined = {(x["platform"], x["name"].casefold()): x for x in new + assets}
                assets = list(combined.values())
            except (ValueError, KeyError, TypeError, OSError) as error:
                lookup_errors.append({"target_work": paper.title, "reason": type(error).__name__})
        repos = [asset["name"] for asset in assets if asset["platform"] == "GitHub"]
        if discover_missing and only in {None, "github"}:
            canonical = []
            for repo in repos:
                metadata = as_dict(ctx.github(repo))
                if not metadata.get("private"):
                    canonical.append(slug(metadata.get("full_name")) or repo)
            repos = list(dict.fromkeys(canonical))
        prepared.append((paper, assets, old_derivatives, repos))
    if discover_missing:
        lookup_errors.extend(
            {"reason": event["result"], "url": event["url"]}
            for event in ctx.web.store.events("http")
            if event["event_id"] > event_cursor and event.get("result") not in {"downloaded", "cache_hit"}
        )

    for name in active:
        ctx.errors, ctx.stats = [], {}
        start_http, start_model = ctx.web.calls, ctx.model.calls
        failed = eligible = 0
        for paper, assets, legacy_derivatives, repos in prepared:
            names = project_names(ctx.config, paper, assets)
            if (
                name in MODULES[:2]
                and not repos
                or name == "huggingface_model"
                and not any(asset["platform"] == "models" for asset in assets)
            ):
                ctx.count("works_without_resources")
                continue
            eligible += 1
            try:
                if name == "github_fork":
                    result = github_forks.collect(ctx, paper, repos)
                elif name == "github_issue":
                    result = github_issues.collect(ctx, paper, repos)
                elif name == "huggingface_model":
                    result = hf_derivatives.collect(ctx, paper, assets, names, legacy_derivatives)
                else:
                    result = web_impact_search.collect(ctx, paper, names[0] if names else paper.title[:160])
                cases.extend(result)
            except Exception as error:
                # Module/representative failure is recorded without losing other collectors' results.
                failed += 1
                ctx.errors.append({"target_work": paper.title, "reason": type(error).__name__})
        missing_key = any(error["reason"] == "missing_TAVILY_API_KEY" for error in ctx.errors)
        unavailable_search = (
            name == "web_article"
            and ctx.errors
            and not ctx.stats.get("web_candidates")
            and all(error["reason"] in {"http_401", "http_403"} for error in ctx.errors)
        )
        status = (
            "skipped"
            if not eligible or missing_key or unavailable_search
            else ("failed" if failed == eligible else "partial" if ctx.errors else "complete")
        )
        modules[name] = dict(
            status=status,
            statistics=ctx.stats,
            errors=ctx.errors,
            http_requests=ctx.web.calls - start_http,
            model_requests=ctx.model.calls - start_model,
        )
    unique = {}
    priority = {"rejected": 0, "candidate": 1, "verified": 2}
    confidence = {"low": 0, "medium": 1, "high": 2}
    for case in cases:
        current = unique.get(case.case_id)
        score = (priority[case.verification_status], confidence[case.confidence])
        if current is None or score > (priority[current.verification_status], confidence[current.confidence]):
            unique[case.case_id] = case
        elif (
            case.source_type == "huggingface_model"
            and case.verification_status == current.verification_status
        ):
            bases = set(current.details.get("related_base_models", [current.details["base_model"]]))
            current.details["related_base_models"] = sorted(bases | {case.details["base_model"]})
    statistics = {
        name: dict(Counter(case.verification_status for case in unique.values() if case.source_type == name))
        for name in MODULES
    }
    statistics["valuable_forks"] = sum(
        case.source_type == "github_fork"
        and case.impact_type != "DIRECT_FORK"
        and case.verification_status == "verified"
        for case in unique.values()
    )
    value = {
        "schema_version": 1,
        "run_id": folder.name,
        "generated_at": timestamp(),
        "config": ctx.config.model_dump(),
        "representatives": len(works),
        "statistics": statistics,
        "resource_discovery_errors": lookup_errors,
        "model_available": ctx.settings.llm_enabled and bool(ctx.model.budget),
        "modules": modules,
        "cases": [case.model_dump(mode="json") for case in unique.values()],
    }
    if "scholar_impact" in previous:
        value["scholar_impact"] = previous["scholar_impact"]
    write(output, value)
    return value


def run(
    run_id,
    *,
    data_dir=Path("data"),
    output_dir=Path("outputs"),
    config_path=None,
    only=None,
    refresh=False,
    cache_only=False,
):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise ValueError("运行编号仅允许字母、数字、下划线及连字符")
    folder = output_dir / run_id
    if not folder.is_dir():
        raise FileNotFoundError("找不到调研产物目录")
    store = Store(data_dir, run_id)
    evidence_store = Store(data_dir, "ecosystem-impact/" + run_id)
    web = None
    try:
        works = inputs(folder, store)
        scope = (load(folder / "manifest.json", None) or store.get("manifest") or {}).get("scope", {})
        raw = load(config_path, {}) if config_path else scope.get("ecosystem_impact") or {}
        config = ImpactConfig.model_validate(raw)
        settings = Settings()
        web = Web(
            evidence_store,
            config.http_budget,
            cache_only=cache_only,
            refresh=refresh,
            url_guard=web_impact_search.guard_public_request,
            verify=ssl.create_default_context(),
        )
        model = Model(settings, evidence_store, 0 if cache_only else config.llm_budget)
        with evidence_store.lease("ecosystem-impact:" + run_id, ttl=45, renew=True, wait=False) as acquired:
            if not acquired:
                raise ValueError("该运行正在采集生态影响")
            return collect(folder, Collector(web, model, settings, config), works, only=only)
    finally:
        if web:
            web.client.close()
        evidence_store.close()
        store.close()


@app.command()
def main(
    run_id: str,
    only: Annotated[Literal["github", "huggingface", "web"] | None, typer.Option()] = None,
    refresh: Annotated[bool, typer.Option(help="刷新公开来源快照")] = False,
    cache_only: Annotated[bool, typer.Option(help="只读取已归档的网络与模型响应")] = False,
    config: Annotated[Path | None, typer.Option(help="生态采集参数 JSON 文件")] = None,
    data_dir: Annotated[Path, typer.Option()] = Path("data"),
    output_dir: Annotated[Path, typer.Option()] = Path("outputs"),
):
    if refresh and cache_only:
        raise typer.BadParameter("--refresh 不能与 --cache-only 组合")
    if config and not config.is_file():
        raise typer.BadParameter("找不到配置文件", param_hint="--config")
    try:
        result = run(
            run_id,
            data_dir=data_dir,
            output_dir=output_dir,
            config_path=config,
            only=only,
            refresh=refresh,
            cache_only=cache_only,
        )
    except (ValueError, OSError) as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(str(output_dir / run_id / "ecosystem_impact.json"))
    typer.echo(
        json.dumps(
            {
                "statistics": result["statistics"],
                "modules": {k: v["status"] for k, v in result["modules"].items()},
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    app()
