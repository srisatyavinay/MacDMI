# MacDMI results (sweeps: final/simple; 192 runs)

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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (24/24) | 6.17 | 35.4 | 40878 | 0.0405 | 0.0405 | 0 |
| GUI-only | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (24/24) | 5.50 | 32.6 | 109832 | 0.0442 | 0.0442 | 0 |
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (24/24) | 5.88 | 34.8 | 123783 | 0.0517 | 0.0517 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (24/24) | 6.04 | 32.7 | 48985 | 0.0444 | 0.0444 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 100.0% (24/24) | 7.08 | 31.1 | 50543 | 0.0053 | 0.0053 | 0 |
| GUI-only | Nav.forest | GPT-6 Luna (medium) | 100.0% (24/24) | 6.79 | 29.6 | 146132 | 0.0065 | 0.0065 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 95.8% (23/24) | 6.74 | 29.3 | 149519 | 0.0069 | 0.0068 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6 Luna (medium) | 100.0% (24/24) | 6.04 | 28.4 | 49000 | 0.0047 | 0.0047 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI | GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| GPT-6 Luna (medium) | 12 | 4.08 | 3.79 | 3.71 | 3.04 |
| GPT-6.1 Terra (medium) | 12 | 3.17 | 2.50 | 2.88 | 3.04 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI | 3/24 | 12.5% |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 3/24 | 12.5% |
| GPT-6 Luna (medium) | GUI+DMI | 5/23 | 21.7% |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 5/24 | 20.8% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 97 | 8253 | 2775 | 0 | 1438 | 3867 | 104 | 0 | 32.3% | 4.4 |
| GPT-6.1 Terra (medium) | GUI-only + Nav.forest | 84 | 29391 | 3122 | 20828 | 1490 | 3805 | 79 | 0 | 75.7% | 4.9 |
| GPT-6.1 Terra (medium) | GUI+DMI | 92 | 30368 | 3925 | 20468 | 1559 | 3899 | 199 | 57 | 75.1% | 5.3 |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 97 | 10330 | 3870 | 658 | 1562 | 3912 | 177 | 62 | 36.7% | 4.5 |
| GPT-6 Luna (medium) | GUI-only | 121 | 8387 | 2775 | 0 | 1433 | 3889 | 213 | 0 | 32.9% | 3.5 |
| GPT-6 Luna (medium) | GUI-only + Nav.forest | 115 | 28815 | 3098 | 20181 | 1413 | 3853 | 196 | 0 | 76.7% | 3.5 |
| GPT-6 Luna (medium) | GUI+DMI | 112 | 30224 | 3910 | 20369 | 1539 | 3948 | 225 | 66 | 76.0% | 3.5 |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 96 | 10260 | 3870 | 608 | 1532 | 3921 | 192 | 65 | 36.3% | 3.7 |

- GPT-6 Luna (medium): GUI+DMI adds 21836 prompt tokens per AppAgent call over GUI-only; 93.3% of that is the navigation topology.
- GPT-6 Luna (medium): GUI+DMI (retrieved) adds 1872 prompt tokens per AppAgent call over GUI-only; 32.5% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI adds 22115 prompt tokens per AppAgent call over GUI-only; 92.6% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI (retrieved) adds 2077 prompt tokens per AppAgent call over GUI-only; 31.7% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
| Interface | Category | Subcategory | Failures | Share | Category total | Example runs |
|---|---|---|---|---|---|---|
| GUI+DMI | mechanism | composite_interaction | 1 | 100.0% | 1/1 | keynote_title_style__s3__luna__r1 |

**1 of 1 labels are not yet confirmed by a person** (judge proposal, or reviewed by an AI assistant with human confirmation pending; see `labeller` in failure_labels.csv).

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 79 | 85 | 79 | 0.08 | 0 | 0 | 1.84 | 2.05 |

