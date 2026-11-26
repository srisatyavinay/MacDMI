# Midpoint results and proposal audit (Nov 25, 2026)

## 1. What was run

All 8 tasks x S1 / S2 / S3, **1 repeat each = 24 runs, 24 successes**. Success is read from the real app
state by `eval/checks.py`, not from the agent's claim.

**There was no API key, so the LLM loop was played by a coding agent (Claude Sonnet 5.5) calling the same
`Toolset` tools one call at a time** (`eval/agent_cli.py`). Setup, tools, success checks and per-run logs are the
harness's own; only `eval/agent.py` (the API loop) was replaced. Raw per-run logs: `docs/results/manual_agent_run.jsonl`.

| Task | Tier | S1 calls | S2 calls | S3 calls |
|---|---|---|---|---|
| te_bold | single-step | 3 | 2 | 2 |
| te_center | single-step | 2 | 2 | 2 |
| te_show_fonts | deep-navigation | 6 | 4 | 2 |
| te_plain_text_pref | stateful | 5 | 3 | 2 |
| te_bold_italic_center | multi-step | 4 | 4 | 2 |
| calc_press_7 | single-step | 2 | 2 | 2 |
| calc_multiply | stateful | 7 | 7 | 2 |
| calc_scientific | deep-navigation | 4 | 3 | 2 |
| **mean (total)** | | **4.1 (33)** | **3.4 (27)** | **2.0 (16)** |

By tier (mean tool calls S1 / S2 / S3): single-step 2.3 / 2.0 / 2.0, deep-navigation 5.0 / 3.5 / 2.0,
stateful 6.0 / 5.0 / 2.0, multi-step 4.0 / 4.0 / 2.0. No structured error (`NOT_FOUND`, `VERIFY_FAILED`, ...) occurred.

### How far to trust these numbers

- **Not the proposal's protocol.** Not an API model at temperature 0, 1 repeat instead of 3. Tool calls stand in for
  LLM calls; **tokens and latency were not measured** (wall time includes shell overhead).
- **Not blind.** The agent had read the code and had seen some control ids, which favours S2/S3.
- **Success saturated (24/24)**, so this run says nothing about the paper's success-rate gain. It shows the
  interfaces work end to end on real macOS and that S3 needs fewer calls on deep or multi-step tasks.
  On single-step tasks the three are equal, because TextEdit's toolbar exposes bold/italic/align directly.
- `observe` was not used in these runs (unit tests cover it); S3 used `access` and `set_state`.
- Rerun with `python -m eval.run_eval --repeats 3` and an `ANTHROPIC_API_KEY` for the real RQ2 numbers.

## 2. Problems found while running on a real Mac (RQ3 material)

| # | Problem | Cause | Handling |
|---|---|---|---|
| 1 | MCP server crashed at startup (`'Server' object has no attribute 'list_tools'`) | `mcp` was unpinned; a fresh install gets 2.x, `server.py` uses the 1.x API | pinned `mcp>=1.2,<2`; verified over a real MCP client (list tools, `get_model`, `declare`) |
| 2 | Keystrokes/focus failed on recent macOS | `activateWithOptions_` ignored | applied the 3-line `open -b` fallback from the `aiden` branch |
| 3 | `te_center` could never pass | this Mac uses British labels ("Centre"); task yaml says "Center" | labels in `eval/tasks/textedit.yaml` set to the local spelling; models re-crawled |
| 4 | Stored models had foreign ids | ids hash the label, so a different locale/macOS gives different ids | re-crawled TextEdit (447 nodes) and Calculator (118 nodes) here |
| 5 | Old documents reappear after TextEdit relaunch, so checks could read the wrong window | macOS window restoration | `envs.discard_scratch_docs`, called by the `fresh` step; touches only empty or "hello world" docs and refuses anything else |
| 6 | Recent-file names ended up in the committed TextEdit model | Open Recent menu | replaced with `<recent document>`; future crawls should skip Open Recent contents |
| 7 | A failed first `te_center` S1 run | #3 | not counted; kept in `docs/results/discarded_invalid_run.jsonl` |

Id stability, **uncontrolled**: between the stored crawl and this Mac's crawl (different machine, locale, macOS
build, document state) 80% of TextEdit ids and 89% of Calculator ids were unchanged. Ids of the same control did
not change across the many relaunches in the 24 runs (for example Bold stayed `85ac9149`).

