# MacDMI results (sweeps: final/complex; 72 runs)

- Task `numbers_freeze_ab` dropped from the analysis: user decision 2026-12-02; its only failures (S3) came from visit pressing the checkmarked, on-by-default menu item Freeze Header Columns, which the forest stores without on/off state

## RQ1 · T1 Build cost and size
| App | UNG nodes | UNG edges | Merge nodes | Back edges removed | Forest nodes | Clones | Shared subtrees | Core nodes | Core tokens | Tokens/control | Crawl min | Contexts | Coverage | Config items | Manual h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pages | 1645 | 1741 | 24 | 0 | 1752 | 125 | 1 | 1449 | 17379 | 11.99 | 35.2 | 2 | 62.2% | 9 + 34 shared | not timed |
| pages (unfiltered) | 1894 | 2977 | 146 | 0 | 3332 | 1384 | 19 | 3304 | 59992 | 18.16 | 25.0 | 1 | 91.2% | 9 + 34 shared | not timed |
| numbers | 1601 | 1731 | 116 | 0 | 1867 | 489 | 4 | 1449 | 20551 | 14.18 | 73.5 | 2 | 51.4% | 10 + 34 shared | 0.2 |
| numbers (unfiltered) | 2896 | 4679 | 467 | 0 | 5235 | 2374 | 23 | 5196 | 93758 | 18.04 | 73.5 | 2 | 92.9% | 10 + 34 shared | 0.2 |
| keynote | 1123 | 1675 | 177 | 0 | 2138 | 1289 | 10 | 1512 | 24102 | 15.94 | 55.2 | 2 | 83.0% | 12 + 34 shared | not timed |
| calculator | not crawled | – | – | – | – | – | – | – | – | – | – | – | – | – | – |

| App | Controls observed | Blocked | Click candidates | Unexplored (budget) | Full resets | Controls with AX errors | Unreachable dropped |
|---|---|---|---|---|---|---|---|
| pages | 2643 | 227 | 50 | 0 | 26 | 29 | 771 |
| pages (unfiltered) | 2077 | 183 | 50 | 14 | 20 | 27 | 0 |
| numbers | 3117 | 896 | 153 | 0 | 67 | 11 | 621 |
| numbers (unfiltered) | 3117 | 221 | 153 | 0 | 67 | 11 | 0 |
| keynote | 1353 | 231 | 88 | 0 | 111 | 8 | 0 |

| App | Context | Minutes | Probes | Reveals | Candidates | Unexplored | Escape | Close | Undo | Reselect | Cmd+Z | Relaunch | Errors | Fatal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pages | text | 25.0 | 276 | 164 | 50 | 14 | 73 | 32 | 67 | 185 | 179 | 20 | 1 |  |
| pages | text (resumed) | 10.2 | 117 | 51 | 50 | 0 | 36 | 58 | 26 | 20 | 35 | 6 | 7 |  |
| numbers | cell | 41.9 | 544 | 310 | 83 | 0 | 110 | 59 | 220 | 188 | 109 | 39 | 7 |  |
| numbers | shape | 31.6 | 429 | 188 | 70 | 0 | 47 | 41 | 107 | 221 | 195 | 28 | 8 |  |
| keynote | slide | 29.5 | 371 | 143 | 44 | 0 | 54 | 148 | 110 | 77 | 259 | 62 | 4 |  |
| keynote | shape | 25.6 | 312 | 118 | 44 | 0 | 46 | 93 | 114 | 75 | 206 | 49 | 9 |  |

## RQ1 · T2 Stability
| App | Condition | IDs unchanged | Nodes added | Nodes removed | Replay reached | Replay rate |
|---|---|---|---|---|---|---|
| keynote | language | 87.2% | 72 | 73 | 6/20 | 30.0% |
| keynote | relaunch | 100.0% | 0 | 0 | 13/20 | 65.0% |
| keynote | resize | 100.0% | 2 | 0 | 13/20 | 65.0% |
| numbers | language | 78.8% | 139 | 141 | 3/20 | 15.0% |
| numbers | relaunch | 100.0% | 0 | 0 | 15/20 | 75.0% |
| numbers | resize | 100.0% | 0 | 0 | 14/20 | 70.0% |
| pages | language | 69.6% | 228 | 230 | 5/20 | 25.0% |
| pages | relaunch | 100.0% | 0 | 0 | 12/20 | 60.0% |
| pages | resize | 100.0% | 0 | 0 | 12/20 | 60.0% |

## RQ2 · T3 Results across interfaces and models (paper Table 3)
SR over all runs; Steps, Time, Tokens and $/task over successful runs only.

