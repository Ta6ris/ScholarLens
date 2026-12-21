"""Identity-led ecosystem, academic community, and industry investigation."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import ssl
from typing import Annotated, Literal
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
import typer

from . import github_forks, github_issues, hf_derivatives
from .ecosystem_impact import load, write
from .http import Web
from .impact_common import Collector, ImpactConfig, ImpactEvidence, as_dict, canonical_url, items, slug
from .llm import Model
from .models import Scope, Settings, normalized
from .research_profiles import ResearchProfiles
from .scholarly import Scholarly, parse_homepage, person_matches
from .store import Store, timestamp
from .web_impact_search import guard_public_request

MODULES = ("open_source", "academic", "industry")


class ScholarImpactConfig(ImpactConfig):
    github_account_limit: int = Field(5, ge=1, le=5)
    github_repo_limit: int = Field(30, ge=1, le=30)
    github_repo_page_size: int = Field(30, ge=1, le=30)
    github_repo_depth: int = Field(5, ge=1, le=5)
    hf_model_limit: int = Field(30, ge=1, le=30)
    hf_model_depth: int = Field(5, ge=1, le=5)
    academic_work_limit: int = Field(100, ge=1, le=1000)
    academic_selection: Literal["resume", "balanced"] = "resume"
    academic_citing_author_limit: int = Field(20, ge=1, le=50)
    academic_citations_per_work: int = Field(10, ge=0, le=30)
    web_queries: int = Field(9, ge=1, le=10)
    web_results: int = Field(5, ge=1, le=5)
    web_pages: int = Field(10, ge=1, le=15)
    web_followup_queries: int = Field(1, ge=0, le=2)


class ScholarProfile(BaseModel):
    scholar_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    affiliations: list[str] = Field(default_factory=list)
    homepage: str = ""
    academic_ids: dict[str, str] = Field(default_factory=dict)
    verified_accounts: list[dict] = Field(default_factory=list)
    account_candidates: list[dict] = Field(default_factory=list)
    teams: list[dict] = Field(default_factory=list)
    identity_evidence: list[dict] = Field(default_factory=list)


class ScholarImpactCase(ImpactEvidence):
    target_scholar_id: str
    source_type: str
    category: Literal["open_source", "academic", "industry"]
    impact_explanation: str = ""
    related_work_ids: list[str] = Field(default_factory=list)
    related_project_ids: list[str] = Field(default_factory=list)
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    last_confirmed_at: str | None = None


@dataclass(frozen=True)
class Project:
    key: str
    title: str


class ScholarCollector(Collector):
    def error(self, url, reason, **context):
        if reason == "source_cooldown" and urlsplit(url).hostname == "api.github.com":
            self.github_cooldown_hits = getattr(self, "github_cooldown_hits", 0) + 1
            url = "https://api.github.com"
            if any(row["reason"] == reason and row["url"] == url + "/" for row in self.errors):
                return
        super().error(url, reason)
        self.errors[-1].update(context)

    def case(self, project, source_type, source_url, discovery_method, *, evidence=None, **fields):
        category = fields.pop("category", "open_source")
        relations = fields.pop("related_project_ids", [project.key] if project else [])
        original = fields["impact_type"]
        details = fields.get("details") or {}
        if source_type in {"github_fork", "github_issue", "huggingface_model"}:
            details = {**details, "original_impact_type": original}
            platform = "huggingface" if source_type == "huggingface_model" else "github"
            first_party = any(
                account["platform"] == platform
                and account["account"].casefold() == str(fields.get("publisher") or "").casefold()
                for account in self.profile.verified_accounts
            )
            if source_type == "huggingface_model":
                if first_party or details.get("publisher_relation") != "third_party":
                    fields["impact_type"] = "SAME_PUBLISHER_MODEL"
                else:
                    fields["impact_type"] = "MODEL_DERIVATIVE"
            else:
                fields["impact_type"] = {
                    "PORT": "PROJECT_EXTENSION",
                    "EXTENSION": "PROJECT_EXTENSION",
                    "OPTIMIZATION": "PROJECT_EXTENSION",
                    "REPRODUCTION": "PROJECT_REPRODUCTION",
                    "REAL_WORLD_USAGE": "THIRD_PARTY_ADOPTION",
                    "THIRD_PARTY_INTEGRATION": "THIRD_PARTY_ADOPTION",
                    "TECHNICAL_EXTENSION": "PROJECT_EXTENSION",
                }.get(original, original)
                if first_party:
                    fields["impact_type"] = "TEAM_PLATFORM_ACTIVITY"
            details["first_party_account"] = first_party
            fields["details"] = details
        seed = [
            self.profile.scholar_id,
            category,
            source_type,
            canonical_url(source_url),
            fields["impact_type"],
        ]
        fragment = urlsplit(fields.get("evidence_url") or source_url).fragment
        if fragment and source_type == "github_issue":
            seed.append(fragment)
        if category == "academic":
            seed.append(details.get("identity_key"))
        return ScholarImpactCase(
            case_id="SI-" + sha256(json.dumps(seed).encode()).hexdigest()[:20],
            target_scholar_id=self.profile.scholar_id,
            category=category,
            source_type=source_type,
            source_url=source_url,
            discovery_method=discovery_method,
            related_project_ids=relations,
            collected_at=evidence[1] if evidence else timestamp(),
            evidence_snapshot=evidence[0].file if evidence else None,
            evidence_sha256=evidence[0].sha256 if evidence else None,
            **fields,
        )


def identity_source(snapshot, quote):
    page, at = snapshot
    return {"url": page.url, "quote": quote, "snapshot": page.file, "sha256": page.sha256, "collected_at": at}


ACCOUNT = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,78}")
TEAM = re.compile(r"\b(?:lab(?:oratory)?|research (?:group|team))\b|实验室|研究团队", re.I)
ROLE = re.compile(
    r"\b(?:head|lead(?:er|s)?|director|member|principal investigator|founder|co-founder)\b|负责人|主任|成员",
    re.I,
)
SOCIAL = {"github.com": "github", "huggingface.co": "huggingface"}
RESERVED = {
    "orgs",
    "topics",
    "explore",
    "models",
    "datasets",
    "spaces",
    "collections",
    "about",
    "login",
    "join",
}


def official_links(snapshot, sections=()):
    page, _ = snapshot
    if sections:
        raw = page.data.decode("utf-8", "replace")
        heading = re.compile(r"(?m)^ {2}(\w+):\s*[\[{]")
        bounds = list(heading.finditer(raw))
        for index, mark in enumerate(bounds):
            section = mark[1]
            if section not in sections:
                continue
            end = bounds[index + 1].start() if index + 1 < len(bounds) else len(raw)
            for line in raw[mark.end() : end].splitlines():
                field = re.search(r'\b(?:github|href|url):\s*["\x27](https://[^"\x27]+)["\x27]', line)
                if not field:
                    continue
                url = canonical_url(field[1])
                bits = urlsplit(url).path.strip("/").split("/")
                if section == "lab" and len(bits) != 1 or section == "repos" and len(bits) != 2:
                    continue
                yield url, "", line.strip(), line.strip()[:900]
        return
    soup = BeautifulSoup(page.data, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    for link in soup.find_all("a", href=True):
        url = canonical_url(urljoin(page.url, link["href"]))
        if not url:
            continue
        label = link.get_text(" ", strip=True) or link.get("aria-label") or link.get("title") or ""
        context = link.parent.get_text(" ", strip=True)
        # The link itself is evidence even when it is an icon without a text label.
        quote = str(link)[:900]
        yield url, label, context[:850], quote


def profile_for(ctx, scope, archived, config):
    homepage = str(scope.homepage or archived.get("url") or "")
    aliases = list(
        dict.fromkeys(
            value
            for value in (
                scope.scholar,
                scope.scholar_zh,
                archived.get("scholar"),
                *archived.get("aliases", []),
            )
            if value
        )
    )
    affiliations = list(
        dict.fromkeys(
            value for value in (scope.institution, scope.institution_zh, archived.get("institution")) if value
        )
    )
    stable = [normalized(scope.scholar), normalized(scope.institution), homepage]
    profile = ScholarProfile(
        scholar_id="S-" + sha256(json.dumps(stable).encode()).hexdigest()[:16],
        name=scope.scholar_zh or scope.scholar,
        aliases=aliases,
        affiliations=affiliations,
        homepage=homepage,
        academic_ids={
            k: value
            for k, value in {
                "orcid": scope.orcid or archived.get("configured_orcid"),
                "openalex_id": archived.get("openalex_id"),
                "semantic_id": archived.get("semantic_id"),
            }.items()
            if value
        },
    )
    ctx.profile = profile
    pages = []
    home_works = []
    if not homepage:
        ctx.error("", "official_homepage_missing")
        return profile, home_works, pages
    # Reuse the public academic profile fetch and publication parser.
    response = ResearchProfiles(Scholarly(ctx.web, ctx.settings)).fetch(homepage)
    if not response:
        ctx.error(homepage, ctx.web.last_error or "official_homepage_unavailable")
        return profile, home_works, pages
    home = (response, ctx.web.last_fetched_at)
    parsed, works = parse_homepage(response.data, response.url)
    soup = BeautifulSoup(response.data, "html.parser")
    heading = parsed["heading"] or (soup.title.get_text(" ", strip=True) if soup.title else "")
    if not any(
        person_matches(heading, name) or re.search(rf"(?<!\w){re.escape(name)}(?!\w)", heading, re.I)
        for name in aliases
    ):
        ctx.error(homepage, "homepage_identity_unconfirmed")
        return profile, home_works, pages
    if affiliations and not any(
        normalized(value) in normalized(soup.get_text(" ", strip=True)) for value in affiliations
    ):
        ctx.error(homepage, "homepage_affiliation_unconfirmed")
        return profile, home_works, pages
    home_works = works
    profile.homepage = response.url
    profile.identity_evidence.append(identity_source(home, heading))
    pages.append((home, "scholar", profile.name, ()))
    for url, label, context, quote in official_links(home):
        if urlsplit(url).hostname == "orcid.org" and re.fullmatch(
            r"/\d{4}-\d{4}-\d{4}-[\dX]{4}", urlsplit(url).path
        ):
            profile.academic_ids.setdefault("orcid", url)
        if not TEAM.search(label):
            continue
        if any(team["homepage"] == url for team in profile.teams):
            continue
        if len(profile.teams) >= config.github_account_limit:
            break
        # Affiliation claims require explicit attribution on the named personal page.
        prefix = (
            context[: context.casefold().find(label.casefold())]
            if label.casefold() in context.casefold()
            else ""
        )
        verified = bool(ROLE.search(prefix[-90:]))
        evidence = identity_source(home, context if verified else quote)
        team = {
            "name": label,
            "homepage": url,
            "verification_status": "verified" if verified else "candidate",
            "evidence": evidence,
        }
        profile.teams.append(team)
        if verified:
            snapshot = ctx.snapshot(url, "official research team")
            if snapshot and urlsplit(snapshot[0].url).hostname == urlsplit(url).hostname:
                pages.append((snapshot, "team", label, ()))
                # Static sites often publish their official account list and project directory as data.
                # Read those named sections as text. Never execute the site's JavaScript.
                team_page = BeautifulSoup(snapshot[0].data, "html.parser")
                for script in team_page.find_all("script", src=True):
                    feed = urljoin(snapshot[0].url, script["src"])
                    if (
                        urlsplit(feed).netloc == urlsplit(snapshot[0].url).netloc
                        and urlsplit(feed).path.rsplit("/", 1)[-1] == "data.js"
                    ):
                        structured = ctx.snapshot(feed, "official research team directory", redirects=False)
                        if structured:
                            pages.append((structured, "team", label, ("lab", "repos")))
                        break
    return profile, home_works, pages


def discover_accounts(profile, pages):
    accounts, projects = {}, {}
    for snapshot, relation, owner, sections in pages:
        for url, label, context, quote in official_links(snapshot, sections):
            parts = urlsplit(url)
            platform = SOCIAL.get(parts.hostname)
            segments = parts.path.strip("/").split("/")
            organization = segments[:1] in (["orgs"], ["organizations"])
            account = segments[1] if organization and len(segments) >= 2 else segments[0]
            if not platform or not ACCOUNT.fullmatch(account) or account.casefold() in RESERVED:
                continue
            identity = {
                "platform": platform,
                "account": account,
                "organization": organization or relation == "team",
                "relation": relation,
                "owner": owner,
                "url": url,
                "evidence": identity_source(snapshot, quote),
            }
            key = (platform, account.casefold())
            account_link = len(segments) == 1 or organization and len(segments) == 2
            explicit = bool(
                re.search(r"\b(?:my|personal|profile|account)\b|个人|账号", label + " " + context, re.I)
                or 'rel="me"' in quote
            )
            if relation == "team":
                explicit = bool(sections) or bool(
                    re.search(
                        r"^(?:official\s+)?(?:github|hugging face)(?:\s+(?:org|organization|account))?$|官方(?:组织|账号)",
                        label.strip(),
                        re.I,
                    )
                )
            # A personal site's generic navigation can link to the university's organization.
            if account_link and explicit and (relation == "team" or not organization):
                accounts[key] = {**identity, "verification_status": "verified"}
            elif account_link:
                accounts.setdefault(key, {**identity, "verification_status": "candidate"})
            elif len(segments) == 2 and slug("/".join(segments)):
                # An explicit team project listing establishes a project relationship, not account ownership.
                official_project = relation == "team" and (
                    bool(sections)
                    or re.search(
                        r"\b(?:our (?:project|repository|implementation)|lab project|developed by our lab)\b|本实验室|团队项目",
                        context,
                        re.I,
                    )
                )
                if official_project or re.search(
                    r"\b(?:my project|I (?:develop|maintain))\b|本人开发", context, re.I
                ):
                    projects[(platform, "/".join(segments).casefold())] = (identity, "/".join(segments))
                else:
                    accounts.setdefault(key, {**identity, "verification_status": "candidate"})
    profile.verified_accounts = [
        account for account in accounts.values() if account["verification_status"] == "verified"
    ]
    profile.account_candidates = [
        account for account in accounts.values() if account["verification_status"] == "candidate"
    ]
    return projects


def github_listing(ctx, account, progress, save):
    name = account["account"]
    root = "orgs" if account["organization"] else "users"
    limit = ctx.config.github_repo_limit
    page_size = min(limit, ctx.config.github_repo_page_size)
    state = progress["accounts"].setdefault(
        name.casefold(), {"account": name, "pages": {}, "status": "pending"}
    )
    if state["status"] != "complete":
        for number in range(1, (limit + page_size - 1) // page_size + 1):
            if str(number) in state["pages"]:
                continue
            params = {"per_page": page_size, "type": "public", "sort": "updated"}
            if number > 1:
                params["page"] = number
            reply = ctx.github_api(f"{root}/{name}/repos", params=params)
            if not isinstance(reply, list):
                state.update(
                    status="partial",
                    reason=ctx.web.last_error or "parse_error",
                    retry_at=(ctx.web.github_rate_limit or {}).get("retry_at"),
                )
                if not ctx.web.last_error:
                    ctx.error(f"https://api.github.com/{root}/{name}/repos", "parse_error")
                save()
                break
            state["pages"][str(number)] = items(reply)
            if len(reply) < page_size or number * page_size >= limit:
                state.update(status="complete", reason=None, retry_at=None)
                save()
                break
            save()
    return [row for page in state["pages"].values() for row in page][:limit]


def project_candidates(ctx, direct, progress, save=lambda: None):
    candidates = dict(direct)
    for platform in SOCIAL.values():
        accounts = [a for a in ctx.profile.verified_accounts if a["platform"] == platform][
            : ctx.config.github_account_limit
        ]
        for account in accounts:
            name = account["account"]
            if platform == "github":
                rows = github_listing(ctx, account, progress, save)
                limit = ctx.config.github_repo_limit
            else:
                limit = ctx.config.hf_model_limit
                rows = items(
                    ctx.hf(
                        "api/models",
                        params={"author": name, "limit": limit, "sort": "downloads", "full": "true"},
                    )
                )
            for row in rows[:limit]:
                resource = slug(
                    row.get("full_name") if platform == "github" else row.get("id") or row.get("modelId")
                )
                if (
                    resource
                    and resource.split("/")[0].casefold() == name.casefold()
                    and not row.get("private")
                ):
                    key = platform, resource.casefold()
                    identity, original = candidates.get(key, (account, resource))
                    candidates[key] = ({**identity, "listing": row}, original)
    return candidates


def project_order(rows, rank, depth):
    owners = {}
    for row in sorted(rows, key=rank, reverse=True):
        owner = row[1][1].split("/")[0].casefold()
        owners.setdefault(owner, []).append(row)
    return [group[index] for index in range(depth) for group in owners.values() if index < len(group)]


def github_task(ctx, tasks, key, collect, *, empty=None):
    old = tasks.get(key, {})
    if old.get("status") == "complete":
        for name, value in old["counts"].items():
            ctx.count(name, value)
        ctx.count("github_tasks_resumed")
        return old["result"]
    before = len(ctx.errors)
    cooldown_before = getattr(ctx, "github_cooldown_hits", 0)
    counters = Counter({key: value for key, value in ctx.stats.items() if type(value) is int})
    try:
        result = collect()
    except (OSError, TypeError, ValueError, KeyError) as exc:
        ctx.error("", type(exc).__name__)
        result = empty
    error = (
        ctx.errors[-1]["reason"]
        if len(ctx.errors) > before
        else "source_cooldown"
        if (getattr(ctx, "github_cooldown_hits", 0) > cooldown_before)
        else ""
    )
    if not error and result is not None:
        current = Counter({key: value for key, value in ctx.stats.items() if type(value) is int})
        tasks[key] = {"status": "complete", "result": result, "counts": dict(current - counters)}
    else:
        tasks[key] = {
            "status": "partial",
            "reason": error or "github_resource_unavailable",
            "retry_at": (ctx.web.github_rate_limit or {}).get("retry_at"),
        }
    return result


def opensource(ctx, direct):
    config_keys = {
        name for name in type(ctx.config).model_fields if name.startswith(("github_", "fork_", "issue_"))
    }
    signature = sha256(
        json.dumps(
            [
                ctx.profile.scholar_id,
                ctx.config.model_dump(mode="json", include=config_keys),
                ctx.settings.openai_model,
                ctx.settings.llm_enabled,
                ctx.web.cache_only,
            ],
            sort_keys=True,
        ).encode()
    ).hexdigest()[:20]
    checkpoint = "github_progress:" + signature
    progress = (None if ctx.web.refresh else ctx.web.store.get(checkpoint)) or {"accounts": {}, "repos": {}}

    def save():
        ctx.web.store.put(checkpoint, progress)

    return collect_projects(ctx, direct, progress, save)


def collect_projects(ctx, direct, progress, save):
    candidates = project_candidates(ctx, direct, progress, save)
    ctx.count("resource_candidates", len(candidates))
    ctx.count("verified_accounts", len(ctx.profile.verified_accounts))
    if not candidates:
        ctx.error("", "verified_resource_entries_unavailable")
    results, selected = [], []
    prior_projects = getattr(ctx, "previous_open_source_projects", set())
    for platform, depth in (
        ("github", ctx.config.github_repo_depth),
        ("huggingface", ctx.config.hf_model_depth),
    ):
        rows = [(key, value) for key, value in candidates.items() if key[0] == platform]

        def rank(item):
            listing = item[1][0].get("listing") or {}
            description = listing.get("description") or ""
            technical = bool(
                re.search(
                    r"\b(?:research|model|framework|dataset|benchmark|toolkit|inference|training)\b",
                    description,
                    re.I,
                )
            )
            return (
                item[0] in direct,
                not listing.get("archived", False),
                item[0] in prior_projects,
                technical,
                listing.get("pushed_at") or listing.get("lastModified") or "",
                listing.get("stargazers_count") or listing.get("downloads") or 0,
            )

        # Prefer explicit official project links and bound deep reads per account.
        for key, (identity, resource) in project_order(rows, rank, depth):
            try:
                if platform == "github":
                    tasks = progress["repos"].setdefault(
                        resource.casefold(), {"repo": resource, "tasks": {}}
                    )["tasks"]

                    def inspect():
                        case, original = inspect_project(ctx, platform, identity, resource, key in direct)
                        return [case.model_dump(mode="json"), original] if case else None

                    entry = github_task(ctx, tasks, "detail", inspect)
                    save()
                    case, original = (
                        (ScholarImpactCase.model_validate(entry[0]), entry[1]) if entry else (None, False)
                    )
                else:
                    case, original = inspect_project(ctx, platform, identity, resource, key in direct)
            except (OSError, TypeError, ValueError, KeyError) as error:
                ctx.error(identity["url"], type(error).__name__)
                continue
            if case:
                results.append(case)
                if platform == "github":
                    accounts = ctx.stats.setdefault("github_accounts_sampled", [])
                    owner = resource.split("/")[0].casefold()
                    if owner not in accounts:
                        accounts.append(owner)
                if case.verification_status == "verified" and identity["relation"] == "team":
                    ctx.stats.setdefault("covered_teams", [])
                    if identity["owner"] not in ctx.stats["covered_teams"]:
                        ctx.stats["covered_teams"].append(identity["owner"])
                if case.verification_status == "verified" and original:
                    selected.append((platform, Project(f"{platform}:{resource.casefold()}", resource)))
    ctx.count(
        "verified_projects",
        len({case.source_url for case in results if case.verification_status == "verified"}),
    )
    for platform in SOCIAL.values():
        depth = ctx.config.github_repo_depth if platform == "github" else ctx.config.hf_model_depth
        for mode, project in [item for item in selected if item[0] == platform][:depth]:
            collectors = (
                ((github_forks.collect, ([project.title],)), (github_issues.collect, ([project.title],)))
                if mode == "github"
                else ((hf_derivatives.collect_bases, ([project.title], [project.title.split("/")[-1]])),)
            )
            for collect, args in collectors:
                try:
                    if mode == "github":
                        tasks = progress["repos"][project.title.casefold()]["tasks"]
                        stage = "forks" if collect == github_forks.collect else "issues"
                        rows = github_task(
                            ctx,
                            tasks,
                            stage,
                            lambda: [row.model_dump(mode="json") for row in collect(ctx, project, *args)],
                            empty=[],
                        )
                        save()
                        results.extend(ScholarImpactCase.model_validate(row) for row in rows)
                    else:
                        results.extend(collect(ctx, project, *args))
                except (OSError, TypeError, ValueError, KeyError) as error:
                    ctx.error(
                        "", f"{collect.__module__.rsplit('.', 1)[-1]}:{project.title}:{type(error).__name__}"
                    )
    ctx.stats["github_checkpoint"] = {
        "accounts": [
            {
                **{k: v for k, v in state.items() if k != "pages"},
                "pages_fetched": sorted(int(page) for page in state["pages"]),
            }
            for state in progress["accounts"].values()
        ],
        "repos": [
            {
                "repo": state["repo"],
                "tasks": {
                    name: {k: v for k, v in task.items() if k not in {"result", "counts"}}
                    for name, task in state["tasks"].items()
                },
            }
            for state in progress["repos"].values()
        ],
        "not_sampled": [
            resource
            for (platform, key), (_, resource) in candidates.items()
            if platform == "github" and key not in progress["repos"]
        ],
        "rate_limit": ctx.web.github_rate_limit,
    }
    return results


def inspect_project(ctx, platform, identity, resource, listed):
    owner = resource.split("/")[0]
    team = identity["relation"] == "team"
    summary = identity["evidence"]
    quote = summary["quote"]
    affiliation = ""
    url = f"https://{'github.com' if platform == 'github' else 'huggingface.co'}/{resource}"
    code = None
    if platform == "github":
        snapshot = ctx.github(resource, snapshot=True)
        info = as_dict(json.loads(snapshot[0].data)) if snapshot else {}
        if (
            not info
            or info.get("private")
            or str(info.get("full_name", "")).casefold() != resource.casefold()
        ):
            return None, False
        ctx.count("github_repos_analyzed")
        code = ctx.github(f"{resource}/readme", readme=True)
        if code:
            ctx.count("github_readmes_obtained")
        if listed:
            affiliation = "official_project_link"
        elif team and not info.get("fork") and as_dict(info.get("owner")).get("type") == "Organization":
            affiliation = "verified_lab_organization"
        original = not info.get("fork")
        metrics = {"stars": info.get("stargazers_count"), "forks": info.get("forks_count")}
        details = {
            "owner": owner,
            "updated_at": info.get("pushed_at"),
            "default_branch": info.get("default_branch"),
            "license": as_dict(info.get("license")).get("spdx_id"),
            "is_fork": info.get("fork"),
        }
    else:
        info = as_dict(ctx.hf(f"api/models/{resource}"))
        if (
            not info
            or info.get("private")
            or info.get("gated")
            or str(info.get("id") or info.get("modelId") or "").casefold() != resource.casefold()
        ):
            return None, False
        ctx.count("hf_models_analyzed")
        code = ctx.hf(f"{resource}/raw/main/README.md", card=True)
        meta, _, _ = hf_derivatives.model_card(code.data.decode("utf-8", "replace")) if code else ({}, "", "")
        original = bool(code and not hf_derivatives.base_ids(meta))
        if listed or team:
            affiliation = "official_project_link" if listed else "verified_lab_account"
        metrics = {"downloads": info.get("downloads"), "likes": info.get("likes")}
        details = {
            "owner": owner,
            "updated_at": info.get("lastModified"),
            "base_model": hf_derivatives.base_ids(meta),
            "release_kind": "no_parent_model_declared" if original else "derivative_or_unconfirmed",
        }
    attribution = affiliation and (platform != "github" or original)
    if attribution and listed:
        from .http import Download

        # Read the original official page rather than reconstructing an evidence file.
        path = ctx.web.store.directory / summary["snapshot"]
        raw = path.read_bytes()
        snapshot = (
            Download(raw, summary["url"], summary["snapshot"], summary["sha256"]),
            summary["collected_at"],
        )
    elif attribution and platform == "github":
        match = re.search(r'"full_name"\s*:\s*"' + re.escape(resource) + '"', snapshot[0].data.decode(), re.I)
        quote = match.group() if match else ""
    elif attribution and code:
        snapshot = code, ctx.web.last_fetched_at
        quote = code.data.decode("utf-8", "replace").strip()[:450]
    else:
        snapshot, quote = None, ""
    verified = bool(attribution and snapshot and quote)
    project = Project(f"{platform}:{resource.casefold()}", resource)
    explanation = (
        f"{identity['owner']}通过公开{('仓库' if platform == 'github' else '模型账号')}提供了「{resource}」。"
        if verified
        else "已找到公开资源，现有材料尚不足以确认它由学者本人或团队开发。"
    )
    return ctx.case(
        project,
        "github_project" if platform == "github" else "hf_project",
        url,
        "official_resource_discovery",
        title=resource,
        publisher=owner,
        publisher_type=identity["relation"],
        metrics=metrics,
        impact_type=("LAB_PROJECT" if team else "SCHOLAR_PROJECT") if verified else "UNKNOWN_OWNERSHIP",
        description=info.get("description") or "",
        impact_explanation=explanation,
        evidence=snapshot,
        evidence_text=quote if verified else "",
        evidence_url=snapshot[0].url if verified else None,
        confidence="high" if verified else "low",
        verification_status="verified" if verified else "candidate",
        details={
            **details,
            "ownership_basis": affiliation,
            "identity_evidence": summary,
            "resource_snapshot": code.file if code else None,
        },
    ), original


def statistics(cases, modules):
    confirmed = {
        name: [
            c
            for c in cases
            if c.category == name
            and c.verification_status == "verified"
            and (
                name != "industry"
                or c.details.get("source_relation", "third_party") == "third_party"
                or c.details.get("application_evidence_basis") == "company_disclosure"
            )
        ]
        for name in MODULES
    }
    coverage = {name: modules.get(name, {}).get("statistics", {}) for name in MODULES}

    def count(module, kinds, proof_of_coverage, *, source=None):
        rows = {
            canonical_url(c.source_url)
            for c in confirmed[module]
            if c.impact_type in kinds
            and (not source or c.source_type in source)
            and not c.details.get("first_party_account")
        }
        if rows:
            return len(rows)
        status = modules.get(module, {}).get("status")
        return 0 if status == "complete" and coverage[module].get(proof_of_coverage) else None

    academic = coverage["academic"]
    academic_cases = confirmed["academic"]
    important = Counter(c.impact_type for c in academic_cases)
    has_citations = academic.get("citing_edges", academic.get("citation_relations"))
    industry_candidates = {
        canonical_url(c.source_url)
        for c in cases
        if c.category == "industry" and c.verification_status == "candidate"
    }
    return {
        "scholar_open_source_projects": count("open_source", {"SCHOLAR_PROJECT"}, "resource_candidates"),
        "team_open_source_projects": count("open_source", {"LAB_PROJECT"}, "resource_candidates"),
        "third_party_repository_copies": count(
            "open_source", {"DIRECT_FORK"}, "github_repos_analyzed", source={"github_fork"}
        ),
        "third_party_code_extensions": count(
            "open_source",
            {"PROJECT_EXTENSION"},
            "github_repos_analyzed",
            source={"github_fork", "github_issue"},
        ),
        "third_party_model_derivatives": count(
            "open_source", {"MODEL_DERIVATIVE"}, "hf_models_analyzed", source={"huggingface_model"}
        ),
        "third_party_actual_use": count(
            "open_source", {"THIRD_PARTY_ADOPTION"}, "github_repos_analyzed", source={"github_issue"}
        ),
        "citing_edges": has_citations,
        "unique_citing_works": academic.get("unique_citing_works"),
        "works_with_citation_data": academic.get(
            "works_with_citation_data", academic.get("works_with_citations")
        ),
        "distinct_citing_authors": academic.get("distinct_citing_authors"),
        "distinct_citing_teams": academic.get("distinct_citing_teams"),
        "distinct_affiliations": academic.get("distinct_affiliations"),
        "important_citing_authors": important["RECURRING_AUTHOR"]
        if has_citations or academic_cases
        else None,
        "important_citing_teams": important["RECURRING_TEAM"] if has_citations or academic_cases else None,
        "retained_citing_affiliations": important["CITING_INSTITUTION"]
        if has_citations or academic_cases
        else None,
        "confirmed_third_party_integrations": count(
            "industry", {"PRODUCT_INTEGRATION", "TECHNICAL_COMMUNITY_INTEGRATION"}, "pages_classified"
        ),
        "confirmed_industrial_applications": count("industry", {"INDUSTRIAL_ADOPTION"}, "pages_classified"),
        "confirmed_production_deployments": count("industry", {"PRODUCTION_DEPLOYMENT"}, "pages_classified"),
        "industry_candidate_leads": len(industry_candidates)
        if coverage["industry"].get("pages_examined")
        else None,
    }


def snapshot_valid(case, directory):
    if not (case.evidence_snapshot and case.evidence_sha256 and case.evidence_text):
        return False
    path = (directory / case.evidence_snapshot).resolve()
    try:
        return (
            path.is_relative_to(directory) and sha256(path.read_bytes()).hexdigest() == case.evidence_sha256
        )
    except OSError:
        return False


def case_key(case):
    if case.category == "academic" and case.details.get("identity_key"):
        return case.target_scholar_id, case.details["identity_key"]
    return case.case_id


def merge_cases(previous, observed, directory, at, *, complete=False):
    prior = {case_key(case): case for case in previous}
    merged = {} if complete else dict(prior)
    retained = set(merged)
    confidence = {"low": 0, "medium": 1, "high": 2}
    if merged:
        first_party = {
            canonical_url(case.source_url): case
            for case in observed
            if case.category == "industry"
            and case.details.get("source_relation") == "first_party"
            and snapshot_valid(case, directory)
        }
        for key, old in prior.items():
            review = first_party.get(canonical_url(old.source_url))
            if (
                old.category == "industry"
                and old.verification_status == "verified"
                and review
                and old.details.get("application_evidence_basis") != "company_disclosure"
            ):
                merged[key] = old.model_copy(
                    update={
                        "verification_status": "rejected",
                        "last_seen_at": at,
                        "impact_explanation": "已确认该来源由项目或团队第一方发布，此前的外部影响判断已排除。",
                        "details": {
                            **old.details,
                            "source_relation": "first_party",
                            "relation_reason": review.details.get("relation_reason"),
                            "verification_change": {
                                "previous_status": "verified",
                                "observed_at": at,
                                "review_snapshot": review.evidence_snapshot,
                                "review_sha256": review.evidence_sha256,
                            },
                        },
                    }
                )
    for case in observed:
        key = case_key(case)
        in_batch = key in merged and key not in retained
        old = merged.get(key) or prior.get(key)
        current_proof = snapshot_valid(case, directory)
        if case.verification_status == "verified" and not current_proof:
            raise ValueError("new verified record has an invalid evidence snapshot")
        first_seen = (old.first_seen_at or old.collected_at) if old else case.collected_at
        last_confirmed = (
            old.last_confirmed_at or old.collected_at
            if old and old.verification_status == "verified"
            else old.last_confirmed_at
            if old
            else None
        )
        update = {
            "first_seen_at": first_seen,
            "last_seen_at": at,
            "last_confirmed_at": at if case.verification_status == "verified" else last_confirmed,
        }
        best = case
        if old:
            update["case_id"] = old.case_id
            old_proof = snapshot_valid(old, directory)
            evidence_changed = (
                current_proof
                and case.evidence_sha256 != old.evidence_sha256
                and case.collected_at >= old.collected_at
            )
            explicit_reversal = (
                case.verification_status == "rejected"
                and evidence_changed
                and case.details.get("explicit_counterevidence") is True
            )
            if explicit_reversal and old.verification_status == "verified":
                update["details"] = {
                    **case.details,
                    "verification_change": {
                        "previous_status": old.verification_status,
                        "previous_snapshot": old.evidence_snapshot,
                        "previous_sha256": old.evidence_sha256,
                        "observed_at": at,
                    },
                }
            elif (
                (not complete or in_batch)
                and old_proof
                and (
                    not current_proof
                    or (old.verification_status == "verified" and case.verification_status != "verified")
                    or (case.collected_at, confidence[case.confidence])
                    < (old.collected_at, confidence[old.confidence])
                )
            ):
                best = old
            update["related_work_ids"] = sorted(set(old.related_work_ids + case.related_work_ids))
            update["related_project_ids"] = sorted(set(old.related_project_ids + case.related_project_ids))
        merged[key] = ScholarImpactCase.model_validate({**best.model_dump(mode="json"), **update})
        if best is case:
            retained.discard(key)
    return list(merged.values()), bool(retained)


def module_result(
    previous, status, statistics, errors, at, run_id, retained, updated, http_requests, model_requests, model
):
    last_success = previous.get(
        "last_success_at",
        previous.get("generated_at") if previous.get("status") in {"complete", "partial"} else None,
    )
    return {
        "status": status,
        "last_attempt_at": at,
        "last_success_at": at if updated else last_success,
        "last_success_run": run_id
        if updated
        else previous.get("last_success_run", run_id if last_success else None),
        "using_previous_snapshot": retained,
        "generated_at": at if updated else last_success,
        "statistics": previous.get("statistics", {})
        if status in {"failed", "skipped"} or (retained and not updated)
        else statistics,
        "attempt_statistics": statistics,
        "errors": errors,
        "http_requests": http_requests,
        "model_requests": model_requests,
        "model": model if model_requests else None,
    }


def execution_metrics(store, event_cursor):
    rows = store.db.execute(
        """SELECT kind, json_extract(payload,'$.result') AS result, count(*)
        FROM events WHERE run=? AND id>? AND kind IN ('http','model_cache','reused_response') GROUP BY kind,result""",
        (store.run, event_cursor),
    )
    counts = {(kind, result): count for kind, result, count in rows}
    return {
        "http_cache_hits": counts.get(("http", "cache_hit"), 0),
        "model_cache_hits": counts.get(("model_cache", None), 0) + counts.get(("reused_response", None), 0),
        "rate_limits": counts.get(("http", "http_429"), 0),
    }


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
    from .scholar_community import academic, industry

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise ValueError("运行编号仅允许字母、数字、下划线及连字符")
    folder = output_dir / run_id
    if not folder.is_dir():
        raise ValueError("找不到调研产物目录")
    source, store = Store(data_dir, run_id), Store(data_dir, "scholar-impact/" + run_id)
    web = None
    try:
        manifest = load(folder / "manifest.json", None) or source.get("manifest") or {}
        raw = manifest.get("scope") or {}
        archived = load(folder / "scholar.json", None) or source.get("scholar") or {}
        if not raw.get("scholar") and not archived.get("scholar"):
            raise ValueError("运行缺少学者身份配置")
        scope = Scope.model_validate(
            {
                "scholar": archived.get("scholar"),
                "scholar_zh": archived.get("scholar_zh", ""),
                "institution": archived.get("institution", ""),
                "institution_zh": "",
                "homepage": archived.get("url"),
                **raw,
            }
        )
        config = ScholarImpactConfig.model_validate(
            load(config_path, {}) if config_path else scope.scholar_impact or {}
        )
        settings = Settings()
        web = Web(
            store,
            config.http_budget,
            cache_only=cache_only,
            refresh=refresh,
            url_guard=guard_public_request,
            verify=ssl.create_default_context(),
        )
        ctx = ScholarCollector(
            web, Model(settings, store, 0 if cache_only else config.llm_budget), settings, config
        )
        path = folder / "ecosystem_impact.json"
        # The representative-work command uses this same lease for the shared JSON file.
        with store.lease("ecosystem-impact:" + run_id, ttl=45, renew=True, wait=False) as acquired:
            if not acquired:
                raise ValueError("该运行正在采集影响力，请等待当前进程结束")
            event_cursor = store.db.execute(
                "SELECT coalesce(max(id),0) FROM events WHERE run=?", (store.run,)
            ).fetchone()[0]
            archive = load(
                path, {"schema_version": 1, "run_id": run_id, "statistics": {}, "modules": {}, "cases": []}
            )
            old = archive.get("scholar_impact") or {}
            profile, home_works, pages = profile_for(ctx, scope, archived, config)
            direct = discover_accounts(profile, pages)
            active = (only,) if only else MODULES
            if old.get("profile", {}).get("scholar_id") != profile.scholar_id:
                old = {}
            elif ctx.errors:
                previous_profile = ScholarProfile.model_validate(old["profile"])
                profile.verified_accounts = list(
                    {
                        (row["platform"], row["account"].casefold()): row
                        for row in previous_profile.verified_accounts + profile.verified_accounts
                    }.values()
                )
                profile.teams = list(
                    {
                        (row["homepage"], row["verification_status"]): row
                        for row in previous_profile.teams + profile.teams
                    }.values()
                )
                profile.academic_ids = previous_profile.academic_ids | profile.academic_ids
                profile.identity_evidence = profile.identity_evidence or previous_profile.identity_evidence
            elif only and only != "academic":
                previous_profile = old["profile"]
                profile.academic_ids = {**previous_profile.get("academic_ids", {}), **profile.academic_ids}
                profile.identity_evidence.extend(
                    record
                    for record in previous_profile.get("identity_evidence", [])
                    if record.get("kind") == "openalex_author_disambiguation"
                )
            modules = dict(old.get("modules", {}))
            ctx.previous_academic_works = (
                modules.get("academic", {}).get("statistics", {}).get("analyzed_works", [])
            )
            cases = [ScholarImpactCase.model_validate(row) for row in old.get("cases", [])]
            ctx.previous_open_source_projects = {
                ("github" if case.source_type == "github_project" else "huggingface", case.title.casefold())
                for case in cases
                if case.source_type in {"github_project", "hf_project"}
            }
            identity_errors = list(ctx.errors)
            tasks = {
                "open_source": lambda: opensource(ctx, direct),
                "academic": lambda: academic(ctx, source, folder, scope, home_works),
                "industry": lambda: industry(ctx, cases),
            }
            for name in active:
                ctx.errors, ctx.stats = [], {}
                start_http, start_model = web.calls, ctx.model.calls
                previous = [case for case in cases if case.category == name]
                at = timestamp()
                retained = bool(previous or modules.get(name, {}).get("last_success_at"))
                updated = False
                try:
                    observed = tasks[name]()
                    status = (
                        "skipped"
                        if ctx.stats.pop("skipped", False)
                        else "partial"
                        if ctx.errors
                        else "complete"
                    )
                    if status != "skipped":
                        if any(
                            case.category != name or case.target_scholar_id != profile.scholar_id
                            for case in observed
                        ):
                            raise ValueError("module returned an unrelated record")
                        merged, retained = merge_cases(
                            previous, observed, store.directory.resolve(), at, complete=status == "complete"
                        )
                        cases = [case for case in cases if case.category != name] + merged
                        updated = status == "complete" or any(
                            snapshot_valid(case, store.directory.resolve()) for case in observed
                        )
                except Exception as error:
                    ctx.error("", type(error).__name__)
                    status = "failed"
                modules[name] = module_result(
                    modules.get(name, {}),
                    status,
                    ctx.stats,
                    ctx.errors,
                    at,
                    run_id,
                    retained,
                    updated,
                    web.calls - start_http,
                    ctx.model.calls - start_model,
                    settings.openai_model,
                )
            archive["scholar_impact"] = {
                "schema_version": 1,
                "generated_at": timestamp(),
                "profile": profile.model_dump(),
                "config": config.model_dump(),
                "coverage": {
                    **modules.get("academic", {}).get("statistics", {}),
                    **modules.get("open_source", {}).get("statistics", {}),
                    **modules.get("industry", {}).get("statistics", {}),
                    "verified_accounts": len(profile.verified_accounts),
                    "identity_errors": identity_errors,
                    "module_errors": {name: row["errors"] for name, row in modules.items()},
                },
                "execution": {
                    "modules": list(active),
                    "cache_only": cache_only,
                    "http_requests": web.calls,
                    "model_requests": ctx.model.calls,
                    **execution_metrics(store, event_cursor),
                    "failed_modules": sum(modules[name]["status"] == "failed" for name in active),
                    "error_counts": dict(
                        Counter(row["reason"] for name in active for row in modules[name]["errors"])
                    ),
                },
                "statistics": statistics(cases, modules),
                "modules": modules,
                "cases": [
                    case.model_dump(
                        mode="json",
                        exclude={
                            field
                            for field in ("first_seen_at", "last_seen_at", "last_confirmed_at")
                            if getattr(case, field) is None
                        },
                    )
                    for case in cases
                ],
            }
            write(path, archive)
            return archive["scholar_impact"]
    finally:
        if web:
            web.client.close()
        source.close()
        store.close()


app = typer.Typer(add_completion=False)


@app.command()
def main(
    run_id: str,
    only: Annotated[Literal["open_source", "academic", "industry"] | None, typer.Option()] = None,
    refresh: bool = False,
    cache_only: bool = False,
    config: Path | None = None,
    data_dir: Path = Path("data"),
    output_dir: Path = Path("outputs"),
):
    if refresh and cache_only:
        raise typer.BadParameter("--refresh 不能与 --cache-only 组合")
    if config and not config.is_file():
        raise typer.BadParameter("找不到配置文件")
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
    typer.echo(json.dumps(result["statistics"], ensure_ascii=False))


if __name__ == "__main__":
    app()
