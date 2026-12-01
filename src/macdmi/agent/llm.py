"""LLM calls through OpenRouter (OpenAI-compatible) with exact per-call accounting and a hard budget.

Each call pins the provider (no provider or model fallbacks, so the measured model never changes),
asks for JSON-schema output, and returns the parsed object plus a usage record: prompt, cached,
completion and reasoning tokens, the OpenRouter-reported cost, latency, and who served it.
"""
from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

OPENROUTER = "https://openrouter.ai/api/v1"


class BudgetExceeded(RuntimeError):
    pass


class Budget:
    """Cumulative spend in a JSON file shared by every run of a sweep; refuses calls past `stop`."""

    def __init__(self, path: Path, stop: float):
        self.path, self.stop = Path(path), stop
        self._lock = threading.Lock()

    def spent(self) -> float:
        return json.loads(self.path.read_text())["spent"] if self.path.exists() else 0.0

    def check(self) -> None:
        if self.spent() >= self.stop:
            raise BudgetExceeded(f"spent ${self.spent():.4f} >= stop ${self.stop:.2f}")

    def add(self, cost: float) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            data = json.loads(self.path.read_text()) if self.path.exists() else {"spent": 0.0, "calls": 0}
            data["spent"] = round(data["spent"] + cost, 6)
            data["calls"] += 1
            self.path.write_text(json.dumps(data))


@dataclass
class ModelSetting:
    model: str               # e.g. openai/gpt-6.1-terra
    effort: str              # none | low | medium | high | ...
    provider: str = "openai"
    max_tokens: int = 16000

    @property
    def key(self) -> str:
        return f"{self.model.split('/')[-1]}@{self.effort}"


class OpenRouterLLM:
    def __init__(self, setting: ModelSetting, budget: Budget, api_key: str | None = None):
        from openai import OpenAI
        key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set (put it in .env)")
        self.client = OpenAI(base_url=OPENROUTER, api_key=key, max_retries=2, timeout=600)
        self.setting, self.budget = setting, budget

    def __call__(self, system: str, user_text: str, image_b64: str | None, schema: dict, name: str) -> tuple[dict, dict]:
        self.budget.check()
        content = [{"type": "text", "text": user_text}]
        if image_b64:
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}})
        t0 = time.time()
        resp = self.client.chat.completions.create(
            model=self.setting.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": content}],
            response_format={"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}},
            max_completion_tokens=self.setting.max_tokens,
            extra_body={"reasoning": {"effort": self.setting.effort},
                        "provider": {"order": [self.setting.provider], "allow_fallbacks": False},
                        "usage": {"include": True}},
        )
        latency = time.time() - t0
        usage = usage_record(resp, latency)
        self.budget.add(usage["cost"] or 0.0)
        text = resp.choices[0].message.content or ""
        try:
            parsed, parse_error = json.loads(text), None
        except json.JSONDecodeError as e:
            parsed, parse_error = {}, f"{e}: {text[:200]!r}"
        usage["parse_error"] = parse_error
        usage["finish_reason"] = resp.choices[0].finish_reason
        return parsed, usage


def usage_record(resp, latency: float) -> dict:
    u = resp.usage
    extra = getattr(u, "model_extra", None) or {}
    pd, cd = getattr(u, "prompt_tokens_details", None), getattr(u, "completion_tokens_details", None)
    return {
        "prompt_tokens": u.prompt_tokens, "completion_tokens": u.completion_tokens,
        "cached_tokens": getattr(pd, "cached_tokens", None) or 0,
        "reasoning_tokens": getattr(cd, "reasoning_tokens", None) or 0,
        "cost": extra.get("cost"), "latency_s": round(latency, 3),
        "served_model": resp.model, "provider": (getattr(resp, "model_extra", None) or {}).get("provider"),
    }


class ScriptedLLM:
    """Replays canned responses (tests and dry runs); costs nothing."""

    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.setting = ModelSetting("scripted", "none")
        self.calls: list[tuple[str, str]] = []

    def __call__(self, system, user_text, image_b64, schema, name):
        self.calls.append((system, user_text))
        if not self.responses:
            raise RuntimeError("ScriptedLLM ran out of responses")
        return self.responses.pop(0), {"prompt_tokens": len(system + user_text) // 4, "completion_tokens": 50,
                                        "cached_tokens": 0, "reasoning_tokens": 0, "cost": 0.0, "latency_s": 0.0,
                                        "served_model": "scripted", "provider": None, "parse_error": None,
                                        "finish_reason": "stop"}
