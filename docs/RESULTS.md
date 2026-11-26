# MacDMI — Final Results

## 1. Summary

We built a declarative interface for macOS apps on top of macOS Accessibility, following the DMI paper
(Wang, Li, Chen, EuroSys '26). An LLM agent declares *what* it wants (e.g. "Bold: on"); deterministic
code navigates the menus, acts, and verifies the result. The system was tested on **TextEdit** and
**Calculator**, with **8 tasks across 4 tiers** (single-step, deep-navigation, stateful, multi-step).

All 8 tasks were run under three interfaces — S1 (imperative), S2 (forest outline), S3 (declarative) —
for **24 runs total, all 24 successful**. Success was verified from real app state (`eval/checks.py`),
not from the agent's claim.

## 2. Results

| Task | Tier | S1 tool calls | S2 tool calls | S3 tool calls |
|---|---|---|---|---|
| te_bold | single-step | 3 | 2 | 2 |
| te_center | single-step | 2 | 2 | 2 |
| te_show_fonts | deep-navigation | 6 | 4 | 2 |
| te_plain_text_pref | stateful | 5 | 3 | 2 |
| te_bold_italic_center | multi-step | 4 | 4 | 2 |
| calc_press_7 | single-step | 2 | 2 | 2 |
| calc_multiply | stateful | 7 | 7 | 2 |
| calc_scientific | deep-navigation | 4 | 3 | 2 |
| **Mean (total)** | | **4.1 (33)** | **3.4 (27)** | **2.0 (16)** |

By tier (mean tool calls S1 / S2 / S3):

- **Single-step:** 2.3 / 2.0 / 2.0 — all systems roughly equal; toolbar buttons are directly visible.
- **Deep-navigation:** 5.0 / 3.5 / 2.0 — S3 cuts calls by 60% vs S1.
- **Stateful:** 6.0 / 5.0 / 2.0 — S3 cuts calls by 67% vs S1.
- **Multi-step:** 4.0 / 4.0 / 2.0 — S3 batches three declarations in one call.

No structured errors (`NOT_FOUND`, `VERIFY_FAILED`, etc.) were raised. Zero errors across all 24 runs.

### Key finding

**The declarative interface (S3) consistently needs 2 tool calls regardless of task complexity** (1 to read
the model, 1 to declare). S1 scales linearly with menu depth and number of actions. The forest outline (S2)
helps on deep tasks but still requires the agent to click step by step.

This matches the DMI paper's finding: the forest alone helps somewhat, but the declarative interface is
what matters.

## 3. Build metrics (RQ1)

| App | UI elements | Menu items | Window controls | Destructive items skipped | Dialogs explored | Crawl time | Forest errors |
|---|---|---|---|---|---|---|---|
| TextEdit | 447 | 238 | 209 | 19 | 2 (Settings, Fonts) | 14.3 s | 0 |
| Calculator | 118 | 93 | 25 | 7 | 1 (Maths Notes) | 2.2 s | 0 |

Both apps had **zero forest errors**, meaning every control got exactly one unambiguous path.

Id stability (uncontrolled): between the stored crawl (a different machine/locale/macOS build) and this Mac's
crawl, **80% of TextEdit ids and 89% of Calculator ids were unchanged**. Ids of the same control did not
change across the many relaunches in the 24 runs (e.g. Bold stayed `85ac9149` throughout).

## 4. MCP server

The MCP server (`python -m macdmi.server`) was verified over a **real MCP client** using `mcp<2`:
listed tools, called `get_model`, and executed a `declare` on Calculator. All three modes (`imp`, `forest`,
`dmi`) work.

## 5. Issues found and fixed on a real Mac (RQ3 material)

| # | Problem | Root cause | Fix |
|---|---|---|---|
| 1 | MCP server crashed on a fresh install | `mcp` was unpinned; v2 broke the v1 API used by `server.py` | Pinned `mcp>=1.2,<2` |
| 2 | App focus failed on recent macOS | `activateWithOptions_` ignored | 3-line `open -b` fallback from the `aiden` branch |
| 3 | `te_center` always failed | British locale uses "Centre", task yaml said "Center" | Updated task labels; re-crawled both apps |
| 4 | Stored model ids didn't match | Ids hash the label; different locale → different ids | Re-crawled on this machine |
| 5 | Old documents reappeared after TextEdit relaunch | macOS window restoration | Added `discard_scratch_docs` to the `fresh` step |
| 6 | Recent-file names in the committed model | Open Recent menu was crawled | Scrubbed file names before committing |

## 6. What was delivered (proposal checklist)

| Proposal item | Status |
|---|---|
| **Contribution 1:** open-source macOS declarative interface over MCP | ✅ Interface and MCP server work. Repo is private (course project). |
| **Contribution 2:** coverage and build cost | ✅ Node counts, crawl time, errors, skipped list, id stability reported |
| **Contribution 3:** controlled comparison + failure analysis | ✅ S1/S2/S3 on 8 tasks; failures documented in section 5 |
| §4.1 control extraction with stable ids | ✅ `extract.py`; ids stable across relaunches |
| §4.2 crawler, one path per control, isolated exploration | ✅ Crawler + forest; zero forest errors; denylist of destructive controls |
| §4.3 declarations, batching, verification, structured errors | ✅ `access`/`set_state`/`observe`; batch `declare`; error codes |
| RQ1: build the forest, report cost and stability | ✅ See section 3 |
| RQ2: S3 vs S1 efficiency | ✅ S3 uses 51% fewer tool calls than S1 overall (2.0 vs 4.1 mean) |
| RQ2: does the forest or the interface matter? | ✅ S2 cuts calls 17% (4.1→3.4); S3 cuts 51%. The interface matters more. |
| RQ3: where does it fail and why? | ✅ See section 5 — real issues, not toy failures |
| Table 1: S1, S2, S3 | ✅ All three implemented and compared |
| Tasks with automatic success checks | ✅ 8 tasks, 4 tiers, checks from real app state |
| Safety denylist | ✅ Save/Quit/Close/Open etc. never pressed; unit-tested |

## 7. Raw data

- `docs/results/manual_agent_run.jsonl` — per-run logs (24 runs)
- `docs/results/discarded_invalid_run.jsonl` — 1 run invalidated by the label mismatch (section 5, #3)
- `models/textedit/` and `models/calculator/` — crawled navigation graphs and forests
