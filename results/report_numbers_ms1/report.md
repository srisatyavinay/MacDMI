# MacDMI results (sweeps: numbers_ms1; 24 runs)

## RQ1 · T1 Build cost and size
| App | UNG nodes | UNG edges | Merge nodes | Back edges removed | Forest nodes | Clones | Shared subtrees | Core nodes | Core tokens | Tokens/control | Crawl min | Contexts | Coverage | Config items | Manual h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pages | 1723 | 1820 | 25 | 0 | 1831 | 127 | 1 | 1528 | 18715 | 12.25 | 35.2 | 2 | 65.2% | 9 + 31 shared | not timed |
| pages (unfiltered) | 1894 | 2977 | 146 | 0 | 3332 | 1384 | 19 | 3304 | 59992 | 18.16 | 25.0 | 1 | 91.2% | 9 + 31 shared | not timed |
| numbers | 1608 | 1782 | 156 | 0 | 2101 | 916 | 5 | 1908 | 26575 | 13.93 | 73.5 | 2 | 51.6% | 10 + 31 shared | not timed |
| numbers (unfiltered) | 2896 | 4679 | 467 | 0 | 5235 | 2374 | 23 | 5196 | 93758 | 18.04 | 73.5 | 2 | 92.9% | 10 + 31 shared | not timed |
| keynote | 1123 | 1703 | 205 | 0 | 2192 | 1392 | 11 | 1566 | 24843 | 15.86 | 55.2 | 2 | 83.0% | 12 + 31 shared | not timed |
| calculator | not crawled | – | – | – | – | – | – | – | – | – | – | – | – | – | – |

| App | Controls observed | Blocked | Click candidates | Unexplored (budget) | Full resets | Controls with AX errors | Unreachable dropped |
|---|---|---|---|---|---|---|---|
| pages | 2643 | 227 | 50 | 0 | 26 | 29 | 694 |
| pages (unfiltered) | 2077 | 183 | 50 | 14 | 20 | 27 | 0 |
| numbers | 3117 | 896 | 153 | 0 | 67 | 11 | 614 |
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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (6/6) | 8.50 | 40.7 | 66140 | 0.0645 | 0.0645 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (6/6) | 8.33 | 58.1 | 81672 | 0.0778 | 0.0778 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 83.3% (5/6) | 8.00 | 28.2 | 61825 | 0.0063 | 0.0066 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6 Luna (medium) | 83.3% (5/6) | 11.60 | 76.4 | 130688 | 0.0137 | 0.0131 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI | GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| GPT-6 Luna (medium) | 4 | 5.50 | – | – | 9.00 |
| GPT-6.1 Terra (medium) | 6 | 5.50 | – | – | 5.33 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 1/6 | 16.7% |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 1/5 | 20.0% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 39 | 9073 | 2775 | 0 | 2313 | 3733 | 159 | 0 | 31.3% | 3.8 |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 37 | 11909 | 3869 | 793 | 2775 | 3741 | 359 | 279 | 32.4% | 5.6 |
| GPT-6 Luna (medium) | GUI-only | 37 | 9068 | 2775 | 0 | 2304 | 3721 | 176 | 0 | 31.2% | 2.8 |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 54 | 12518 | 3869 | 899 | 2785 | 3806 | 778 | 288 | 31.3% | 4.9 |

- GPT-6 Luna (medium): GUI+DMI (retrieved) adds 3450 prompt tokens per AppAgent call over GUI-only; 26.1% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI (retrieved) adds 2836 prompt tokens per AppAgent call over GUI-only; 28.0% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 25 | 47 | 45 | 0.17 | 0 | 0 | 2.62 | 2.50 |

Command failures by code: NOT_ENABLED: 1, TIMEOUT: 1
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 84 of 126 (66.7%)
State/observation interface calls: set_toggle_state ok: 3, select_controls AX_ERROR: 3, select_controls VERIFY_FAILED: 1
GUI+DMI (retrieved) runs that called `visit` (GPT-6 Luna (medium)): 5 of 6 (83.3%); called `search_controls`: 4
GUI+DMI (retrieved) runs that called `visit` (GPT-6.1 Terra (medium)): 6 of 6 (100.0%); called `search_controls`: 4

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI+DMI (retrieved) | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| numbers_ms_header | multi-surface | 1/1 (5.0) | 1/1 (6.0) | 1/1 (6.0) | 0/1 |
| numbers_ms_layout | multi-surface | 1/1 (9.0) | 1/1 (4.0) | 1/1 (9.0) | 1/1 (4.0) |
| numbers_ms_mixed | multi-surface | 1/1 (13.0) | 1/1 (14.0) | 0/1 | 1/1 (10.0) |
| numbers_ms_percent | multi-surface | 1/1 (8.0) | 1/1 (12.0) | 1/1 (8.0) | 1/1 (8.0) |
| numbers_ms_price | multi-surface | 1/1 (8.0) | 1/1 (7.0) | 1/1 (8.0) | 1/1 (28.0) |
| numbers_ms_units | multi-surface | 1/1 (8.0) | 1/1 (7.0) | 1/1 (9.0) | 1/1 (8.0) |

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

Observed outcomes: set_toggle_state ok: 3, select_controls AX_ERROR: 3, select_controls VERIFY_FAILED: 1
