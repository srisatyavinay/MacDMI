# MacDMI results (RQ1–RQ3), final round

All numbers below come from the generated reports. Regenerate them rather than editing them here.
- [`docs/results/final_complex/report.md`](results/final_complex/report.md): `python -m macdmi.eval.analysis final/complex`.
- [`docs/results/final_simple/report.md`](results/final_simple/report.md): `python -m macdmi.eval.analysis final/simple`.
- [`docs/results/crawl_summary.md`](results/crawl_summary.md): the crawl summary.

Raw logs are in `results/final/{complex,simple}/` (gitignored). The earlier sweep `main1` (20 tasks, prompt v1, S1–S3) is kept as history in [`docs/results/main1/`](results/main1/report.md). It is not mixed into these numbers.

## Setup

- **Apps:** Pages, Numbers and Keynote 16.0 on macOS 27. Pages' Screen View preference was off for the round, so documents open in page view.
- **Task suites:**
  - **Multi-surface tasks (18; 6 per app; `runner.COMPLEX_TASKS`).** Each task asks for 3–4 changes whose controls sit on at least 2 surfaces: inspector tabs, pop-ups, menu-bar menus and document settings. The target object is pre-selected. Each sub-check fails on the start document.
  - **Single-surface tasks (12; 4 per app, one per tier; `runner.SIMPLE_TASKS`).**
  - For both suites, the start documents are synthetic (AppleScript), and so are the checkers: each checker passes after a scripted solution.
- **Interfaces:**
  - **S1:** GUI-only, a UFO2-style labelled screenshot plus the control list.
  - **S2:** S1 plus the core topology as knowledge.
  - **S3:** GUI+DMI: `visit`, `further_query`, the state/observation interfaces and the core topology.
  - **S4:** S3 with a retrieved forest slice in place of the core topology, plus `search_controls` (our extension).
    - Retrieval is hybrid: `text-embedding-3-small` embeddings and BM25, fused with reciprocal rank fusion.
    - The query is the sub-task split into clauses; the top 20 hits go into the prompt.
- **Prompts:** v2, which adds upstream's 10 AppAgent in-context examples (all settings) and the longer `visit` rules (S3/S4).
- **Models:** `openai/gpt-6.1-terra` and `openai/gpt-6-luna` at medium reasoning effort, through OpenRouter with the provider pinned. The cap is 30 LLM calls per run.
- **Runs:** every task in every setting, ×2 with Terra and ×2 with Luna.

| Sweep | Runs | Wall clock (2026-12-03) | Cost | Agent LLM calls |
|---|---|---|---|---|
| `final/complex` | 288 | 01:48–06:08 | $10.00 | 2,297 |
| `final/simple` | 192 | 06:08–08:08 | $4.90 | 1,205 |

- **Harness re-runs:** 2 simple attempts were set aside and re-run once (`__harness1`; Numbers was not found running after the reset, before any LLM call). Both re-runs succeeded.

## RQ1: build cost, size, stability

- **Build (T1):**
  - Crawl time: 35 min for Pages, 74 for Numbers, 55 for Keynote.
  - Core topologies: 17.4K, 20.6K and 24.1K tokens, after the inserter rule was republished.
  - Coverage after rules: 62%, 51% and 83%. Before the rules it was 91% (Pages) and 93% (Numbers).
  - Configuration: 9–12 items per app plus 34 shared rules.
- **Stability (T2):** unchanged from the earlier report.
  - Control IDs are fully stable under relaunch and resize, and 70–87% stable under a French UI.
  - Replay after a relaunch reaches 60–75% of sampled core leaves, because of incidental reveals recorded by differential capture.
  - Under the French UI, replay reaches 15–30%.

## RQ2: efficiency

**Success (T3).**
- Terra solved every run in every setting of both suites (multi-surface 36/36 each; single-surface 24/24 each).
- Luna, multi-surface: 34/36 in S1–S3 and 36/36 in S4.
- Luna, single-surface: 24/24, except S3 at 23/24.
- Both suites are at the success ceiling.

**Normalized core steps (F2).**

| Suite | Model | Common tasks | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|---|
| Multi-surface | Terra | 18 | 7.19 | 4.89 | 2.94 | 3.58 |
| Multi-surface | Luna | 16 | 6.38 | 6.19 | 4.38 | 3.97 |
| Single-surface | Terra | 12 | 3.17 | 2.50 | 2.88 | 3.04 |
| Single-surface | Luna | 12 | 4.08 | 3.79 | 3.71 | 3.04 |