Command failures by code: PARSE_ERROR: 5, TIMEOUT: 1
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 251 of 375 (66.9%)
State/observation interface calls: select_paragraphs ok: 13, select_lines ok: 4, select_controls AX_ERROR: 4, set_toggle_state ok: 3
GUI+DMI runs that called `visit` (GPT-6 Luna (medium)): 13 of 24 (54.2%)
GUI+DMI (retrieved) runs that called `visit` (GPT-6 Luna (medium)): 21 of 24 (87.5%); called `search_controls`: 1
GUI+DMI runs that called `visit` (GPT-6.1 Terra (medium)): 19 of 24 (79.2%)
GUI+DMI (retrieved) runs that called `visit` (GPT-6.1 Terra (medium)): 20 of 24 (83.3%); called `search_controls`: 7

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI-only + Nav.forest | GPT-6.1 Terra (medium) GUI+DMI | GPT-6.1 Terra (medium) GUI+DMI (retrieved) | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI-only + Nav.forest | GPT-6 Luna (medium) GUI+DMI | GPT-6 Luna (medium) GUI+DMI (retrieved) |
|---|---|---|---|---|---|---|---|---|---|
| keynote_dissolve | deep-navigation | 2/2 (6.0) | 2/2 (6.0) | 2/2 (8.0) | 2/2 (6.5) | 2/2 (6.5) | 2/2 (7.0) | 2/2 (7.0) | 2/2 (6.0) |
| keynote_new_slide | single-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.5) | 2/2 (4.5) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.0) | 2/2 (4.0) |
| keynote_title_style | multi-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (6.0) | 2/2 (7.0) | 2/2 (5.0) | 1/2 (6.0) | 2/2 (5.0) |
| keynote_widescreen | stateful | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.5) | 2/2 (6.5) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) |
| numbers_bold_cell | single-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.0) | 2/2 (5.0) | 2/2 (4.5) |
| numbers_currency | deep-navigation | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (6.5) | 2/2 (7.0) | 2/2 (8.0) | 2/2 (6.5) |
| numbers_sort | stateful | 2/2 (10.5) | 2/2 (8.0) | 2/2 (6.0) | 2/2 (10.0) | 2/2 (11.0) | 2/2 (10.5) | 2/2 (11.0) | 2/2 (9.0) |
| numbers_total | multi-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.5) | 2/2 (5.0) | 2/2 (5.0) |
| pages_bold_title | single-step | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) |
| pages_font_courier | deep-navigation | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.5) | 2/2 (5.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.0) |
| pages_size_24 | stateful | 2/2 (5.5) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (11.5) | 2/2 (12.5) | 2/2 (4.5) | 2/2 (5.0) |
| pages_title_style | multi-step | 2/2 (11.0) | 2/2 (6.0) | 2/2 (12.0) | 2/2 (10.0) | 2/2 (11.5) | 2/2 (9.0) | 2/2 (14.0) | 2/2 (12.5) |

## E1 Example trajectory (paper Table 1)
Task `pages_title_style` (GPT-6 Luna (medium); runs `pages_title_style__s1__luna__r0`, `pages_title_style__s3__luna__r1`)
- **GUI-only** (13 LLM calls): click_input(D, {"button": "left", "double": false}) → keyboard_input(, {"keys": "cmd+up"}) → keyboard_input(, {"keys": "shift+end"}) → set_edit_text(O, {"text": "20 pt"}) → keyboard_input(, {"keys": "return"}) → click_input(Q, {"button": "left", "double": false}) → click_input(W, {"button": "left", "double": false}) → click_input(A, {"button": "left", "double": false}) → keyboard_input(, {"keys": "cmd+z"}) → keyboard_input(, {"keys": "cmd+z"}) → click_input(D, {"button": "left", "double": false}) → keyboard_input(, {"keys": "cmd+up"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → keyboard_input(, {"keys": "shift+right"}) → set_edit_text(O, {"text": "20 pt"}) → keyboard_input(, {"keys": "return"}) → click_input(Q, {"button": "left", "double": false}) → click_input(W, {"button": "left", "double": false}) → click_input(A, {"button": "left", "double": false}) → click_input(Y, {"button": "left", "double": false}) → click_input(Z, {"button": "left", "double": false}) → click_input(K, {"button": "left", "double": false})
- **GUI+DMI** (8 LLM calls): select_lines(D, {"start": 1, "end": 1}) → set_edit_text(O, {"text": "20 pt"}) → click_input(Q, {"button": "left", "double": false}) → visit([{"id": 455}]) → click_input(Z, {"button": "left", "double": false}) → click_input(K, {"button": "left", "double": false})

## D1 State and observation interfaces on macOS AX (paper Table 2)
| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |

Observed outcomes: select_paragraphs ok: 13, select_lines ok: 4, select_controls AX_ERROR: 4, set_toggle_state ok: 3
