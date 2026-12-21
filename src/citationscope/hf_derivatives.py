"""Find model derivatives with explicit model-card lineage."""

import re

import yaml

from .ecosystem import PROJECTS
from .impact_common import as_dict, items, slug

RELATIONS = {
    "finetune": "FINETUNE",
    "quantized": "QUANTIZATION",
    "quantization": "QUANTIZATION",
    "adapter": "ADAPTER",
    "merge": "MODEL_MERGE",
    "port": "PORT",
    "language_adaptation": "LANGUAGE_ADAPTATION",
}
TYPES = {
    "QUANTIZATION": r"quantiz\w+|\bquants\b|量化",
    "ADAPTER": r"\b(?:LoRA|adapter)\b",
    "MODEL_MERGE": r"\bmerg(?:e|ed|ging)\b",
    "PORT": r"\b(?:port(?:ed)?|converted|MLX)\b",
    "LANGUAGE_ADAPTATION": r"\b(?:language adaptation|(?:finetuned|fine.tuned) to speak)\b|адаптированная для синтеза|语音适配",
    "FINETUNE": r"\bfine[- ]?tun\w+\b",
}
LINEAGE = re.compile(
    r"\b(?:based on|base model|fine[- ]?tuned (?:from|on)|port of|converted from|"
    r"quantiz\w+ (?:version of|from|of)|merged (?:with|from)|adapter for|"
    r"for the .{0,30} framework)\b",
    re.I,
)


