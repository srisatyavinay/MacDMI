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

    def __call__(self, system: str, user_text: str, images: list[tuple[str, str]], schema: dict,
                 name: str) -> tuple[dict, dict]:
        """`images`: (caption, base64 PNG) pairs, each sent as a caption text part followed by the image."""
        self.budget.check()
        content = [{"type": "text", "text": user_text}]
        for caption, b64 in images:
            content += [{"type": "text", "text": caption},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]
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
        usage["request"] = {"endpoint": f"{OPENROUTER}/chat/completions", "model": self.setting.model,
                            "max_completion_tokens": self.setting.max_tokens,
                            "response_format": {"type": "json_schema", "name": name, "strict": True},
                            "reasoning": {"effort": self.setting.effort},
                            "provider": {"order": [self.setting.provider], "allow_fallbacks": False},
                            "messages": ["system: text", "user: text" + "".join(f" + caption + image ({c!r})" for c, _ in images)]}
        self.budget.add(usage["cost"] or 0.0)
        text = resp.choices[0].message.content or ""
        try:
            parsed, parse_error = json.loads(text), None
        except json.JSONDecodeError as e:
            parsed, parse_error = {}, f"{e}: {text[:200]!r}"
        usage["parse_error"] = parse_error
        usage["finish_reason"] = resp.choices[0].finish_reason
        return parsed, usage


def key_status(api_key: str | None = None) -> dict:
    """OpenRouter's key info (GET /key, free): whether the key works, its credit limit and usage."""
    import httpx
    key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return {"ok": False, "error": "OPENROUTER_API_KEY is not set (put it in .env)"}
    r = httpx.get(f"{OPENROUTER}/key", headers={"Authorization": f"Bearer {key}"}, timeout=30)
    if r.status_code != 200:
        return {"ok": False, "error": f"HTTP {r.status_code}: {r.text[:200]}"}
    d = r.json().get("data", {})
    return {"ok": True, **{k: d.get(k) for k in ("limit", "usage", "limit_remaining", "is_free_tier")}}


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

    def __call__(self, system, user_text, images, schema, name):
        self.calls.append((system, user_text))
        if not self.responses:
            raise RuntimeError("ScriptedLLM ran out of responses")
        return self.responses.pop(0), {"prompt_tokens": len(system + user_text) // 4, "completion_tokens": 50,
                                        "cached_tokens": 0, "reasoning_tokens": 0, "cost": 0.0, "latency_s": 0.0,
                                        "served_model": "scripted", "provider": None, "parse_error": None,
                                        "finish_reason": "stop"}
