"""Archive platform claims separately from bibliographic evidence."""

import math
import re
from .models import normalized

# Entry points only. Require the repository/card to identify the paper.
PROJECTS = {
    "2410.06885": ("SWivid/F5-TTS", "F5-TTS"),
    "2401.14818": ("OpenDFM/ChemDFM", "ChemDFM"),
    "2308.13149": ("OpenDFM/SciEval", "SciEval"),
    "2106.01093": ("rhythmcao/text2sql-lgesql", "LGESQL"),
    "2505.13032": ("OpenBMB/MMAR", "MMAR"),
    "2412.15649": ("X-LANCE/SLAM-LLM", "SLAM-Omni"),
    "2407.10956": ("xlang-ai/Spider2-V", "Spider2-V"),
    "2205.11029": ("X-LANCE/META-GUI", "META-GUI"),
}


def anchor(paper, text):
    for identifier in (paper.doi, paper.arxiv_id):
        if identifier and identifier.lower() in text.lower():
            return identifier
    if len(paper.title) > 25 and normalized(paper.title) in normalized(text):
        return paper.title
    return ""


def investigate(web, paper, *, github=True, huggingface=True):
    repo, name = PROJECTS.get(paper.arxiv_id, ("", paper.title.split(":")[0]))
    repos = re.findall(r"github\.com/([\w.-]+/[\w.-]+)", paper.abstract)
    if repo:
        repos.append(repo)
    if github and not repos and 3 <= len(name) <= 35:
        found = (
            web.json(
                "https://api.github.com/search/repositories",
                "GitHub",
                params={"q": name + " in:name", "per_page": 2},
            )
            or {}
        )
        repos.extend(item["full_name"] for item in found.get("items", []))
    records = []
    for slug in dict.fromkeys(item.rstrip(".") for item in repos if github):
        base = "https://api.github.com/repos/" + slug
        info = web.json(base, "GitHub") or {}
        if not info.get("html_url"):
            continue
        readme = web.get(base + "/readme", "GitHub", headers={"Accept": "application/vnd.github.raw+json"})
        text = readme.data.decode("utf8", "replace") if readme else ""
        match = anchor(paper, text)
        if not match and slug not in paper.abstract:
            continue
        records.append(
            dict(
                platform="GitHub",
                name=slug,
                url=info["html_url"],
                at=web.last_fetched_at,
                basis=match or "论文摘要链接",
                stars=info["stargazers_count"],
                forks=info["forks_count"],
                updated=info.get("pushed_at"),
                source=base + "/readme",
            )
        )
    if huggingface and 3 <= len(name) <= 45:
        for kind in ("models", "datasets", "spaces"):
            url = "https://huggingface.co/api/" + kind
            items = web.json(url, "Hugging Face", params={"search": name, "limit": 20, "full": "true"}) or []
            for item in items if isinstance(items, list) else []:
                tags = item.get("tags") or []
                proof = anchor(paper, " ".join(tags))
                if not proof:
                    continue
                prefix = "" if kind == "models" else kind + "/"
                records.append(
                    dict(
                        platform=kind,
                        name=item["id"],
                        at=web.last_fetched_at,
                        url="https://huggingface.co/" + prefix + item["id"],
                        basis=proof,
                        downloads=item.get("downloads"),
                        likes=item.get("likes"),
                        source=url + "/" + item["id"],
                    )
                )
    return records


def resource_signal(records):
    values = []
    for row in records:
        for field, scale in (("stars", 10000), ("downloads", 100000)):
            if row.get(field) is not None:
                values.append(min(1, math.log1p(row[field]) / math.log1p(scale)))
    return max(values, default=None)
