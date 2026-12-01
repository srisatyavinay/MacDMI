# MacDMI results (sweeps: dry_smoke; 2 runs)

## RQ1 · T1 Build cost and size
| App | UNG nodes | UNG edges | Merge nodes | Back edges removed | Forest nodes | Clones | Shared subtrees | Core nodes | Core tokens | Tokens/control | Crawl min | Contexts | Coverage | Manual h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pages | not crawled | – | – | – | – | – | – | – | – | – | – | – | – | – |
| numbers | not crawled | – | – | – | – | – | – | – | – | – | – | – | – | – |
| keynote | 477 | 477 | 0 | 0 | 477 | 0 | 0 | 449 | 4737 | 10.55 | 2.7 | 2 | 74.3% | 0.0 |

| App | Controls observed | Blocked | Click candidates | Unexplored (budget) | Full resets | Controls with AX errors | Unreachable dropped |
|---|---|---|---|---|---|---|---|
| keynote | 642 | 165 | 86 | 82 | 10 | 6 | 0 |

## RQ1 · T2 Stability
_No stability experiment results yet (`python -m macdmi.model.stability`)._

## RQ2 · T3 Results across interfaces and models (paper Table 3)
SR over all runs; Steps, Time, Tokens and $/task over successful runs only.

| Interface | Knowledge | Model | SR | Steps | Time (s) | Tokens/task | $/task (succ.) | $/run (all) | Harness errors |
|---|---|---|---|---|---|---|---|---|---|
| GUI-only | / | GPT-6 Luna (medium) | 0.0% (0/1) | – | – | – | – | 0.0000 | 0 |
| GUI+DMI | Nav.forest | GPT-6 Luna (medium) | 0.0% (0/1) | – | – | – | – | 0.0000 | 1 |

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

| Model | Common tasks | GUI-only | GUI-only + Nav.forest | GUI+DMI |
|---|---|---|---|---|
| GPT-6 Luna (medium) | 0 | – | – | – |

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
| Model | Successful GUI+DMI runs in 4 calls | Share |
|---|---|---|
| GPT-6 Luna (medium) | 0/0 | – |

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

| Model | Interface | AppAgent calls | Prompt tok/call | Instructions | Topology | Control list | Screenshot (est.) | History | Passive texts | Cache hit | Latency/call (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-6 Luna (medium) | GUI-only | 1 | 1851 | 720 | 0 | 1268 | 0 | 4 | 0 | 0.0% | 0.0 |

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
| visit calls | commands executed | commands ok | retries (mean) | fuzzy rescues | surfaces closed | path length (mean) | seconds/command (mean) |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | – | 0 | 0 | – | – |

Command failures by code: none
Rejected visit calls: none
GUI (slow-path) actions in GUI+DMI runs: 0 of 0 (–)
State/observation interface calls: none

## T7 Per-task results (successes/runs, mean steps of successful runs)
| Task | Tier | GPT-6 Luna (medium) GUI-only | GPT-6 Luna (medium) GUI+DMI |
|---|---|---|---|
| pages_bold_title | single-step | 0/1 | 0/1 |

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

Observed outcomes: none yet
