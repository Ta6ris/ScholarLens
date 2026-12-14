from __future__ import annotations

import hashlib
import json
import time
from importlib.resources import files

import httpx

from .models import Settings
from .store import Store


class Model:
    def __init__(self, settings: Settings, store: Store, budget: int, transport=None):
        self.settings, self.store, self.budget, self.transport = settings, store, budget, transport
        self.calls = 0
        self.last_request = 0.0
        self.blocked = False

    def ask(self, name: str, payload: dict) -> dict | None:
        if not self.settings.llm_enabled or self.calls >= self.budget or self.blocked:
            return None
        prompt = files("citationscope.prompts").joinpath(name + ".md").read_text(encoding="utf-8")
        self.calls += 1
        record = {"prompt": name, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                  "model": self.settings.openai_model, "call": self.calls}
        attempt = {"model": self.settings.openai_model, "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]}
        endpoint = str(self.settings.openai_base_url).rstrip("/") + "/chat/completions"
        key = self.settings.openai_api_key.get_secret_value()
        if self.settings.openai_requests_per_minute:
            interval = 61 / self.settings.openai_requests_per_minute
            delay = interval - (time.monotonic() - self.last_request)
            if delay > 0:
                time.sleep(delay)
        self.last_request = time.monotonic()
        try:
            with httpx.Client(timeout=35, transport=self.transport) as client:
                response = client.post(endpoint, json=attempt, headers={"Authorization": f"Bearer {key}"})
                response.raise_for_status()
            reply = response.json()
            content = reply["choices"][0]["message"]["content"].strip()
            self.store.event("llm_raw", {**record, "content": content[:16000]})
            if content.startswith("```"):
                content = content.split("\n", 1)[-1].rsplit("```", 1)[0]
            output = json.loads(content)
            if not isinstance(output, dict):
                raise ValueError("not an object")
            self.store.event("llm", {**record, "result": "parsed", "usage": reply.get("usage") or {},
                                     "input": payload, "output": output})
            return output
        except (httpx.HTTPError, ValueError, KeyError, AttributeError, TypeError, IndexError) as error:
            status = error.response.status_code if isinstance(error, httpx.HTTPStatusError) else None
            self.blocked = status in {401, 402, 403, 404} or isinstance(error, (httpx.ConnectError, httpx.ConnectTimeout))
            self.store.event("llm", {**record, "result": type(error).__name__, "status": status})
            return None