## 3. Audit against `CSE585_Project_Proposal.pdf`

Legend: done / partial / not done.

| Proposal item | Status | Evidence / gap |
|---|---|---|
| Contribution 1: open-source macOS declarative interface over MCP | **partial** | Interface and MCP server work (verified now). **Not open source yet**: repo is private, no licence chosen, README is thin |
| Contribution 2: coverage and build cost | **partial** | Node counts, crawl time, errors, skipped list are reported. **Coverage vs a manual walk, manual-effort count: not done** |
| Contribution 3: controlled comparison + failure analysis | **partial** | S1/S2/S3 run on 8 tasks, 1 repeat, manual agent. No API run, no failures to analyse beyond section 2 |
| 4.1 control extraction, stable ids | done | `extract.py`; ids stable across relaunches (fake-UI unit test and live) |
| 4.2 crawler, one path per control, isolated exploration | **partial** | Crawler + forest work, `forest_errors` empty. Explores menus plus Settings and Fonts one tab level deep only. "Isolation" = relaunch, denylist, scratch-doc cleanup, not a separate account/VM |
| 4.3 declarations, batching, verification, structured errors | done | `access`/`set_state`/`observe`, batch `declare`, error codes; batching shown (calc 12x34 in 1 call) |
| RQ1 stability under interface changes | **not done** | Only the uncontrolled diff above; no planned re-crawl after changing setting/language/window size |
| RQ2 success, LLM calls, tokens, latency vs imperative | **partial** | Calls only (proxy). Tokens and latency need the API run |
| RQ2 "does the forest or the interface matter?" | **partial** | S2 vs S3 compared once: forest alone cut calls 4.1 to 3.4, declarations cut to 2.0 |
| RQ3 failure analysis | **partial** | Taxonomy/report code exists; real failures so far are the setup issues in section 2 |
| Table 1: S1, S2, S3 (S0 optional) | done / S0 skipped | S0 screenshot baseline intentionally not built |
| Tasks: tiers, automatic success check | done | 8 tasks, 4 tiers, checks from app state |
| Draw on macOSWorld / OSWorld, repeat for variance | **not done** | No task is attributed to those benchmarks; 1 repeat |
| Fixed model, tasks and machine | **partial** | Tasks and machine fixed; model was not the API model |
| Risk: safety | done | Denylist: Save/Quit/Close/Open etc. never pressed (7 to 19 items skipped per app), unit-tested |
| Risk: scope narrowing stated | done | Two apps, menus plus two windows |

## 4. Project update deck: pending items

| Slide item | Status |
|---|---|
| Slide 4 "Next: run the LLM experiment" | **partial**: run with a manual agent; API run still pending |
| Slide 5 main experiment (8 tasks, 3 repeats, same LLM) | **partial**: 8 tasks done, 1 repeat, manual agent |
| Slide 5 metrics: success, calls, tokens, time | **partial**: success and calls only |
| Slide 5 ablation (S2) | **partial**: done once |
| Slide 5 build cost: coverage, crawl time, manual effort, stability | **partial**: crawl time yes; coverage, effort, controlled stability no |
| Slide 5 failures analysis | **partial** (see section 2) |
| Slide 5 add 1-2 more apps | **not done** |
| Slide 5 open-source release | **not done** |
| Slide 4 table (542 / 123 elements, 9.7 s / 0.8 s) | **out of date**: this Mac's crawl gives TextEdit 447 nodes / 14.3 s, Calculator 118 / 2.2 s (different macOS build and locale); update the slide or say which machine the numbers came from |

## 5. Remaining work, in order

1. Run the real eval with the API: `python -m eval.run_eval --systems s1 s2 s3 --repeats 3` (needs `ANTHROPIC_API_KEY`); gives tokens, latency, variance.
2. Controlled stability test: re-crawl after changing language, window size and a setting, then diff ids.
3. Coverage: walk a sample of menus and windows by hand and compare with the graph; log manual interventions (openers allowlist, label edits) as the manual-effort measure.
4. Add 1-2 apps (for example Notes or Preview) and borrow tasks from macOSWorld/OSWorld, with attribution.
5. Make Open Recent contents skipped by the crawler; choose a licence; make the repo public and expand the README.
6. Write the failure analysis from the API run.