| Interface | Knowledge | Model | SR | Steps | Time (s) | Tokens/task | $/task (succ.) | $/run (all) | Harness errors |
|---|---|---|---|---|---|---|---|---|---|
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (18/18) | 10.39 | 56.7 | 80172 | 0.0767 | 0.0767 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (18/18) | 6.56 | 40.9 | 57139 | 0.0533 | 0.0533 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 94.4% (17/18) | 8.59 | 33.5 | 65024 | 0.0067 | 0.0066 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6 Luna (medium) | 100.0% (18/18) | 7.22 | 37.2 | 64716 | 0.0065 | 0.0065 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI | GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| GPT-6 Luna (medium) | 17 | 5.59 | – | – | 4.24 |
| GPT-6.1 Terra (medium) | 18 | 7.39 | – | – | 3.56 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 2/18 | 11.1% |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 1/18 | 5.6% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 150 | 8666 | 2775 | 0 | 1478 | 4073 | 246 | 0 | 32.7% | 4.4 |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 82 | 10905 | 3870 | 723 | 1906 | 3947 | 252 | 115 | 35.2% | 4.6 |
| GPT-6 Luna (medium) | GUI-only | 115 | 8725 | 2775 | 0 | 1642 | 4023 | 189 | 0 | 32.3% | 2.7 |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 91 | 10983 | 3871 | 737 | 1861 | 4002 | 311 | 108 | 35.1% | 3.5 |

- GPT-6 Luna (medium): GUI+DMI (retrieved) adds 2258 prompt tokens per AppAgent call over GUI-only; 32.6% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI (retrieved) adds 2239 prompt tokens per AppAgent call over GUI-only; 32.3% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 56 | 104 | 103 | 0.00 | 0 | 1 | 2.12 | 2.17 |

Command failures by code: PARSE_ERROR: 1
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 81 of 162 (50.0%)
State/observation interface calls: set_toggle_state ok: 5
GUI+DMI (retrieved) runs that called `visit` (GPT-6 Luna (medium)): 18 of 18 (100.0%); called `search_controls`: 6
GUI+DMI (retrieved) runs that called `visit` (GPT-6.1 Terra (medium)): 18 of 18 (100.0%); called `search_controls`: 7

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI+DMI (retrieved) | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| keynote_ms_fade | multi-surface | 1/1 (27.0) | 1/1 (6.0) | 1/1 (9.0) | 1/1 (13.0) |
| keynote_ms_layout | multi-surface | 1/1 (7.0) | 1/1 (8.0) | 1/1 (12.0) | 1/1 (8.0) |
| keynote_ms_loop | multi-surface | 1/1 (6.0) | 1/1 (9.0) | 1/1 (7.0) | 1/1 (9.0) |
| keynote_ms_numbers | multi-surface | 1/1 (22.0) | 1/1 (7.0) | 1/1 (7.0) | 1/1 (8.0) |
| keynote_ms_show | multi-surface | 1/1 (16.0) | 1/1 (5.0) | 1/1 (7.0) | 1/1 (6.0) |
| keynote_ms_textstyle | multi-surface | 1/1 (7.0) | 1/1 (7.0) | 1/1 (10.0) | 1/1 (7.0) |
| numbers_ms_headcols | multi-surface | 1/1 (7.0) | 1/1 (6.0) | 1/1 (8.0) | 1/1 (8.0) |
| numbers_ms_layout | multi-surface | 1/1 (9.0) | 1/1 (4.0) | 1/1 (9.0) | 1/1 (4.0) |
| numbers_ms_mixed | multi-surface | 1/1 (7.0) | 1/1 (7.0) | 0/1 | 1/1 (7.0) |
| numbers_ms_percent | multi-surface | 1/1 (8.0) | 1/1 (7.0) | 1/1 (8.0) | 1/1 (5.0) |
| numbers_ms_price | multi-surface | 1/1 (8.0) | 1/1 (4.0) | 1/1 (8.0) | 1/1 (5.0) |
| numbers_ms_units | multi-surface | 1/1 (8.0) | 1/1 (8.0) | 1/1 (9.0) | 1/1 (7.0) |
| pages_ms_all | multi-surface | 1/1 (9.0) | 1/1 (6.0) | 1/1 (10.0) | 1/1 (7.0) |
| pages_ms_body | multi-surface | 1/1 (9.0) | 1/1 (6.0) | 1/1 (8.0) | 1/1 (5.0) |
| pages_ms_heading | multi-surface | 1/1 (8.0) | 1/1 (5.0) | 1/1 (6.0) | 1/1 (5.0) |
| pages_ms_mixed | multi-surface | 1/1 (11.0) | 1/1 (9.0) | 1/1 (11.0) | 1/1 (13.0) |
| pages_ms_note | multi-surface | 1/1 (9.0) | 1/1 (6.0) | 1/1 (9.0) | 1/1 (7.0) |
| pages_ms_title | multi-surface | 1/1 (9.0) | 1/1 (8.0) | 1/1 (8.0) | 1/1 (6.0) |

## E1 Example trajectory (paper Table 1)
_No task solved by both GUI-only and GUI+DMI yet._

## D1 State and observation interfaces on macOS AX (paper Table 2)
| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |

Observed outcomes: set_toggle_state ok: 5