def model_card(text):
    match = re.match(r"\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match or len(match[1]) > 18000:
        return {}, "", text
    try:
        meta = as_dict(yaml.safe_load(match[1]))
    except yaml.YAMLError:
        meta = {}
    return meta, match[1], text[match.end() :]


def base_ids(meta):
    value = meta.get("base_model")
    return [model.casefold() for model in (value if isinstance(value, list) else [value]) if slug(model)]


def collect(ctx, paper, assets, names, legacy_derivatives):
    bases = [
        asset["name"]
        for asset in assets
        if asset["platform"] == "models"
        and slug(asset.get("name"))
        and asset["name"].casefold() not in legacy_derivatives
    ]
    mapped_owner = PROJECTS.get(paper.arxiv_id, ("", ""))[0].split("/")[0].casefold()
    with_counts = {a["name"] for a in assets if a.get("downloads")}
    bases = sorted(
        set(bases),
        key=lambda name: (
            name.split("/")[0].casefold() != mapped_owner,
            name not in with_counts,
            name.casefold(),
        ),
    )
    return collect_bases(ctx, paper, bases[: ctx.config.hf_base_models], names)


def collect_bases(ctx, target, bases, names):
    result = []
    cards = {}

    def fetch_card(model):
        if model not in cards:
            page = ctx.hf(f"{model}/raw/main/README.md", card=True)
            cards[model] = (page, ctx.web.last_fetched_at) if page else None
        return cards[model]

    for base in bases:
        snapshot = fetch_card(base)
        meta, _, _ = model_card(snapshot[0].data.decode("utf8", "replace")) if snapshot else ({}, "", "")
        if set(base_ids(meta)) - {base.casefold()}:
            continue
        derived = {}
        aliases = [name for name in names[:3] if 3 <= len(name) <= 60]
        queries = dict.fromkeys([base, base.split("/")[-1], *aliases])
        params = {
            "sort": "downloads",
            "direction": -1,
            "limit": ctx.config.hf_search,
            "cardData": "true",
            "full": "true",
        }
        for query in [{"filter": f"base_model:{base}"}, *({"search": term} for term in queries)]:
            for item in items(ctx.hf("api/models", params={**params, **query}))[: ctx.config.hf_search]:
                name = slug(item.get("id") or item.get("modelId"))
                if name and not item.get("private") and name.casefold() != base.casefold():
                    entry = derived.setdefault(name.casefold(), (name, item, set()))
                    entry[2].add("base_model_filter" if "filter" in query else query["search"])
        ctx.count("hf_candidates", len(derived))
        ordered = sorted(
            derived.values(),
            key=lambda x: (
                base.casefold() in base_ids(as_dict(x[1].get("cardData"))),
                "base_model_filter" in x[2],
                x[1].get("downloads") or 0,
            ),
            reverse=True,
        )
        for name, item, methods in ordered[: ctx.config.hf_cards]:
            result.append(inspect(ctx, target, base, name, item, methods, fetch_card(name)))
    return result


def inspect(ctx, paper, base, name, item, methods, snapshot):
    text = snapshot[0].data.decode("utf8", "replace") if snapshot else ""
    meta, frontmatter, markdown = model_card(text)
    precise = base.casefold() in base_ids(meta)
    pattern = re.compile(
        r"(?:^|https://huggingface\.co/|(?<=[\s\x60(]))" + re.escape(base) + r"(?![\w./-])", re.I
    )
    quote = next(
        (
            line.strip()
            for line in frontmatter.splitlines()
            if precise and pattern.search(line) and re.search(r"^\s*(?:base_model:|-)", line)
        ),
        "",
    )
    exact = bool(quote)
    if precise and not quote:
        quote = frontmatter.strip()
        exact = True
    if not quote and not base_ids(meta):
        quote = next(
            (
                line.strip()
                for line in markdown.splitlines()
                if LINEAGE.search(line)
                and pattern.search(line)
                and len(line) <= 800
                and not re.search(r"\b(?:not|unrelated|example only)\b", line, re.I)
            ),
            "",
        )
    relation_value = str(meta.get("base_model_relation") or "").casefold()
    category = RELATIONS.get(relation_value)
    type_quote = next(
        (
            line.strip()
            for line in frontmatter.splitlines()
            if category and line.startswith("base_model_relation:")
        ),
        "",
    )
    if not category and quote:
        base_name = base.split("/")[-1]
        text_lines = [
            line.strip()
            for line in markdown.splitlines()
            if 8 <= len(line.strip()) <= 800
            and (
                pattern.search(line)
                or exact
                and re.search(r"(?<![\w-])" + re.escape(base_name) + r"(?![\w-])", line, re.I)
            )
        ]
        exact_metadata = [
            line.strip()
            for line in frontmatter.splitlines()
            if exact
            and re.fullmatch(r"(?:quantized_by:\s*\S+|-\s*(?:lora|fine-tuned|quantized))", line.strip(), re.I)
        ]
        for key, expression in TYPES.items():
            type_quote = next(
                (
                    line
                    for line in [quote, *text_lines, *exact_metadata]
                    if re.search(expression, line, re.I)
                    and not re.search(r"\b(?:not|hypothetical)\b", line, re.I)
                ),
                "",
            )
            if type_quote:
                category = key
                break
    category = category if quote else None
    url = f"https://huggingface.co/{name}"
    publisher = name.split("/")[0]
    original = base.split("/")[0]
    if publisher.casefold() != original.casefold():
        publisher_relation = "third_party"
    else:
        publisher_relation = "unknown"
        for account_type, relation in (
            ("organizations", "original_organization"),
            ("users", "original_author"),
        ):
            account = as_dict(ctx.hf(f"api/{account_type}/{original}/overview"))
            if str(account.get("name", account.get("username", ""))).casefold() == original.casefold():
                publisher_relation = relation
                break
    details = dict(
        base_model=base,
        derived_model=name,
        publisher_relation=publisher_relation,
        base_model_match="exact" if exact else "readme" if quote else "unconfirmed",
        base_model_relation=relation_value or None,
        derivation_evidence=type_quote or None,
        datasets=string_values(meta.get("datasets")),
        language=string_values(meta.get("language")),
        task=item.get("pipeline_tag") or str(meta.get("pipeline_tag") or ""),
        updated_at=item.get("lastModified"),
        discovery_queries=sorted(methods),
    )
    return ctx.case(
        paper,
        "huggingface_model",
        url,
        "huggingface_model_search",
        title=name,
        publisher=publisher,
        publisher_type="huggingface_account",
        impact_type=category or "MODEL_DERIVATIVE",
        evidence=snapshot,
        evidence_url=snapshot[0].url if snapshot else None,
        evidence_text=quote,
        description="模型卡声明了基础模型关系" if quote else "搜索结果待核查基础模型关系",
        confidence="high" if exact else "medium" if quote else "low",
        verification_status="verified" if quote else "candidate",
        details=details,
        metrics={"downloads": item.get("downloads"), "likes": item.get("likes")},
    )


def string_values(value):
    return [item for item in (value if isinstance(value, list) else [value]) if isinstance(item, str)]
