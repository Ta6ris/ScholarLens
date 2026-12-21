from __future__ import annotations


from .scholarly import affiliations_match


def institutions(record: dict) -> list[str]:
    candidates = record.get("last_known_institutions") or []
    if not candidates:
        candidates = [row.get("institution") or {} for row in (record.get("affiliations") or [])[-4:]]
    return list(dict.fromkeys(row["display_name"] for row in candidates if row.get("display_name")))


def overlapping(first: list[str], second: list[str]) -> bool:
    return any(affiliations_match(left, right) for left in first for right in second)
