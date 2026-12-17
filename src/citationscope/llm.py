from __future__ import annotations

import hashlib
import json
import time
import os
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
        self.cooldown = 0.0
        self.failures = 0

    def resume_successes(self):
        self.resume_index = {json.dumps([e["prompt"],e["input"]],ensure_ascii=False,sort_keys=True): e
                             for e in self.store.events("llm") if e.get("result")=="parsed" and "input" in e}

    def ask(self, name: str, payload: dict) -> dict | None:
        if not self.settings.llm_enabled:
            return None
        prompt = files("citationscope.prompts").joinpath(name + ".md").read_text(encoding="utf-8")
        endpoint = str(self.settings.openai_base_url).rstrip("/") + "/chat/completions"
        body = {"model": self.settings.openai_model, "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]}
        if self.settings.disable_thinking:
            body["enable_thinking"] = False
        digest = hashlib.sha256(json.dumps([endpoint, body], sort_keys=True).encode()).hexdigest()
        cache_key = "model:" + digest
        cached = self.store.get(cache_key)
        if cached is None and getattr(self,"resume_index",None):
            prior = self.resume_index.get(json.dumps([name,payload],ensure_ascii=False,sort_keys=True))
            if prior:
                self.store.event("reused_response",{"prompt":name,"source_digest":prior["digest"],"model":prior["model"]})
                return prior["output"]
        if cached is not None:
            self.store.event("model_cache", {"prompt": name, "digest": digest})
            return cached
        headers = {"Authorization": "Bearer " + self.settings.openai_api_key.get_secret_value()}
        for attempt in range(self.settings.model_retries + 1):
            if self.calls >= self.budget or self.blocked:
                self.store.event("model_skip", {"digest": digest, "reason": "blocked" if self.blocked else "budget"})
                return None
            rpm = self.settings.openai_requests_per_minute
            earliest = max(self.cooldown, self.last_request + (61 / rpm if rpm else 0))
            if earliest > time.monotonic():
                time.sleep(max(0, earliest - time.monotonic()))
            if rpm and os.getenv("SCHOLAR_BATCH"):
                db = self.store.db
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("CREATE TABLE IF NOT EXISTS request_gate(slot INTEGER PRIMARY KEY, at REAL)")
                    row = db.execute("SELECT at FROM request_gate WHERE slot=1").fetchone()
                    now = time.time()
                    start = max(now, row[0] if row else now)
                    db.execute("INSERT OR REPLACE INTO request_gate VALUES(1,?)",(start+61/rpm,))
                time.sleep(max(0,start-time.time()))
            self.calls += 1
            self.last_request = time.monotonic()
            record = {"prompt": name, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                      "model": self.settings.openai_model, "call": self.calls, "attempt": attempt + 1,
                      "digest": digest}
            response = None
            try:
                timeout = httpx.Timeout(self.settings.model_timeout, connect=12)
                with httpx.Client(timeout=timeout, transport=self.transport) as client:
                    response = client.post(endpoint, json=body, headers=headers)
                    response.raise_for_status()
                reply = response.json()
                record["usage"] = reply.get("usage") or {}
                content = reply["choices"][0]["message"]["content"].strip()
                self.store.event("llm_raw", {**record, "content": content})
                if content.startswith("```"):
                    content = content.split("\n", 1)[-1].rsplit("```", 1)[0]
                try:
                    output = json.loads(content)
                except json.JSONDecodeError:
                    # Some gateways prepend text. Only accept a complete final JSON object.
                    if name in {"research","research_review","inquiry"}:
                        # A duplicated identical object is idempotent. Never choose between different actions.
                        content = content.removesuffix("</block>").rstrip()
                        first, end = json.JSONDecoder().raw_decode(content)
                        rest = content[end:].strip()
                        while rest:
                            if rest.startswith("//") and "\n" not in rest and "{" not in rest:
                                break
                            other, end = json.JSONDecoder().raw_decode(rest)
                            if first != other:
                                raise ValueError("conflicting actions")
                            rest = rest[end:].strip()
                        content = json.dumps(first, ensure_ascii=False)
                    elif not self.settings.openai_model.startswith("kimi-"):
                        raise
                    tail = content.removesuffix("```").strip()
                    for i, char in enumerate(tail):
                        if char != "{":
                            continue
                        try:
                            output = json.loads(tail[i:])
                            break
                        except json.JSONDecodeError:
                            continue
                    else:
                        raise
                if not isinstance(output, dict):
                    raise ValueError("object required")
                if name == "citation_analysis" and (output.get("action") not in {"accept", "review", "expand"}
                                                     or not isinstance(output.get("findings"), list)):
                    raise ValueError("invalid classification schema")
            except (httpx.HTTPError, ValueError, KeyError, AttributeError, TypeError, IndexError) as error:
                status = response.status_code if response is not None else None
                self.blocked = status in {401, 402, 403, 404} or (status==400 and "Arrearage" in response.text)
                self.failures += 1
                delay = 2 ** (attempt + 1)
                if response is not None:
                    retry = response.headers.get("Retry-After", "")
                    if retry.isdecimal():
                        delay = max(delay, int(retry))
                if self.failures >= 3:
                    delay = max(delay, 30)
                self.cooldown = time.monotonic() + delay
                self.store.event("llm", {**record, "result": type(error).__name__, "status": status,
                                         "seconds": round(time.monotonic() - self.last_request, 2),
                                         "retry_after": delay})
                if self.blocked and getattr(self,"resume_index",None) is not None:
                    raise RuntimeError("Model unavailable. All completed requests remain cached.")
                if status and 400 <= status < 500 and status not in {408, 429}:
                    break
                if status == 200:
                    body["messages"][0]["content"] = prompt + "\nReturn a single valid JSON object matching the schema exactly."
                continue
            self.failures = 0
            self.store.event("llm", {**record, "result": "parsed", "input": payload, "output": output,
                                     "seconds": round(time.monotonic() - self.last_request, 2)})
            self.store.put(cache_key, output)
            return output
        return None
