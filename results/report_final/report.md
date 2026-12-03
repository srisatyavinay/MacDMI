# MacDMI results (sweeps: final/complex, final/simple; 480 runs)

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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (60/60) | 8.58 | 51.1 | 63565 | 0.0613 | 0.0613 | 0 |
| GUI-only | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (60/60) | 6.93 | 44.2 | 151367 | 0.0570 | 0.0570 | 0 |
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (60/60) | 5.92 | 42.3 | 127277 | 0.0530 | 0.0530 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (60/60) | 6.37 | 39.0 | 53897 | 0.0492 | 0.0492 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 96.7% (58/60) | 8.36 | 35.5 | 62400 | 0.0064 | 0.0064 | 0 |
| GUI-only | Nav.forest | GPT-6 Luna (medium) | 96.7% (58/60) | 8.17 | 34.9 | 185071 | 0.0079 | 0.0083 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 95.0% (57/60) | 7.12 | 35.1 | 162289 | 0.0074 | 0.0075 | 0 |
| GUI+DMI (retrieved) | Retrieved forest | GPT-6 Luna (medium) | 100.0% (60/60) | 6.58 | 33.4 | 56530 | 0.0055 | 0.0055 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI | GUI+DMI (retrieved) |
|---|---|---|---|---|---|
| GPT-6 Luna (medium) | 28 | 5.39 | 5.16 | 4.09 | 3.57 |
| GPT-6.1 Terra (medium) | 30 | 5.58 | 3.93 | 2.92 | 3.37 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Interface | Successful runs in 4 calls | Share |
|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI+DMI | 9/60 | 15.0% |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 6/60 | 10.0% |
| GPT-6 Luna (medium) | GUI+DMI | 10/57 | 17.5% |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 7/60 | 11.7% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology (S4: retrieved) | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 391 | 8571 | 2775 | 0 | 1465 | 4036 | 209 | 0 | 32.7% | 4.7 |
| GPT-6.1 Terra (medium) | GUI-only + Nav.forest | 296 | 29228 | 3106 | 20401 | 1575 | 3948 | 116 | 0 | 77.2% | 5.2 |
| GPT-6.1 Terra (medium) | GUI+DMI | 233 | 30859 | 3930 | 20545 | 1749 | 3906 | 230 | 89 | 75.3% | 6.1 |
| GPT-6.1 Terra (medium) | GUI+DMI (retrieved) | 261 | 10681 | 3870 | 699 | 1773 | 3932 | 223 | 94 | 35.8% | 4.7 |
| GPT-6 Luna (medium) | GUI-only | 371 | 8626 | 2775 | 0 | 1551 | 3996 | 212 | 0 | 32.5% | 3.2 |
| GPT-6 Luna (medium) | GUI-only + Nav.forest | 383 | 29032 | 3098 | 20088 | 1517 | 4004 | 238 | 0 | 77.5% | 3.3 |
| GPT-6 Luna (medium) | GUI+DMI | 299 | 31131 | 3937 | 20762 | 1728 | 3931 | 349 | 90 | 76.2% | 3.6 |
| GPT-6 Luna (medium) | GUI+DMI (retrieved) | 270 | 10673 | 3870 | 679 | 1758 | 3931 | 254 | 94 | 35.6% | 3.7 |

- GPT-6 Luna (medium): GUI+DMI adds 22506 prompt tokens per AppAgent call over GUI-only; 92.3% of that is the navigation topology.
- GPT-6 Luna (medium): GUI+DMI (retrieved) adds 2047 prompt tokens per AppAgent call over GUI-only; 33.2% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI adds 22288 prompt tokens per AppAgent call over GUI-only; 92.2% of that is the navigation topology.
- GPT-6.1 Terra (medium): GUI+DMI (retrieved) adds 2110 prompt tokens per AppAgent call over GUI-only; 33.1% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
| Interface | Category | Subcategory | Failures | Share | Category total | Example runs |
|---|---|---|---|---|---|---|
| GUI-only | policy | control_semantics | 1 | 50.0% | 2/2 | numbers_ms_mixed__s1__luna__r0 |
| GUI-only | policy | task_semantics | 1 | 50.0% | 2/2 | numbers_ms_mixed__s1__luna__r1 |
| GUI-only + Nav.forest | mechanism | localization_navigation | 1 | 50.0% | 1/2 | pages_ms_body__s2__luna__r0 |
| GUI-only + Nav.forest | policy | task_semantics | 1 | 50.0% | 1/2 | numbers_ms_mixed__s2__luna__r1 |
| GUI+DMI | mechanism | composite_interaction | 3 | 100.0% | 3/3 | keynote_ms_numbers__s3__luna__r0, keynote_ms_numbers__s3__luna__r1, keynote_title_style__s3__luna__r1 |

**7 of 7 labels are not yet confirmed by a person** (judge proposal, or reviewed by Claude Code with human confirmation pending; see `labeller` in failure_labels.csv).

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 311 | 551 | 523 | 0.03 | 0 | 5 | 1.97 | 2.06 |

