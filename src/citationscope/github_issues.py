"""Read bounded samples of public GitHub discussions."""

import json
import re

from .impact_common import as_dict, items

KEYWORDS = re.compile(
    r"\b(?:us(?:e|ed|ing)|experience|integrat\w*|pipeline|framework|exten\w*|plugin|"
    r"deploy\w*|reproduc\w*|replicat\w*|benchmark\w*|optimi[sz]\w*|performance|speedup)\b",
    re.I,
)
TYPES = {
    "REAL_WORLD_USAGE": r"\b(?:us(?:e|ed|ing)|deploy(?:ed|ing))\b",
    "THIRD_PARTY_INTEGRATION": r"\b(?:integrat(?:ed|es|e|ion)|plugin|pipeline)\b",
    "TECHNICAL_EXTENSION": r"\b(?:implement(?:ed|s)|add(?:ed|s)|extend(?:ed|s)|optimi[sz]ed)\b",
    "REPRODUCTION": r"\b(?:reproduc(?:ed|e|tion)|replicat(?:ed|ion)|benchmark(?:ed|ing))\b",
}
ACTOR = re.compile(r"\b(?:I|we|our|my)\b", re.I)
QUESTION = re.compile(
    r"\b(?:how (?:can|do|to)|can (?:I|we|you)|is it possible|plan to|would like to|want to|"
    r"trying to|unable to|could(?:n't| not)|failed to|(?:did|do|have) not|"
    r"don't|didn't|haven't|never)\b",
    re.I,
)
EXTERNAL = {"NONE", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER"}


def body(row):
    return str(row.get("body") or "")[:3500]


def collect(ctx, paper, repos):
    config = ctx.config
    candidates = []
    remaining = config.issue_list
    for repo in repos:
        if not remaining:
            break
        rows = items(
            ctx.github(
                f"{repo}/issues",
                params={"state": "all", "sort": "comments", "direction": "desc", "per_page": remaining},
            )
        )[:remaining]
        remaining -= len(rows)
        rows = [
            row
            for row in rows
            if "pull_request" not in row and type(row.get("number")) is int and row["number"] > 0
        ]
        candidates.extend((repo, row) for row in rows)
    ctx.count("issue_candidates", len(candidates))
    candidates.sort(
        key=lambda x: (
            len(KEYWORDS.findall(str(x[1].get("title", "")) + " " + body(x[1]))),
            x[1].get("comments") or 0,
        ),
        reverse=True,
    )
    return [inspect(ctx, paper, repo, row) for repo, row in candidates[: config.issue_depth]]


def inspect(ctx, paper, repo, row):
    number = row["number"]
    url = f"https://github.com/{repo}/issues/{number}"
    path = f"{repo}/issues/{number}"
    issue = ctx.github(path, snapshot=True)
    discussion = as_dict(json.loads(issue[0].data)) if issue else row
    comments = None
    if discussion.get("comments"):
        comments = ctx.github(
            f"{path}/comments", params={"per_page": ctx.config.issue_comments}, snapshot=True
        )
    messages = {"issue": (discussion, issue, url)}
    if comments:
        selected = items(json.loads(comments[0].data))[: ctx.config.issue_comments]
        selected.sort(
            key=lambda r: (r.get("author_association") in EXTERNAL, len(KEYWORDS.findall(body(r)))),
            reverse=True,
        )
        for comment in selected:
            comment_url = comment.get("html_url", "")
            if isinstance(comment_url, str) and re.fullmatch(
                re.escape(url) + r"#issuecomment-\d+", comment_url
            ):
                messages[comment_url] = (comment, comments, comment_url)
    documents = {key: body(message) for key, (message, _, _) in messages.items() if body(message)}
    basic = dict(
        title=str(row.get("title") or f"Issue #{number}"),
        metrics={"comments": discussion.get("comments")},
        details={"repository": repo, "issue_number": number},
        published_at=discussion.get("created_at"),
    )
    classification = (
        ctx.classify(
            "github_issue",
            url,
            {*TYPES, "DEVELOPMENT_DISCUSSION", "ORDINARY_BUG_REPORT", "LOW_VALUE"},
            documents,
            title=basic["title"],
            repository=repo,
            participants={k: as_dict(m.get("user")).get("login") for k, (m, _, _) in messages.items()},
            author_associations={k: m.get("author_association") for k, (m, _, _) in messages.items()},
        )
        if documents
        else None
    )
    if classification:
        result, key, evidence = classification
        category = result["impact_type"]
        message, snapshot, evidence_url = messages[key]
        author = as_dict(message.get("user")).get("login")
        verified = bool(
            category in TYPES
            and snapshot
            and author
            and author.casefold() != repo.split("/")[0].casefold()
            and message.get("author_association") in EXTERNAL
            and ACTOR.search(evidence)
            and re.search(TYPES[category], evidence, re.I)
            and not QUESTION.search(evidence)
        )
        noise = category in {"ORDINARY_BUG_REPORT", "LOW_VALUE"}
        return ctx.case(
            paper,
            "github_issue",
            url,
            "github_issues",
            impact_type=category,
            publisher=author,
            publisher_type="github_account",
            evidence=snapshot,
            evidence_url=evidence_url,
            evidence_text=evidence,
            confidence="medium" if verified else "low",
            verification_status="verified" if verified else "rejected" if noise else "candidate",
            description="开发者在公开讨论中自述的行为",
            **basic,
        )
    return ctx.case(
        paper,
        "github_issue",
        url,
        "github_issues",
        impact_type="DEVELOPMENT_DISCUSSION",
        publisher=as_dict(row.get("user")).get("login"),
        evidence=issue,
        description="讨论已发现，仍需核查具体使用行为",
        **basic,
    )
