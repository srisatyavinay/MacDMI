"""UFO2-style HostAgent + AppAgent loop with exact per-call / per-action logging.

Flow (paper §5.3): the HostAgent assigns the sub-task (1 call); the AppAgent acts until it reports
FINISH after observing its last action (its final call is the verification); the HostAgent then
confirms the whole request (1 call). So a task done with a single core AppAgent call takes 4 LLM
calls, and core steps = steps - 3, as in the paper. The cap is 30 LLM calls per task.
In S4 the AppAgent gets, instead of the core topology, the forest controls retrieved for each assigned
sub-task plus those its search_controls calls found (Retrieval below; logged to retrievals.jsonl).
"""
from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import tiktoken

from .actions import ActionRunner
from .observation import observe, previous_image
from .prompts import APP_SCHEMA, HOST_SCHEMA, app_system, host_system

MAX_STEPS = 30
TOP_K = 20  # S4: controls retrieved per assigned sub-task
RETRIEVED = "Controls retrieved from the navigation forest"
QUERY_FUNCS = {"further_query", "get_texts"}  # their output is shown in full in the next prompt
MAX_REASSIGN = 2  # HostAgent re-assignments after the first sub-task; then the run ends (REASSIGN_CAP)
CURRENT = "Current screenshot (left: the clean window; right: the same window with every control boxed and labelled):"
PREVIOUS = "Previous step's screenshot (the controls you acted on in the last step are boxed in red):"


@lru_cache(maxsize=1)
def _enc():
    return tiktoken.get_encoding("o200k_base")


def ntok(text: str) -> int:
    return len(_enc().encode(text)) if text else 0


class JsonlLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, rec: dict) -> None:
        with self.path.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


@dataclass
class RunContext:
    run_id: str
    app: object
    app_name: str
    setting: str                     # s1 | s2 | s3 | s4
    llm: object
    run_dir: Path
    calls: JsonlLog
    actions: JsonlLog
    topology_text: str = ""
    entry_refs: str = ""
    executor: object = None
    serialize_cfg: object = None
    retriever: object = None         # S4: runtime.retrieve.Retriever
    retrievals: JsonlLog | None = None
    prompt_version: str = "v1"       # v2: upstream examples + visit rules (prompts.py)
    max_steps: int = MAX_STEPS
    screenshots: bool = True
    timing: dict = field(default_factory=lambda: {"llm_s": 0.0, "observe_s": 0.0, "action_s": 0.0, "retrieve_s": 0.0})
    steps: int = 0
    retrieval_cost: float = 0.0


class Retrieval:
    """S4: every query's hits, kept for the whole run and shown in each AppAgent prompt (deduplicated)."""

    def __init__(self, ctx: RunContext):
        self.ctx, self.blocks = ctx, {}

    def search(self, query: str, k: int) -> dict:
        t0 = time.time()
        hits, info = self.ctx.retriever.search(query, k)
        self.ctx.timing["retrieve_s"] += time.time() - t0
        self.ctx.retrieval_cost += info["cost"]
        if self.ctx.retrievals:
            self.ctx.retrievals.write({"run_id": self.ctx.run_id, "step": self.ctx.steps, "query": query, "k": k,
                                       "hits": hits, **info})
        self.blocks[query] = [i for i, _ in hits]
        return {"ok": True, "query": query, "hits": [i for i, _ in hits]}

    def text(self) -> str:
        seen, out = set(), []
        for q, ids in self.blocks.items():
            new = [i for i in ids if i not in seen]
            seen.update(ids)
            out.append(f"Search \"{q}\":\n" + ("\n".join(f"- {self.ctx.retriever.render(i)}" for i in new)
                                                 or "(no new controls)"))
        return "\n\n".join(out)


