# MacDMI results (sweeps: main1; 156 runs)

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
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (60/60) | 5.95 | 29.6 | 31848 | 0.0359 | 0.0359 | 0 |
| GUI-only | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (20/20) | 5.85 | 28.3 | 124357 | 0.0437 | 0.0437 | 0 |
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 98.3% (59/60) | 5.75 | 29.7 | 124515 | 0.0424 | 0.0424 | 0 |
| GUI-only | / | GPT-6 Luna (medium) | 100.0% (8/8) | 7.00 | 29.3 | 41908 | 0.0053 | 0.0053 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 87.5% (7/8) | 6.00 | 21.6 | 134162 | 0.0065 | 0.0062 | 0 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI |
|---|---|---|---|---|
| GPT-6 Luna (medium) | 7 | 3.86 | – | 3.00 |
| GPT-6.1 Terra (medium) | 20 | 2.95 | 2.85 | 2.73 |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Successful GUI+DMI runs in 4 calls | Share |
|---|---|---|
| GPT-6.1 Terra (medium) | 7/59 | 11.9% |
| GPT-6 Luna (medium) | 2/7 | 28.6% |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Terra (medium) | GUI-only | 234 | 6304 | 927 | 0 | 1442 | 3760 | 101 | 0 | 17.4% | 4.1 |
| GPT-6.1 Terra (medium) | GUI-only + Nav.forest | 77 | 30470 | 1285 | 23869 | 1401 | 3749 | 96 | 0 | 79.4% | 4.2 |
| GPT-6.1 Terra (medium) | GUI+DMI | 224 | 31375 | 1890 | 23668 | 1587 | 3796 | 143 | 59 | 81.3% | 4.5 |
| GPT-6 Luna (medium) | GUI-only | 40 | 6718 | 927 | 0 | 1512 | 4012 | 188 | 0 | 14.2% | 3.5 |
| GPT-6 Luna (medium) | GUI+DMI | 30 | 31855 | 1864 | 24017 | 1654 | 3855 | 128 | 91 | 73.0% | 3.2 |

- GPT-6.1 Terra (medium): GUI+DMI adds 25071 prompt tokens per AppAgent call over GUI-only; 94.4% of that is the navigation topology.
- GPT-6 Luna (medium): GUI+DMI adds 25137 prompt tokens per AppAgent call over GUI-only; 95.5% of that is the navigation topology.

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
| Interface | Category | Subcategory | Failures | Share | Category total | Example runs |
|---|---|---|---|---|---|---|
| GUI+DMI | policy | control_semantics | 2 | 100.0% | 2/2 | numbers_freeze_ab__s3__luna__r0, numbers_freeze_ab__s3__terra__r2 |

**2 of 2 labels are not yet confirmed by a person** (judge proposal, or reviewed by Claude Code with human confirmation pending; see `labeller` in failure_labels.csv).

Not agent failures (excluded attempts that were re-run): 3 (numbers_freeze_ab__s1__terra__r0__checkblocked1, numbers_freeze_ab__s3__terra__r0__killed1, pages_size_24__s1__luna__r0__harness1).

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 54 | 62 | 61 | 0.00 | 1 | 0 | 1.82 | 1.90 |

Command failures by code: NOT_FOUND: 1
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs: 176 of 249 (70.7%)
State/observation interface calls: select_paragraphs ok: 7, select_controls VERIFY_FAILED: 4, select_controls AX_ERROR: 1
GUI+DMI runs that called `visit` (GPT-6 Luna (medium)): 4 of 8 (50.0%)
GUI+DMI runs that called `visit` (GPT-6.1 Terra (medium)): 46 of 60 (76.7%)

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
| numbers_freeze_ab | deep-navigation | 3/3 (7.3) | 1/1 (6.0) | 2/3 (5.0) | 1/1 (8.0) | 0/1 |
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
Task `numbers_freeze_ab` (GPT-6.1 Terra (medium); runs `numbers_freeze_ab__s1__terra__r0`, `numbers_freeze_ab__s3__terra__r0`)
- **GUI-only** (8 LLM calls): click_input(BO, {"button": "left"}) → click_input(C, {"button": "left"}) → click_input(BP, {"button": "left"}) → keyboard_input(, {"keys": "escape"}) → click_input(BO, {"button": "left"})
- **GUI+DMI** (5 LLM calls): visit([{"id": 53}]) → click_input(BO, {"button": "left"})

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
