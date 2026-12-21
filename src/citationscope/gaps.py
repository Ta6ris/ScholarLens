"""Evidence shared only within one citing-target pair."""

import re


def version(target, reference):
    if not reference:
        return {}
    text = reference.text.casefold()
    exact = next(
        (
            v
            for v in (target.arxiv_id, target.doi)
            if v and re.search(r"(?<![\w.])" + re.escape(v.casefold()) + r"(?:v\d+)?(?![\w/-]|\.\w)", text)
        ),
        "",
    )
    return dict(
        identifier=exact,
        same_version_family=bool(exact),
        reference=reference.text[:1200],
        reference_year=reference.year_key,
        publication_year=target.year,
        page=reference.page,
    )


def plan(spans, binding, feedback=""):
    actions = []
    if binding.get("identifier") and str(binding["publication_year"]) != binding["reference_year"]:
        actions.append("核对同一标识的预印本与出版年份")
    if any(s.marker_grouped for s in spans):
        actions.append("区分各引用所修饰的动作，联合归属不作单篇正向结论")
    if feedback or any(len(s.quote) < 100 for s in spans):
        actions.append("补读方法和实验章节，核对施事与受事")
    return actions or ["核对原句、段落与目标贡献"]


def packet(edge, reference, spans, feedback=""):
    binding = version(edge.target, reference)
    return {"binding": binding, "actions": plan(spans, binding, feedback)}