- **Multi-surface tasks, total steps per successful run (T3):**
  - Terra: 10.19 in S1, 5.94 in S3 (−41.7%) and 6.58 in S4 (−35.4%). The paper reports 8.16 → 4.61 (−43.5%) on Office.
  - Luna: 9.26 in S1, 7.38 in S3 and 6.94 in S4.
- **Per app, multi-surface** (`paper/generated/tab_apps_complex.tex`):
  - Terra Keynote: 10.58 in S1, 3.67 in S2, 3.25 in S3 and 3.92 in S4.
  - Terra Numbers: 4.83 in S1, 2.08 in S3.
  - Terra Pages: 6.17 in S1, 3.50 in S3.
  - Luna Keynote barely improves: 7.00 in S1, 6.20 in S3 and 5.40 in S4.
- **Single-surface tasks:** the gain nearly vanishes.
- **Forest as knowledge (S2):** cuts Terra's multi-surface core steps by 32%, mostly on Keynote. Luna's fall only 3%. This differs from the paper's ablation, where the forest alone did not help.
- **Retrieval (S4):** keeps most of S3's reduction for Terra (−50% vs −59% in core steps) and beats S3 for Luna (−38% vs −31%), at about a third of the prompt.
  - Prompts per AppAgent call (multi-surface): 10.9K tokens in S4 vs 31.2K in S3; the retrieved slice is about 0.7K tokens.
  - `search_controls` was used in 17/36 of Terra's multi-surface S4 runs and 11/36 of Luna's.
- **Time (multi-surface):** Terra's time per successful run is 61.5 s in S1, 47.2 s in S3 and 43.1 s in S4. Luna's is about 37–39 s in every setting; its latency per call rises from 3.0 s (S1) to 3.7 s (S4).
- **Tokens and cost (T4):**
  - S2/S3 add about 20–22K prompt tokens per call, almost all of it the forest. 75–78% of their prompt tokens are cached, against about 33% in S1.
  - Per successful multi-surface Terra run: $0.075 (S1), $0.054 (S3), $0.052 (S4).
  - On single-surface tasks, Terra's S3 costs 28% more than S1 and S4 10% more.
- **One-shot (S1 table):**
  - Multi-surface S3: Terra 17%, Luna 15%. Multi-surface S4: Terra 8%, Luna 6%.
  - Single-surface: 12–22%.
  - The paper reports >61%.
  - GUI actions are 37% of S3 actions and 50% of S4 actions on multi-surface tasks, and about two thirds on single-surface tasks.

## RQ3: failures

Labels are judge proposals (Luna) and **pending human confirmation**: `failure_labels.csv` in each report folder.

- **Multi-surface tasks, 6 failures, all Luna:**
  - `numbers_ms_mixed` in S1 ×2 and S2 ×1: bold was never applied, and the agent stated that "bold [is] already enabled". Policy.
  - `pages_ms_body` in S2: reached the step cap while scrolling the font list. Mechanism/navigation.
  - `keynote_ms_numbers` in S3 ×2: `set_texts` wrote 50% into the opacity field and read it back, but the shape stayed at 100%. Mechanism, in our declaration.
- **Single-surface tasks, 1 failure:** `keynote_title_style` in S3 (Luna). `select_lines` returned an empty selection on the slide title. Mechanism.
- **Executor (T6):**
  - Multi-surface: 444 of 466 `visit` commands OK (13 PARSE_ERROR, 8 NOT_FOUND, 1 TIMEOUT).
  - Single-surface: 79 of 85 OK (5 PARSE_ERROR, 1 TIMEOUT).
  - `select_controls` returned AX_ERROR 2 times (multi-surface) and 4 times (single-surface) on Keynote's slide navigator, as before.
- **Reading:** the failures without DMI are policy errors. The failures under DMI come from state declarations that verify the control, not the document. This is the reverse of the paper's 81% policy share under DMI, and it points at our implementation.

## Limitations

- Both suites are near the success ceiling, so differences in success rate are not measurable. Each configuration ran twice per task.
- The tasks were written by us, on small synthetic documents. The OSWorld-W instructions of `main1` are not in the final round.
- Keynote's forest lacks the font-family/typeface lists, the transition list and the slide-size pop-up, so tasks needing them use the GUI.
- Manual effort is reported as configuration counts, not person-hours.
