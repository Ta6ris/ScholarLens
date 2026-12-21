"""Identify repository descendants and inspect their documented changes."""

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from .impact_common import as_dict, items, slug

TYPES = {
    "PORT": r"\b(?:port(?:ed)?|rewrite|rewritten|reimplement\w*)\b",
    "EXTENSION": r"\b(?:add(?:s|ed)? support|extend(?:s|ed)?|new feature|integrat(?:es|ed))\b",
    "OPTIMIZATION": r"\b(?:optimizes?|optimized|speedup|faster|reduced latency)\b",
    "REPRODUCTION": r"\b(?:reproduc(?:tion|ed|es)|replicat(?:es|ed|ion))\b",
}
UNCONFIRMED = re.compile(r"\b(?:not|never|plan to|will|could|hope to|want to)\b", re.I)


def rank(fork):
    recent = (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
    description = fork.get("description") or ""
    stars = fork.get("stargazers_count") or 0
    return (
        any(re.search(pattern, description, re.I) for pattern in TYPES.values()),
        bool(description),
        stars >= 5 and (fork.get("pushed_at") or "") >= recent,
        stars,
        fork.get("pushed_at") or "",
    )


def collect(ctx, paper, repos):
    config = ctx.config
    candidates = []
    seen = set()
    for upstream in repos:
        if len(candidates) >= config.fork_list:
            break
        limit = config.fork_list - len(candidates)
        rows = ctx.github(f"{upstream}/forks", params={"sort": "stargazers", "per_page": limit})
        for row in items(rows)[:limit]:
            name = slug(row.get("full_name"))
            if (
                name
                and name.casefold() not in seen
                and name.split("/")[0].casefold() != upstream.split("/")[0].casefold()
            ):
                seen.add(name.casefold())
                candidates.append((upstream, row))
    ctx.count("fork_candidates", len(candidates))
    return [
        inspect(ctx, paper, upstream, row)
        for upstream, row in sorted(candidates, key=lambda x: rank(x[1]), reverse=True)[: config.fork_depth]
    ]


def inspect(ctx, paper, upstream, row):
    name = row["full_name"]
    url = f"https://github.com/{name}"
    api = f"https://api.github.com/repos/{name}"
    snapshot = ctx.github(name, snapshot=True)
    detail = as_dict(json.loads(snapshot[0].data)) if snapshot else {}
    parent = as_dict(detail.get("parent"))
    root = as_dict(detail.get("source"))
    relation = next(
        (
            node["full_name"]
            for node in (parent, root)
            if str(node.get("full_name", "")).casefold() == upstream.casefold()
        ),
        "",
    )
    basic = dict(
        title=name,
        publisher=name.split("/")[0],
        publisher_type="github_account",
        metrics={"stars": detail.get("stargazers_count", row.get("stargazers_count"))},
        details={
            "source_repository": upstream,
            "fork_repository": name,
            "pushed_at": detail.get("pushed_at", row.get("pushed_at")),
        },
    )
    if (
        not relation
        or detail.get("fork") is not True
        or detail.get("private")
        or str(detail.get("full_name", "")).casefold() != name.casefold()
    ):
        return ctx.case(
            paper,
            "github_fork",
            url,
            "github_forks",
            impact_type="DIRECT_FORK",
            description="Fork 详情尚未确认与目标仓库的关系",
            evidence=snapshot,
            **basic,
        )
    base = as_dict(ctx.github(upstream))
    base_branch = base.get("default_branch") or parent.get("default_branch")
    fork_branch = detail.get("default_branch") or row.get("default_branch")
    compare = {}
    if base_branch and fork_branch:
        head = f"{name.split('/')[0]}:{fork_branch}"
        path = f"{upstream}/compare/{quote(base_branch, safe='')}...{quote(head, safe=':')}"
        compare = as_dict(ctx.github(path))
    files = [item.get("filename") for item in items(compare.get("files")) if item.get("filename")]
    commits = [
        str(as_dict(c.get("commit")).get("message") or "")[:220] for c in items(compare.get("commits"))[:5]
    ]
    basic["metrics"]["ahead_by"] = compare.get("ahead_by")
    basic["details"].update(
        base_branch=base_branch, fork_branch=fork_branch, changed_files=files[:30], commits=commits
    )

    readme = ctx.github(f"{name}/readme", readme=True)
    text = readme.data.decode("utf-8", "replace")[:8000] if readme else ""
    readme_snapshot = (readme, ctx.web.last_fetched_at)
    base_readme = ctx.github(f"{upstream}/readme", readme=True) if text else None
    original = base_readme.data.decode("utf-8", "replace") if base_readme else ""
    claim = None
    if text and (compare.get("ahead_by", 0) or (base_readme and text != original[:8000])):
        claim = ctx.classify(
            "github_fork",
            url,
            TYPES,
            {"readme": text},
            repository=name,
            upstream=upstream,
            upstream_readme=original[:4500],
            comparison=basic["details"],
        )
    if claim:
        result, _, evidence = claim
        category = result["impact_type"]
        if (
            re.search(TYPES[category], evidence, re.I)
            and not UNCONFIRMED.search(evidence)
            and " ".join(evidence.split()).casefold() not in " ".join(original.split()).casefold()
        ):
            return ctx.case(
                paper,
                "github_fork",
                url,
                "github_forks",
                impact_type=category,
                description=f"Fork 的 README 声明 {category}，见原文和提交比较字段",
                evidence=readme_snapshot,
                evidence_text=evidence,
                evidence_url=readme.url,
                confidence="medium",
                verification_status="verified",
                **basic,
            )
    raw = snapshot[0].data.decode("utf-8", "replace")
    match = re.search(r'"full_name"\s*:\s*"' + re.escape(relation) + r'"', raw, re.I)
    return ctx.case(
        paper,
        "github_fork",
        url,
        "github_forks",
        impact_type="DIRECT_FORK",
        description="GitHub 详情确认 Fork 关系。实质改动类型仍需证据。",
        evidence=snapshot,
        evidence_url=api,
        evidence_text=match.group() if match else "",
        confidence="high" if match else "low",
        verification_status="verified" if match else "candidate",
        **basic,
    )
