# MacDMI results (sweeps: pilot1; 6 runs)

## RQ1 · T1 Build cost and size
| App | UNG nodes | UNG edges | Merge nodes | Back edges removed | Forest nodes | Clones | Shared subtrees | Core nodes | Core tokens | Tokens/control | Crawl min | Contexts | Coverage | Manual h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pages | 1723 | 1820 | 25 | 0 | 1831 | 127 | 1 | 1528 | 18715 | 12.25 | 35.2 | 2 | 65.2% | 0.0 |
| pages (unfiltered) | 1894 | 2977 | 146 | 0 | 3332 | 1384 | 19 | 3304 | 59992 | 18.16 | 25.0 | 1 | 91.2% | 0.0 |
| numbers | 1608 | 1782 | 156 | 0 | 2101 | 916 | 5 | 1908 | 26575 | 13.93 | 73.5 | 2 | 51.6% | 0.0 |
| numbers (unfiltered) | 2896 | 4679 | 467 | 0 | 5235 | 2374 | 23 | 5196 | 93758 | 18.04 | 73.5 | 2 | 92.9% | 0.0 |
| keynote | 1123 | 1703 | 205 | 0 | 2192 | 1392 | 11 | 1566 | 24843 | 15.86 | 55.2 | 2 | 83.0% | 0.0 |
| calculator | not crawled | – | – | – | – | – | – | – | – | – | – | – | – | – |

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
_No stability experiment results yet (`python -m macdmi.model.stability`)._

## RQ2 · T3 Results across interfaces and models (paper Table 3)
SR over all runs; Steps, Time, Tokens and $/task over successful runs only.

| Interface | Knowledge | Model | SR | Steps | Time (s) | Tokens/task | $/task (succ.) | $/run (all) | Harness errors |
|---|---|---|---|---|---|---|---|---|---|
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (2/2) | 5.00 | 27.7 | 26694 | 0.0330 | 0.0330 | 0 |
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (2/2) | 4.50 | 25.0 | 85330 | 0.0620 | 0.0620 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 100.0% (1/1) | 5.00 | 19.8 | 26011 | 0.0034 | 0.0034 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 100.0% (1/1) | 7.00 | 31.9 | 169442 | 0.0093 | 0.0093 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI |
|---|---|---|---|---|
| GPT-6 Luna (medium) | 1 | 2.00 | – | 4.00 |
| GPT-6.1 Terra (medium) | 2 | 2.00 | – | 1.50 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Successful GUI+DMI runs in 4 calls | Share |
|---|---|---|
| GPT-6.1 Terra (medium) | 1/2 | 50.0% |
| GPT-6 Luna (medium) | 0/1 | 0.0% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 6 | 6527 | 927 | 0 | 1707 | 3726 | 85 | 0 | 10.2% | 4.8 |
| GPT-6.1 Terra (medium) | GUI+DMI | 5 | 31261 | 1783 | 23431 | 2056 | 3699 | 101 | 114 | 47.7% | 4.7 |
| GPT-6 Luna (medium) | GUI-only | 3 | 6164 | 928 | 0 | 1332 | 3748 | 70 | 0 | 10.4% | 3.4 |
| GPT-6 Luna (medium) | GUI+DMI | 5 | 32252 | 2084 | 24843 | 1157 | 3936 | 153 | 14 | 66.5% | 4.2 |

- GPT-6.1 Terra (medium): GUI+DMI adds 24734 prompt tokens per AppAgent call over GUI-only; 94.7% of that is the navigation topology.
- GPT-6 Luna (medium): GUI+DMI adds 26088 prompt tokens per AppAgent call over GUI-only; 95.2% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 3 | 3 | 3 | 0.00 | 0 | 0 | 2.00 | 2.03 |

Command failures by code: none
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs: 6 of 11 (54.5%)
State/observation interface calls: select_controls VERIFY_FAILED: 2

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI+DMI | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI |
|---|---|---|---|---|---|
| keynote_duplicate_last2 | multi-step | – | – | 1/1 (5.0) | 1/1 (7.0) |
| numbers_popup | deep-navigation | 1/1 (6.0) | 1/1 (5.0) | – | – |
| pages_blank_page | stateful | 1/1 (4.0) | 1/1 (4.0) | – | – |

## E1 Example trajectory (paper Table 1)
Task `keynote_duplicate_last2`
- **GUI-only** (5 LLM calls): keyboard_input(, {"keys": "shift+up"}) → click_input(C, {"button": "left", "double": false}) → keyboard_input(, {"keys": "shift+down"}) → keyboard_input(, {"keys": "cmd+d"})
- **GUI+DMI** (7 LLM calls): select_controls() → select_controls() → click_input(C, {"button": "left", "double": false}) → keyboard_input(, {"keys": "shift+down"}) → visit([{"id": 287}])

## D1 State and observation interfaces on macOS AX (paper Table 2)
| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |

Observed outcomes: select_controls VERIFY_FAILED: 2
