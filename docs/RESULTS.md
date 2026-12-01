# MacDMI results (RQ1–RQ3)

All numbers below come from the generated report [`docs/results/main1/report.md`](results/main1/report.md) (`python -m macdmi.eval.analysis main1`; raw logs in `results/main1/`, gitignored) and the crawl summary [`docs/results/crawl_summary.md`](results/crawl_summary.md). Regenerate them rather than editing them here.

## Setup

- **Apps:** Pages, Numbers, Keynote 16.0 on macOS 27 (Calculator support exists but its crawl was cancelled).
- **Tasks:** 20 (Pages 6, Numbers 8, Keynote 6). 12 hand-written, 8 adapted from OSWorld-W with the original instruction word for word (W3, W9, E2, E3, E9, E11, P5, P7). Synthetic AppleScript start documents; AppleScript checkers, each verified to fail on the start document and pass when solved.
- **Interfaces:** S1 GUI-only (UFO2-style labelled screenshot plus control list), S2 GUI-only plus the navigation forest as knowledge, S3 GUI+DMI (`visit`, `further_query`, state/observation interfaces).
- **Models:** `openai/gpt-6.1-terra` and `openai/gpt-6-luna` at medium reasoning effort, through OpenRouter, provider pinned.
- **Sweep `main1`:** 156 runs. Terra S1 and S3 × 20 tasks × 3 repeats, Terra S2 × 20 × 1, Luna S1 and S3 × 8 tasks × 1. Cap of 30 LLM calls per run. 05:14–06:47 on 2026-12-01.
- **Cost:** $5.74 for the sweep; $7.22 on the key in total, including smoke tests and the pilot.

## RQ1: build cost, size, stability

- **Build** (T1): crawls took 35 min (Pages), 74 min (Numbers) and 55 min (Keynote), with 2 contexts each (Pages 1). Core topologies are 18.7K, 26.6K and 24.8K tokens. Coverage of observed controls is 65%, 52% and 83% after the crawl rules (data-like items such as row/column tabs, swatches and fonts excluded); before the rules it was 91% (Pages) and 93% (Numbers). Manual effort was not timed; T1 counts the hand-written configuration instead (9–12 per-app items plus 31 shared rules).
- **Stability** (T2), 20 sampled core leaves per app:
  - **Control IDs are fully stable** under relaunch and window resize (100% unchanged). Under a French UI, 70–87% survive: ids built from `_NS:` identifiers survive, ids built from names do not.
  - **Replay of the leaves after a plain relaunch reached 60% (Pages), 75% (Numbers) and 65% (Keynote).** The misses are not caused by ID drift; they are paths the crawler recorded through *incidental reveals*. Examples are a page thumbnail reached "through" a drop-cap preset, a fill picker reached through the Find bar, and a font typeface list. These paths exist only in a transient state the crawl passed through, so roughly a third of the core is not reproducible from a clean start. This is the main RQ1 weakness of DMI's differential capture on iWork.
  - Resize changes nothing relative to relaunch. In French, replay falls to 15–30%, because the executor matches names along the path.

## RQ2: efficiency

- **Success** (T3): Terra solved 60/60 runs in S1, 20/20 in S2 and 59/60 in S3. Luna solved 8/8 in S1 and 7/8 in S3. These tasks are within reach of both models in every interface, so the comparison rests on steps, time and cost.
- **Steps** (F2, tasks solved by every interface): core steps are 2.95 (S1), 2.85 (S2) and 2.73 (S3) for Terra, and 3.86 (S1) and 3.00 (S3) for Luna. DMI saves about 0.2 core steps per task for Terra and about 0.9 for Luna. The smaller model gains more, as in the paper, but the effect is much smaller than the paper's because most tasks need only 2–3 actions in any interface.
- **Time:** about 29–30 s per successful Terra run in every interface. Per-call latency is 4.1 s (S1) and 4.5 s (S3).
- **Cost** (T4): S3 sends 31.4K prompt tokens per AppAgent call against 6.3K in S1. 94% of the extra is the navigation topology. Prompt caching hides most of it: the cache hit rate is 81% in S3 against 17% in S1. Per successful Terra run, S3 costs $0.042 and S1 $0.036.
- **One-shot** (S1): 12% of Terra's successful S3 runs finished in 4 calls (one core step), against more than 61% in the paper. The difference comes from S3 agents mixing GUI actions with `visit`: 71% of S3 actions were GUI actions, and Terra called `visit` in 77% of its S3 runs (Luna 50%).
- **Forest as knowledge** (S2): S2 used as many steps as S1 or S3 at S3's token cost. On these tasks the forest gives little advantage without the `visit` interface, as the paper's ablation found.

## RQ3: failures

- **2 agent failures, both on `numbers_freeze_ab` in S3** (Terra once out of 3 repeats, Luna once out of 1). Labels: the judge (Luna) proposed them, Claude Code reviewed them, and **human confirmation is pending** (`docs/results/main1/failure_labels.csv`). Both are policy/control semantics (the judge had proposed mechanism/navigation): "Freeze Header Columns" is a checkmarked menu item that is on by default, and the agents `visit`ed it, which turned freezing off. The forest stores no on/off state for menu items, so a declared `visit` toggles blindly. S1 agents saw the checkmark and never made this mistake.
- **Executor** (T6): 62 `visit` commands, 61 OK (one NOT_FOUND), one fuzzy-match rescue, mean path length 1.8. `select_controls` on Keynote's slide navigator failed to verify 4 times: the AX selection does not read back.
- **Harness events** (excluded and re-run, not counted): a checker blocked by a menu the agent left open (the harness now closes menus and popovers before checking), one run interrupted by a harness patch, and one malformed API response.

## Limitations

- The tasks are easier than OSWorld-W's: success is close to 100% everywhere, so differences in SR are not measurable here. 8 of the 20 are OSWorld-W instructions, on small synthetic documents.
- Luna ran on 8 tasks with 1 repeat; S2 ran 1 repeat.
- P7 (portrait slides) has no `visit` route: the slide-size popup was observed but never probed by the crawl.
- Pages ran in Screen View except in the blank-page task (W9), which needs pages.
- Manual effort is reported as configuration counts, not person-hours.