def _history_text(history: list[dict]) -> str:
    if not history:
        return "(no previous steps)"
    out = []
    for h in history[-12:]:
        acts = "; ".join(f"{a['function']}({a.get('label', '')}, {json.dumps(a.get('args', {}), ensure_ascii=False)[:150]}) -> "
                         f"{'ok' if a['ok'] else 'ERROR ' + json.dumps(a.get('error'), ensure_ascii=False)[:200]}"
                         + (f" {json.dumps(a.get('result'), ensure_ascii=False)[:400]}" if a.get("function") in ("visit", "further_query", "get_texts", "search_controls") else "")
                         for a in h["actions"]) or "(no action)"
        out.append(f"Step {h['step']}: Thought: {h['thought'][:300]} | Actions: {acts} | Comment: {h['comment'][:200]}")
    return "\n".join(out)


def _call(ctx: RunContext, agent: str, system: str, sections: dict, images: list[tuple[str, str]], schema: dict,
          obs_files=None):
    """One LLM call; logs token sections, usage, latency and the parsed response."""
    user_text = "\n\n".join(f"## {k}\n{v}" for k, v in sections.items() if v)
    ctx.steps += 1
    t0 = time.time()
    resp, usage = ctx.llm(system, user_text, images, schema, f"{agent}_step")
    ctx.timing["llm_s"] += time.time() - t0
    topo = ntok(ctx.topology_text) if ctx.topology_text and ctx.topology_text in system else 0  # AppAgent in s2/s3
    text_tokens = {"system": ntok(system) - topo, "topology": topo, **{f"user:{k}": ntok(v) for k, v in sections.items()}}
    est_image = max(0, (usage.get("prompt_tokens") or 0) - sum(text_tokens.values()) - sum(ntok(c) for c, _ in images)) \
        if images else 0
    stem = ctx.run_dir / f"call{ctx.steps:02d}_{agent}"  # the exact prompt and reply, for audit and examples
    stem.parent.mkdir(parents=True, exist_ok=True)
    stem.with_suffix(".prompt.txt").write_text(f"=== SYSTEM ===\n{system}\n\n=== USER ===\n{user_text}\n\n"
                                               "=== IMAGES ===\n" + ("".join(f"[{c}] <image>\n" for c, _ in images) or "none\n"))
    stem.with_suffix(".response.json").write_text(json.dumps(resp, indent=1, ensure_ascii=False))
    ctx.calls.write({"run_id": ctx.run_id, "step": ctx.steps, "agent": agent, "sections": text_tokens,
                     "image_tokens_est": est_image, **usage, "response": resp, "screenshots": obs_files or {}})
    return resp, usage


def _host(ctx: RunContext, request: str, history: list[dict], phase: str) -> dict:
    t0 = time.time()
    obs = observe(ctx.app, ctx.run_dir, ctx.steps, screenshot=ctx.screenshots)
    ctx.timing["observe_s"] += time.time() - t0
    sections = {"User request": request, "Phase": phase, "AppAgent step history": _history_text(history)}
    images = [(CURRENT, obs.image_b64())] if obs.image_png else []
    resp, _ = _call(ctx, "host", host_system(ctx.app_name, ctx.setting), sections, images, HOST_SCHEMA, obs.files)
    return resp


