from __future__ import annotations

import hashlib
import json
import time
import os
from contextlib import nullcontext
from importlib.resources import files

import httpx

from .models import Settings
from .store import Store


class Model:
    def __init__(self, settings: Settings, store: Store, budget: int, transport=None, *, shared=None):
        self.settings, self.store, self.budget, self.transport = settings, store, budget, transport
        self.shared = shared
        self._calls = 0
        self.last_request = 0.0
        self._blocked = False
        self.cooldown = 0.0
        self.failures = 0
        self.managed = settings.harness_version not in {"legacy", "V0"}
        if self.managed:
            from .run_budget import RunBudget
            self.shared = shared if shared is not None else RunBudget(budget)
            secret = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
            self.gate = "model:" + hashlib.sha256((str(settings.openai_base_url) + "\n" + secret).encode()).hexdigest()

    @property
    def calls(self):
        return self.shared.calls if self.shared else self._calls

    @calls.setter
    def calls(self, value):
        self._calls = value

    @property
    def blocked(self):
        return (self.shared.blocked or self.store.paused(self.gate)) if self.managed else self._blocked

    def resume_successes(self):
        self.resume_index = {json.dumps([e["prompt"],e["input"]],ensure_ascii=False,sort_keys=True): e
                             for e in self.store.events("llm") if e.get("result")=="parsed" and "input" in e}

    def ask(self, name: str, payload: dict, *, experiment_prompt=None) -> dict | None:
        self.last_outcome = "model_unavailable"
        if not self.settings.llm_enabled:
            return None
        if experiment_prompt:
            prompt=experiment_prompt
        elif name == "facts_v91":
            from .v91 import FORMAT, GUIDE
            prompt = FORMAT + GUIDE + " Later send deltas only. Use withdraw:[IDs] to correct prior facts."
        elif name == "facts_v90":
            from .v90 import TASK as prompt
        else:
            prompt = files("citationscope.prompts").joinpath(name + ".md").read_text(encoding="utf-8")
        if name=="facts_v67" and payload.get("target_contributions"):
            prompt += ("\nException to the joint-list restriction: explicit shared benchmark use "
                       "may be reported as joint ACTUAL_USE with the complete marked source.clause. "
                       "Never assign a collective evaluation to one member. Follow linked_action "
                       "for adjacent retraining. The receipt, not a previous intention to finish, "
                       "determines what was accepted.")
        endpoint = str(self.settings.openai_base_url).rstrip("/") + "/chat/completions"
        body = {"model": self.settings.openai_model, "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]}
        if experiment_prompt or name in {"facts_v95","facts_v94","facts_v93","audit92","v85_order","v86_identity","facts_v62","facts_v63","facts_v64","facts_v65","facts_v66","facts_v67","facts_v88","facts_v90","facts_v91"}:
            body["response_format"] = {"type": "json_object"}
        if self.settings.disable_thinking:
            body["enable_thinking"] = False
        digest = hashlib.sha256(json.dumps([endpoint, body], sort_keys=True).encode()).hexdigest()
        context = self.store.lease(f"model:{self.store.run}:{digest}") if self.managed else nullcontext()
        with context:
            return self._ask(name, payload, endpoint, body, digest, prompt)

    def _ask(self, name, payload, endpoint, body, digest, prompt):
        cache_key = "model:" + digest
        cached = self.store.get(cache_key)
        if cached is None and not self.managed and getattr(self,"resume_index",None):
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
            if self.managed:
                at = self.store.request_slot(self.gate, 61 / rpm if rpm else 0)
                if at is None:
                    self.store.event("model_skip", {"digest": digest, "reason": "blocked"})
                    return None
                while at > time.time():
                    if self.blocked:
                        return None
                    time.sleep(min(1, max(0, at - time.time())))
                if self.blocked or (call := self.shared.take()) is None:
                    return None
            elif rpm and os.getenv("SCHOLAR_BATCH"):
                db = self.store.db
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("CREATE TABLE IF NOT EXISTS request_gate(slot INTEGER PRIMARY KEY, at REAL)")
                    row = db.execute("SELECT at FROM request_gate WHERE slot=1").fetchone()
                    now = time.time()
                    start = max(now, row[0] if row else now)
                    db.execute("INSERT OR REPLACE INTO request_gate VALUES(1,?)",(start+61/rpm,))
                time.sleep(max(0,start-time.time()))
            if not self.managed:
                self.calls += 1
                call = self.calls
            self.last_request = time.monotonic()
            record = {"prompt": name, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                      "model": self.settings.openai_model, "call": call, "attempt": attempt + 1,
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
                if not self.managed:
                    self.store.event("llm_raw", {**record, "content": content})
                if content.startswith("```"):
                    content = content.split("\n", 1)[-1].rsplit("```", 1)[0]
                try:
                    output = json.loads(content)
                except json.JSONDecodeError:
                    # Some gateways prepend text. Only accept a complete final JSON object.
                    if name in {"research","research_review","inquiry", "relation_research", "claim_review",
                                "retrieval_research", "person_research", "portfolio_review"}:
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
                self.last_outcome = "model_request_failed" if isinstance(error, httpx.HTTPError) else "invalid_json"
                self._blocked = status in {401, 402, 403, 404} or (status == 400 and "arrearage" in response.text.casefold())
                if self.managed and self._blocked:
                    self.shared.pause()
                    self.store.pause_requests(self.gate, 300)
                    self.store.event("model_global_pause", {"status": status, "retry_after": 300})
                self.failures += 1
                delay = 2 ** (attempt + 1)
                if response is not None:
                    retry = response.headers.get("Retry-After", "")
                    from .source_health import retry_seconds
                    if (seconds := retry_seconds(retry, time.time())) is not None:
                        delay = max(delay, seconds)
                if self.failures >= 3:
                    delay = max(delay, 30)
                self.cooldown = time.monotonic() + delay
                if self.managed and status == 429:
                    self.store.delay_requests(self.gate, delay)
                self.store.event("llm", {**record, "result": type(error).__name__, "status": status,
                                         "seconds": round(time.monotonic() - self.last_request, 2),
                                         "retry_after": delay})
                if self.blocked and getattr(self,"resume_index",None) is not None:
                    raise RuntimeError("Model unavailable. All completed requests remain cached.")
                if status and 400 <= status < 500 and status not in {408, 429}:
                    break
                if status == 200:
                    if name == "facts_v61" or (name in {"facts_v62","facts_v63","facts_v64","facts_v65","facts_v66","facts_v67","facts_v88","facts_v90","facts_v91"} and attempt):
                        break  # runtime owns the single format repair
                    if name == "facts_v6" and (attempt or payload.get("repair")):
                        break
                    body["messages"][0]["content"] = prompt + "\nReturn a single valid JSON object matching the schema exactly."
                continue
            self.failures = 0
            self.store.event("llm", {**record, "result": "parsed", "input": payload, "output": output,
                                     "seconds": round(time.monotonic() - self.last_request, 2)})
            self.store.put(cache_key, output)
            return output
        return None
