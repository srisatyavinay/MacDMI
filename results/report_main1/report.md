# MacDMI results (sweeps: main1; 147 runs)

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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (57/57) | 5.88 | 29.1 | 31323 | 0.0354 | 0.0354 | 0 |
| GUI-only | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (19/19) | 5.84 | 28.2 | 123556 | 0.0440 | 0.0440 | 0 |
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (57/57) | 5.77 | 29.7 | 125010 | 0.0427 | 0.0427 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 100.0% (7/7) | 6.86 | 29.0 | 41070 | 0.0052 | 0.0052 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 100.0% (7/7) | 6.00 | 21.6 | 134162 | 0.0065 | 0.0065 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI |
|---|---|---|---|---|
| GPT-6 Luna (medium) | 7 | 3.86 | – | 3.00 |
| GPT-6.1 Terra (medium) | 19 | 2.88 | 2.84 | 2.77 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI | 7/57 | 12.3% |
| GPT-6 Luna (medium) | GUI+DMI | 2/7 | 28.6% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 218 | 6287 | 927 | 0 | 1423 | 3765 | 100 | 0 | 17.5% | 4.1 |
| GPT-6.1 Terra (medium) | GUI-only + Nav.forest | 73 | 30319 | 1290 | 23721 | 1385 | 3757 | 98 | 0 | 79.2% | 4.1 |
| GPT-6.1 Terra (medium) | GUI+DMI | 215 | 31228 | 1894 | 23546 | 1551 | 3807 | 144 | 49 | 81.3% | 4.5 |
| GPT-6 Luna (medium) | GUI-only | 34 | 6741 | 927 | 0 | 1478 | 4063 | 195 | 0 | 13.9% | 3.6 |
| GPT-6 Luna (medium) | GUI+DMI | 28 | 31614 | 1869 | 23834 | 1554 | 3895 | 129 | 76 | 72.4% | 3.0 |

- GPT-6 Luna (medium): GUI+DMI adds 24874 prompt tokens per AppAgent call over GUI-only; 95.8% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI adds 24941 prompt tokens per AppAgent call over GUI-only; 94.4% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 48 | 54 | 53 | 0.00 | 1 | 0 | 1.78 | 1.87 |

Command failures by code: NOT_FOUND: 1
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 174 of 242 (71.9%)
State/observation interface calls: select_paragraphs ok: 7, select_controls VERIFY_FAILED: 4, select_controls AX_ERROR: 1
GUI+DMI runs that called `visit` (GPT-6 Luna (medium)): 3 of 7 (42.9%)
GUI+DMI runs that called `visit` (GPT-6.1 Terra (medium)): 43 of 57 (75.4%)

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI-only + Nav.forest | GPT-6.1 Terra (medium) GUI+DMI | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI |
|---|---|---|---|---|---|---|
| keynote_dissolve | deep-navigation | 3/3 (6.0) | 1/1 (6.0) | 3/3 (6.3) | 1/1 (7.0) | 1/1 (7.0) |
| keynote_duplicate_last2 | multi-step | 3/3 (4.3) | 1/1 (4.0) | 3/3 (6.0) | 1/1 (4.0) | 1/1 (5.0) |
| keynote_new_slide | single-step | 3/3 (5.0) | 1/1 (5.0) | 3/3 (5.0) | – | – |
| keynote_portrait | stateful | 3/3 (11.3) | 1/1 (11.0) | 3/3 (11.0) | – | – |
| keynote_title_style | multi-step | 3/3 (5.0) | 1/1 (5.0) | 3/3 (5.3) | – | – |
| keynote_widescreen | stateful | 3/3 (6.0) | 1/1 (6.0) | 3/3 (5.3) | – | – |
| numbers_bold_cell | single-step | 3/3 (5.0) | 1/1 (5.0) | 3/3 (4.7) | – | – |
| numbers_currency | deep-navigation | 3/3 (6.0) | 1/1 (6.0) | 3/3 (5.0) | 1/1 (8.0) | 1/1 (7.0) |
| numbers_popup | deep-navigation | 3/3 (6.0) | 1/1 (6.0) | 3/3 (5.0) | – | – |
| numbers_sort | stateful | 3/3 (5.7) | 1/1 (9.0) | 3/3 (6.3) | – | – |
| numbers_sort_amount | stateful | 3/3 (7.3) | 1/1 (6.0) | 3/3 (6.3) | 1/1 (7.0) | 1/1 (9.0) |
| numbers_total | multi-step | 3/3 (5.0) | 1/1 (5.0) | 3/3 (5.0) | – | – |
| numbers_unique_names | multi-step | 3/3 (4.3) | 1/1 (4.0) | 3/3 (4.7) | – | – |
| pages_blank_page | stateful | 3/3 (4.0) | 1/1 (4.0) | 3/3 (4.3) | – | – |
| pages_bold_title | single-step | 3/3 (4.0) | 1/1 (4.0) | 3/3 (4.0) | 1/1 (4.0) | 1/1 (4.0) |
| pages_font_courier | deep-navigation | 3/3 (6.3) | 1/1 (7.0) | 3/3 (7.3) | – | – |
| pages_font_times | deep-navigation | 3/3 (6.0) | 1/1 (8.0) | 3/3 (6.0) | 1/1 (7.0) | 1/1 (6.0) |
| pages_size_24 | stateful | 3/3 (4.7) | 1/1 (5.0) | 3/3 (5.0) | 1/1 (11.0) | 1/1 (4.0) |
| pages_title_style | multi-step | 3/3 (9.7) | 1/1 (5.0) | 3/3 (7.0) | – | – |

## E1 Example trajectory (paper Table 1)
Task `pages_title_style` (GPT-6.1 Terra (medium); runs `pages_title_style__s1__terra__r0`, `pages_title_style__s3__terra__r0`)
- **GUI-only** (10 LLM calls): click_input(A, {"button": "left"}) → keyboard_input(, {"keys": "cmd+up"}) → keyboard_input(, {"keys": "shift+cmd+right"}) → set_edit_text(N, {"text": "20"}) → keyboard_input(, {"keys": "return"}) → click_input(P, {"button": "left"}) → click_input(X, {"button": "left"}) → click_input(K, {"button": "left"}) → click_input(Y, {"button": "left"}) → click_input(P, {"button": "left"})
- **GUI+DMI** (7 LLM calls): select_paragraphs(A, {"start": 1, "end": 1}) → visit([{"id": 346, "text": "20"}, {"id": 348}]) → click_input(Y, {"button": "left"}) → click_input(AA, {"button": "left"})

## D1 State and observation interfaces on macOS AX (paper Table 2)
| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |

Observed outcomes: select_paragraphs ok: 7, select_controls VERIFY_FAILED: 4, select_controls AX_ERROR: 1
