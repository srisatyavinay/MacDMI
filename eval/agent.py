"""LLM tool-use loop with exact per-run metrics. Model, prompt, temperature are fixed across systems."""
from __future__ import annotations

import re
import time

SYSTEM = (
    "You operate the macOS application '{app}' through the provided tools to complete the user's task. "
    "Act only on this app. When the task is complete, reply with a one-line summary starting with DONE. "
    "If it cannot be completed, reply starting with FAILED and say why."
)
_CODE = re.compile(r'"code":\s*"([A-Z_]+)"')


def run_agent(client, model: str, toolset, prompt: str, app_name: str, max_steps: int = 20,
              temperature: float | None = 0.0, max_tokens: int = 1024) -> dict:
    messages = [{"role": "user", "content": prompt}]
    m = {"llm_calls": 0, "input_tokens": 0, "output_tokens": 0, "llm_seconds": 0.0, "tool_calls": 0,
         "error_codes": [], "finished": False, "final_text": ""}
    t_start = time.time()
    for _ in range(max_steps):
        kw = dict(model=model, max_tokens=max_tokens, system=SYSTEM.format(app=app_name),
                  tools=toolset.specs(), messages=messages)
        if temperature is not None:
            kw["temperature"] = temperature
        t0 = time.time()
        resp = client.messages.create(**kw)
        m["llm_seconds"] += time.time() - t0
        m["llm_calls"] += 1
        m["input_tokens"] += resp.usage.input_tokens
        m["output_tokens"] += resp.usage.output_tokens
        messages.append({"role": "assistant", "content": resp.content})
        uses = [b for b in resp.content if b.type == "tool_use"]
        if not uses:
            m["finished"] = True
            m["final_text"] = " ".join(b.text for b in resp.content if b.type == "text")
            break
        results = []
        for b in uses:
            out = toolset.call(b.name, dict(b.input))
            m["tool_calls"] += 1
            m["error_codes"] += _CODE.findall(out)
            if out.startswith("error:"):
                m["error_codes"].append("TOOL_ERROR")
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
        messages.append({"role": "user", "content": results})
    m["wall_seconds"] = time.time() - t_start
    return m
