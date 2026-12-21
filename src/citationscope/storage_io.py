"""Read-only replay of archived decisions; never infer a missing finding from prose."""

import json


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)
