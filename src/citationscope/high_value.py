from __future__ import annotations

import hashlib

from .models import Kind

POSITIVE = {Kind.PRAISE, Kind.ADOPTION, Kind.EXTENSION}


def linked_profiles(profiles: dict) -> list[dict]:
    rows = []
    for key, field in (("people", "person_id"), ("teams", "team_id")):
        for profile in profiles.get(key, []):
            seed = f"{profile['evidence_id']}\n{profile[field]}"
            identifier = "I-" + hashlib.sha256(seed.encode()).hexdigest()[:12]
            rows.append({**profile, "identity_evidence_id": identifier})
    return rows
