"""Rebuild complete pairs from local cached responses without network access."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
from .paired import run
from .models import Settings
from .analysis import POSITIVE


class Uncached(Exception):
    pass


def summarize(name):
    folder = Path("outputs")/name
    data = json.loads((folder/"evidence.json").read_text(encoding="utf8"))
    details, skipped = [], []
    with patch("httpx.Client.post",side_effect=Uncached), patch("citationscope.paired.Settings",return_value=Settings(openai_model="qwen4-max")):
        for row in data:
            if not row["excerpts"]:
                continue
            try:
                group = run(name, records=[row])
            except Uncached:
                skipped.append(row["evidence_id"])
                continue
            details.extend(group["details"])
    if not details:
        raise ValueError("No complete pairs")
    group.update(details=details, skipped=skipped, note=f"qwen4-max · 仅计五组均有缓存的 {len(details)} 条，另有 {len(skipped)} 条未完成。缺失可能导致样本偏差。合格输出不等于准确率。")
    for i,item in enumerate(group["rows"]):
        cells=[d["cells"][i] for d in details]
        item[1:]=[len(cells),sum(map(bool,cells)),sum(any(f["label"] in POSITIVE for f in c) for c in cells)]
    (folder/"paired.json").write_text(json.dumps(group,ensure_ascii=False,indent=2),encoding="utf8")
    print(group["rows"])


if __name__=="__main__":
    summarize(sys.argv[1])
