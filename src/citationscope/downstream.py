"""Check public third-party documentation. Never invoke a hosted model."""
import json
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup

from .http import Web
from .store import Store


def collect(run):
    source = Store(Path("data"), run)
    web = Web(Store(Path("data"), "downstream-" + run), 50)
    results = []
    for row in source.get("representative_ranking"):
        assets = row.get("resources", [])
        owners = {a["name"].split("/")[0].lower() for a in assets if a["platform"] == "GitHub"}
        if "swivid" in owners:
            url = "https://fal.ai/models/fal-ai/f5-tts/api"
            page = web.get(url, "fal")
            if page:
                text = " ".join(BeautifulSoup(page.data, "html.parser").stripped_strings)
                if "fal-ai/f5-tts" in text and "F5-TTS" in text and "fal.subscribe" in text:
                    results.append(dict(type="公开托管 API · 未核实客户使用", name="fal", target=row["paper"]["title"],
                                        quote='fal.subscribe("fal-ai/f5-tts"' if 'fal.subscribe("fal-ai/f5-tts"' in text else 'fal-ai/f5-tts',
                                        url=url, at=web.last_fetched_at, sha256=page.sha256))
        for a in assets:
            if a["platform"] != "models" or a["name"].split("/")[0].lower() in owners:
                continue
            url = a["url"] + "/raw/main/README.md"
            page = web.get(url, "Hugging Face")
            if not page:
                continue
            text = page.data.decode("utf8","replace")
            text = re.sub(r"(?m)^base_model:\s*\n- ", "base_model: ", text)
            lines = [line.strip() for line in text.splitlines() if 10 < len(line.strip()) < 550
                     and re.search(r"F5[-_ ]?TTS|ChemDFM|SLAM-Omni", line, re.I)]
            for kind, pattern in [("微调声明", r"model fine[- ]?tuned|fine[- ]?tuned (on|to|for|version)"), ("移植声明", r"port of|implementation of|converted from|for the .*MLX.*framework"),
                                  ("基础模型声明", r"^base_model:\s*\S+")]:
                line = next((line for line in lines if re.search(pattern,line,re.I)), "")
                if text.startswith("Quantization made by ") and "ChemDFM" in a["name"]:
                    kind, line = "量化声明", text.splitlines()[0]
                if line:
                    results.append(dict(type=kind, name=a["name"], url=url, target=row["paper"]["title"],
                                        quote=line, at=web.last_fetched_at, sha256=page.sha256))
                    break
    (Path("outputs") / run / "adoption.json").write_text(json.dumps(results, ensure_ascii=False, indent=2),encoding="utf8")


if __name__ == "__main__":
    collect(sys.argv[1])