def run_task(ctx: RunContext, request: str) -> dict:
    """Run one task; returns the run's agent-side metrics (the success check is done by the caller)."""
    t_start = time.time()
    retrieval = Retrieval(ctx) if ctx.setting == "s4" else None
    runner = ActionRunner(ctx.app, ctx.setting, ctx.executor, ctx.serialize_cfg, retrieval and retrieval.search)
    system = app_system(ctx.app_name, ctx.setting, ctx.topology_text, ctx.entry_refs, ctx.prompt_version)
    history: list[dict] = []
    end_status, final_comment = "STEP_CAP", ""
    prev_obs, prev_labels, reassigned, query_out = None, [], 0, ""
    host = _host(ctx, request, history, "Assign the sub-task.")
    subtask, messages = host.get("CurrentSubtask") or request, host.get("Message") or []
    if host.get("Status") == "FAIL":
        end_status = "HOST_FAIL"
    elif retrieval:
        retrieval.search(subtask, TOP_K)
    while end_status == "STEP_CAP" and ctx.steps < ctx.max_steps:
        app_status = None
        while ctx.steps < ctx.max_steps - 1:  # keep one call for the HostAgent's confirmation
            t0 = time.time()
            obs = observe(ctx.app, ctx.run_dir, ctx.steps, screenshot=ctx.screenshots, passive=ctx.setting in ("s3", "s4"))
            ctx.timing["observe_s"] += time.time() - t0
            sections = {"User request": request, "Sub-task": subtask, "Tips from the HostAgent": "\n".join(messages),
                        "Step history": _history_text(history),
                        "Full results of your last step's further_query / get_texts": query_out,
                        RETRIEVED: retrieval.text() if retrieval else "",
                        "Control items on the current screen": obs.control_text(),
                        "Texts of data items (passive get_texts)": obs.passive_texts}
            images, files = [], dict(obs.files)
            if prev_obs is not None:  # UFO2 INCLUDE_LAST_SCREENSHOT
                prev_png = previous_image(prev_obs, prev_labels, ctx.run_dir / f"step{ctx.steps:02d}_previous.png")
                if prev_png:
                    images.append((PREVIOUS, base64.b64encode(prev_png).decode()))
                    files["previous"] = str(ctx.run_dir / f"step{ctx.steps:02d}_previous.png")
            if obs.image_png:
                images.append((CURRENT, obs.image_b64()))
            resp, usage = _call(ctx, "app", system, sections, images, APP_SCHEMA, files)
            status, actions = resp.get("Status", "CONTINUE"), resp.get("Actions") or []
            records = []
            if usage.get("parse_error"):
                records.append({"function": "", "ok": False, "error": {"code": "PARSE_ERROR", "message": usage["parse_error"]}})
            elif actions:
                problem = runner.check_turn(actions)
                if problem:
                    records.append({"function": "+".join(a.get("Function", "") for a in actions), "ok": False,
                                    "error": {"code": "TURN_REJECTED", "message": problem}})
                else:
                    t0 = time.time()
                    for a in actions:
                        rec = runner.run(a, obs)
                        records.append(rec)
                        if not rec["ok"]:
                            break
                    ctx.timing["action_s"] += time.time() - t0
            for i, r in enumerate(records):
                ctx.actions.write({"run_id": ctx.run_id, "step": ctx.steps, "index": i, **r})
            history.append({"step": ctx.steps, "thought": resp.get("Thought", ""), "comment": resp.get("Comment", ""),
                            "actions": records})
            prev_obs, prev_labels = obs, [r["label"] for r in records if r.get("label")]
            # the step history shows only the start of a result; a query's answer is given in full next step
            query_out = "\n\n".join(
                (r["result"].get("structure") if r["function"] == "further_query" else json.dumps(r["result"], ensure_ascii=False))
                for r in records if r["function"] in QUERY_FUNCS and r.get("ok"))
            final_comment = resp.get("Comment", "")
            if status in ("FINISH", "FAIL") and not actions:
                app_status = status
                break
        if app_status is None:
            break  # step cap
        if ctx.steps >= ctx.max_steps:
            break
        host = _host(ctx, request, history, f"The AppAgent reported {app_status}. Verify whether the whole user "
                                            "request is complete; ASSIGN a corrected sub-task if not.")
        if host.get("Status") == "FINISH":
            end_status = "FINISH"
        elif host.get("Status") == "FAIL" or app_status == "FAIL" and host.get("Status") != "ASSIGN":
            end_status = "FAIL"
        else:
            reassigned += 1
            if reassigned > MAX_REASSIGN:
                end_status = "REASSIGN_CAP"
                break
            subtask, messages = host.get("CurrentSubtask") or subtask, host.get("Message") or []
            if retrieval and subtask not in retrieval.blocks:
                retrieval.search(subtask, TOP_K)
    return {"end_status": end_status, "steps": ctx.steps, "core_steps": max(0, ctx.steps - 3),
            "agent_seconds": round(time.time() - t_start, 2), **{k: round(v, 2) for k, v in ctx.timing.items()},
            "final_comment": final_comment, "retrieval_cost": round(ctx.retrieval_cost, 8)}