Command failures by code: PARSE_ERROR: 18, NOT_FOUND: 8, TIMEOUT: 2
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs (S3 and S4): 506 of 950 (53.3%)
State/observation interface calls: set_toggle_state ok: 25, select_paragraphs ok: 14, select_controls AX_ERROR: 6, select_lines ok: 4, set_texts ok: 3
GUI+DMI runs that called `visit` (GPT-6 Luna (medium)): 48 of 60 (80.0%)
GUI+DMI (retrieved) runs that called `visit` (GPT-6 Luna (medium)): 56 of 60 (93.3%); called `search_controls`: 12
GUI+DMI runs that called `visit` (GPT-6.1 Terra (medium)): 55 of 60 (91.7%)
GUI+DMI (retrieved) runs that called `visit` (GPT-6.1 Terra (medium)): 56 of 60 (93.3%); called `search_controls`: 24

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6.1 Terra (medium) GUI-only | GPT-6.1 Terra (medium) GUI-only + Nav.forest | GPT-6.1 Terra (medium) GUI+DMI | GPT-6.1 Terra (medium) GUI+DMI (retrieved) | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI-only + Nav.forest | GPT-6 Luna (medium) GUI+DMI | GPT-6 Luna (medium) GUI+DMI (retrieved) |
|---|---|---|---|---|---|---|---|---|---|
| keynote_dissolve | deep-navigation | 2/2 (6.0) | 2/2 (6.0) | 2/2 (8.0) | 2/2 (6.5) | 2/2 (6.5) | 2/2 (7.0) | 2/2 (7.0) | 2/2 (6.0) |
| keynote_ms_fade | multi-surface | 2/2 (27.0) | 2/2 (7.0) | 2/2 (5.5) | 2/2 (6.0) | 2/2 (12.5) | 2/2 (9.0) | 2/2 (6.5) | 2/2 (10.0) |
| keynote_ms_layout | multi-surface | 2/2 (7.0) | 2/2 (7.0) | 2/2 (6.0) | 2/2 (8.0) | 2/2 (13.0) | 2/2 (7.5) | 2/2 (13.0) | 2/2 (10.5) |
| keynote_ms_loop | multi-surface | 2/2 (6.0) | 2/2 (6.0) | 2/2 (7.5) | 2/2 (8.5) | 2/2 (7.0) | 2/2 (9.5) | 2/2 (11.0) | 2/2 (8.5) |
| keynote_ms_numbers | multi-surface | 2/2 (19.5) | 2/2 (6.5) | 2/2 (6.0) | 2/2 (7.0) | 2/2 (7.5) | 2/2 (8.0) | 0/2 | 2/2 (6.5) |
| keynote_ms_show | multi-surface | 2/2 (15.5) | 2/2 (6.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (9.0) | 2/2 (6.5) | 2/2 (6.0) | 2/2 (6.0) |
| keynote_ms_textstyle | multi-surface | 2/2 (6.5) | 2/2 (7.5) | 2/2 (7.5) | 2/2 (7.0) | 2/2 (8.5) | 2/2 (9.0) | 2/2 (9.5) | 2/2 (7.0) |
| keynote_new_slide | single-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.5) | 2/2 (4.5) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.0) | 2/2 (4.0) |
| keynote_title_style | multi-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (6.0) | 2/2 (7.0) | 2/2 (5.0) | 1/2 (6.0) | 2/2 (5.0) |
| keynote_widescreen | stateful | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.5) | 2/2 (6.5) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) |
| numbers_bold_cell | single-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (4.0) | 2/2 (5.0) | 2/2 (4.5) |
| numbers_currency | deep-navigation | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (6.5) | 2/2 (7.0) | 2/2 (8.0) | 2/2 (6.5) |
| numbers_ms_headcols | multi-surface | 2/2 (7.0) | 2/2 (7.0) | 2/2 (6.0) | 2/2 (6.5) | 2/2 (8.0) | 2/2 (7.5) | 2/2 (9.5) | 2/2 (7.5) |
| numbers_ms_layout | multi-surface | 2/2 (9.0) | 2/2 (9.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (9.0) | 2/2 (9.0) | 2/2 (4.0) | 2/2 (4.0) |
| numbers_ms_mixed | multi-surface | 2/2 (7.0) | 2/2 (8.0) | 2/2 (6.5) | 2/2 (7.0) | 0/2 | 1/2 (12.0) | 2/2 (7.5) | 2/2 (7.0) |
| numbers_ms_percent | multi-surface | 2/2 (8.0) | 2/2 (8.0) | 2/2 (4.0) | 2/2 (6.0) | 2/2 (8.0) | 2/2 (8.0) | 2/2 (5.5) | 2/2 (5.0) |
| numbers_ms_price | multi-surface | 2/2 (8.0) | 2/2 (8.0) | 2/2 (4.0) | 2/2 (5.0) | 2/2 (8.0) | 2/2 (8.0) | 2/2 (5.0) | 2/2 (5.0) |
| numbers_ms_units | multi-surface | 2/2 (8.0) | 2/2 (8.0) | 2/2 (6.0) | 2/2 (6.5) | 2/2 (10.0) | 2/2 (8.0) | 2/2 (4.5) | 2/2 (7.5) |
| numbers_sort | stateful | 2/2 (10.5) | 2/2 (8.0) | 2/2 (6.0) | 2/2 (10.0) | 2/2 (11.0) | 2/2 (10.5) | 2/2 (11.0) | 2/2 (9.0) |
| numbers_total | multi-step | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.5) | 2/2 (5.0) | 2/2 (5.0) |
| pages_bold_title | single-step | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) | 2/2 (4.0) |
| pages_font_courier | deep-navigation | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.5) | 2/2 (5.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (5.0) |
| pages_ms_all | multi-surface | 2/2 (9.5) | 2/2 (9.0) | 2/2 (6.0) | 2/2 (6.0) | 2/2 (10.0) | 2/2 (11.5) | 2/2 (7.5) | 2/2 (7.0) |
| pages_ms_body | multi-surface | 2/2 (8.0) | 2/2 (10.5) | 2/2 (5.0) | 2/2 (6.0) | 2/2 (11.0) | 1/2 (11.0) | 2/2 (5.0) | 2/2 (5.0) |
| pages_ms_heading | multi-surface | 2/2 (10.5) | 2/2 (8.0) | 2/2 (5.5) | 2/2 (5.5) | 2/2 (7.5) | 2/2 (10.5) | 2/2 (6.0) | 2/2 (5.0) |
| pages_ms_mixed | multi-surface | 2/2 (9.0) | 2/2 (8.5) | 2/2 (8.5) | 2/2 (10.5) | 2/2 (10.5) | 2/2 (13.0) | 2/2 (11.0) | 2/2 (11.0) |
| pages_ms_note | multi-surface | 2/2 (8.5) | 2/2 (8.5) | 2/2 (7.0) | 2/2 (6.0) | 2/2 (8.5) | 2/2 (9.0) | 2/2 (6.5) | 2/2 (6.5) |
| pages_ms_title | multi-surface | 2/2 (9.5) | 2/2 (9.5) | 2/2 (7.0) | 2/2 (8.0) | 2/2 (9.5) | 2/2 (10.0) | 2/2 (7.5) | 2/2 (6.0) |
| pages_size_24 | stateful | 2/2 (5.5) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (5.0) | 2/2 (11.5) | 2/2 (12.5) | 2/2 (4.5) | 2/2 (5.0) |
| pages_title_style | multi-step | 2/2 (11.0) | 2/2 (6.0) | 2/2 (12.0) | 2/2 (10.0) | 2/2 (11.5) | 2/2 (9.0) | 2/2 (14.0) | 2/2 (12.5) |

## E1 Example trajectory (paper Table 1)
Task `keynote_ms_fade` (GPT-6.1 Terra (medium); runs `keynote_ms_fade__s1__terra__r0`, `keynote_ms_fade__s3__terra__r0`)
- **GUI-only** (27 LLM calls): set_edit_text(AC, {"text": "40%"}) → keyboard_input(, {"keys": "return"}) → click_input(H, {"button": "left"}) → set_edit_text(Q, {"text": "250"}) → keyboard_input(, {"keys": "return"}) → set_edit_text(AA, {"text": "15"}) → keyboard_input(, {"keys": "return"}) → click_input(AV, {"button": "left"}) → click_input(AS, {"button": "left"}) → click_input(AI, {"button": "left"}) → click_input(A, {"button": "left"}) → click_input(AH, {"button": "left"}) → click_input(J, {"button": "left"}) → click_input(AG, {"button": "left"}) → click_input(AH, {"button": "left"}) → click_input(R, {"button": "left"}) → click_input(O, {"button": "left"}) → click_input(K, {"button": "left"}) → click_input(AP, {"button": "left"}) → keyboard_input(, {"keys": "escape"}) → click_input(AG, {"button": "left"}) → click_input(AH, {"button": "left"}) → click_input(J, {"button": "left"}) → click_input(AG, {"button": "left"}) → click_input(AP, {"button": "left"}) → click_input(G, {"button": "left"}) → click_input(E, {"button": "left"}) → click_input(AI, {"button": "left"}) → click_input(G, {"button": "left"}) → click_input(I, {"button": "left"})
- **GUI+DMI** (5 LLM calls): visit([{"id": 34, "text": "40%"}, {"id": 2071, "entry_ref_id": [5], "text": "250"}, {"id": 2081, "entry_ref_id": [5], "text": "15"}, {"id": 563}]) → click_input(G, {"button": "left"})

## D1 State and observation interfaces on macOS AX (paper Table 2)
| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |

Observed outcomes: set_toggle_state ok: 25, select_paragraphs ok: 14, select_controls AX_ERROR: 6, select_lines ok: 4, set_texts ok: 3
