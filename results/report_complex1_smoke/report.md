# MacDMI results (sweeps: complex1; 48 runs)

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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (12/12) | 8.17 | 34.0 | 60866 | 0.0587 | 0.0587 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (12/12) | 7.92 | 36.9 | 72266 | 0.0669 | 0.0669 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 91.7% (11/12) | 10.09 | 42.9 | 80137 | 0.0084 | 0.0104 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6 Luna (medium) | 83.3% (10/12) | 8.90 | 43.2 | 83136 | 0.0083 | 0.0135 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI | GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| GPT-6 Luna (medium) | 9 | 4.00 | – | – | 3.67 |
| GPT-6.1 Terra (medium) | 12 | 5.17 | – | – | 4.92 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 0/12 | 0.0% |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 1/10 | 10.0% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 74 | 8648 | 2775 | 0 | 1350 | 4281 | 162 | 0 | 32.4% | 3.3 |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 70 | 10984 | 3870 | 809 | 1514 | 4258 | 418 | 30 | 35.2% | 3.6 |
| GPT-6 Luna (medium) | GUI-only | 113 | 9001 | 2775 | 0 | 1347 | 4350 | 434 | 0 | 31.7% | 3.7 |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 122 | 11526 | 3870 | 806 | 1502 | 4373 | 808 | 29 | 34.1% | 5.3 |

- GPT-6 Luna (medium): GUI+DMI (retrieved) adds 2525 prompt tokens per AppAgent call over GUI-only; 31.9% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI (retrieved) adds 2336 prompt tokens per AppAgent call over GUI-only; 34.6% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 45 | 65 | 52 | 0.00 | 0 | 0 | 1.86 | 1.57 |

Command failures by code: NOT_ENABLED: 11, NOT_FOUND: 2
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 112 of 195 (57.4%)
State/observation interface calls: select_paragraphs ok: 8, set_toggle_state VERIFY_FAILED: 2, select_lines OUT_OF_RANGE: 2, select_lines ok: 2, set_texts ok: 1, set_texts VERIFY_FAILED: 1, set_scrollbar_pos ok: 1
GUI+DMI (retrieved) runs that called `visit` (GPT-6 Luna (medium)): 10 of 12 (83.3%); called `search_controls`: 4
GUI+DMI (retrieved) runs that called `visit` (GPT-6.1 Terra (medium)): 11 of 12 (91.7%); called `search_controls`: 9

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI+DMI (retrieved) | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| keynote_ms_geometry | multi-surface | 1/1 (5.0) | 1/1 (5.0) | 1/1 (5.0) | 1/1 (5.0) |
| keynote_ms_mixed | multi-surface | 1/1 (6.0) | 1/1 (6.0) | 1/1 (6.0) | 1/1 (6.0) |
| keynote_ms_playback | multi-surface | 1/1 (5.0) | 1/1 (5.0) | 1/1 (5.0) | 1/1 (4.0) |
| keynote_ms_style | multi-surface | 1/1 (6.0) | 1/1 (6.0) | 1/1 (6.0) | 1/1 (6.0) |
| keynote_ms_text | multi-surface | 1/1 (6.0) | 1/1 (6.0) | 1/1 (8.0) | 1/1 (14.0) |
| keynote_ms_textgeo | multi-surface | 1/1 (6.0) | 1/1 (7.0) | 1/1 (7.0) | 1/1 (7.0) |
| pages_ms_all | multi-surface | 1/1 (9.0) | 1/1 (6.0) | 1/1 (10.0) | 1/1 (8.0) |
| pages_ms_body | multi-surface | 1/1 (9.0) | 1/1 (5.0) | 1/1 (8.0) | 1/1 (5.0) |
| pages_ms_heading | multi-surface | 1/1 (7.0) | 1/1 (6.0) | 1/1 (8.0) | 1/1 (5.0) |
| pages_ms_mixed | multi-surface | 1/1 (13.0) | 1/1 (20.0) | 1/1 (19.0) | 0/1 |
| pages_ms_note | multi-surface | 1/1 (13.0) | 1/1 (10.0) | 1/1 (29.0) | 0/1 |
| pages_ms_title | multi-surface | 1/1 (13.0) | 1/1 (13.0) | 0/1 | 1/1 (29.0) |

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

Observed outcomes: select_paragraphs ok: 8, set_toggle_state VERIFY_FAILED: 2, select_lines OUT_OF_RANGE: 2, select_lines ok: 2, set_texts ok: 1, set_texts VERIFY_FAILED: 1, set_scrollbar_pos ok: 1
