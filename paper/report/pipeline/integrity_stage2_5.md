# Academic Integrity Verification Report: Stage 2.5 (pre-review)

- **Paper:** `paper/report/macdmi.tex` (MacDMI, ICML 2026 preprint), with `refs.bib` and `generated/` (from `python -m macdmi.eval.report`).
- **Date:** 2026-12-09. **Mode:** 1 (initial verification). **Round:** 1 of at most 3.
- **Verdict:** FAIL before corrections (2 serious, 14 medium, 5 minor). **PASS after round-1 corrections:** every issue was fixed and re-verified in the recompiled PDF.

## Scope and denominators

| Phase | Population | Checked |
|---|---|---|
| A. References | 20 registered entries | 20/20: existence, bibliographic fields, ghost citations |
| B. Citation context | 27 citation sites | 27/27 (100%) against the source text or abstract |
| C. Data | Every hand-typed number in the text (about 40) plus the macro pipeline | 100% of hand-typed numbers; macros spot-checked against `docs/results/final_*/report.md` and the poster |
| D. Originality | Whole text | 8-gram overlap with the old report in git history; 3 distinctive sentences web-searched |
| E. Claims | All high-impact claims (headline, numerical, causal, methods) | 100% of high-impact claims, checked against logs, code or the DMI PDF |

## Phase A: references (audit trail)

| Key | Source checked | Result |
|---|---|---|
| wang2026dmi | `docs/Windows_DMI.pdf` header (title, 3 authors, DOI 10.1145/3767295.3803576) | VERIFIED |
| zhang2025ufo2 | arxiv.org/abs/2504.14603 | VERIFIED. Advisory: Microsoft Research lists a TMLR version (May 2026), not confirmed on OpenReview; arXiv kept |
| yang2024sweagent | NeurIPS 2024 proceedings BibTeX: vol. 37, pp. 50528–50652, DOI 10.52202/079017-1601 | VERIFIED; DOI added |
| xie2024osworld | mlanthology NeurIPS 2024: DOI 10.52202/079017-1650; no pages shown | **MEDIUM: pages 52040–52094 not confirmable**, so replaced by the DOI |
| yang2025macosworld | NeurIPS 2025 poster 117427; arXiv 2506.04135 | VERIFIED |
| muryn2026macarena | research.macpaw.com/publications/macarena; arXiv 2606.06560 | **SERIOUS: venue was "Proceedings of ICML"; it is the 2nd AIWILD Workshop @ ICML 2026. MEDIUM: first author is "Viktor", not "Victor".** Fixed |
| fu2026macagentbench | arxiv.org/abs/2606.22557 (13 authors, checked in Stage 1) | VERIFIED |
| garkot2025guirilla | arXiv 2510.16051; MacPaw page (3rd DATA-FM Workshop @ ICLR 2026) | VERIFIED; workshop note added |
| wen2024autodroid | DOI 10.1145/3636534.3649379; dblp; MobiCom '24, pp. 543–557 | VERIFIED |
| zhang2023appagent | arxiv.org/abs/2312.13771 (8 authors) | VERIFIED |
| lu2025axis | aclanthology.org/2025.acl-long.381.bib | VERIFIED; **MEDIUM: pages 7711–7743 and DOI missing**, added |
| patil2024gorilla | NeurIPS 2024 proceedings BibTeX: pp. 126544–126565, DOI 10.52202/079017-4020 | VERIFIED; pages and DOI added |
| cormack2009rrf | DOI 10.1145/1571941.1572114; SIGIR '09, pp. 758–759 | VERIFIED |
| robertson2009bm25 | nowpublishers INR-019: 3(4), 333–389, DOI 10.1561/1500000019 | VERIFIED |
| memon2003ripping | UMD abstract page; WCRE 2003 | VERIFIED |
| yang2023som | arxiv.org/abs/2310.11441 (6 authors) | VERIFIED |
| lewis2020rag | NeurIPS 2020 proceedings BibTeX: vol. 33, pp. 9459–9474 | VERIFIED |
| mcp2026spec | modelcontextprotocol.io/specification/2026-07-28 | VERIFIED |
| macosuse | mcp.so / glama listings of mediar-ai/mcp-server-macos-use (click, type, press-key and open tools) | VERIFIED. MINOR: year 2025 taken from the listings |
| apple2026ax | developer.apple.com/documentation/applicationservices/axuielement_h (HTTP 200, title "AXUIElement.h") | VERIFIED. **MINOR: invented subtitle**, so the title is now "AXUIElement.h" |

A3 ghost citations: 0 dangling, 0 orphan (20 cited = 20 listed).

## Phase B: citation context

- **MEDIUM** (intro): "A large share of agent failures come from this navigation" overstated the source. DMI §5.6 reports 24 of 45 GUI-only failures as mechanism-level. Now quoted exactly.
- **MEDIUM** (intro and related work): "SWE-agent … matters as much as the model" overclaimed. Now: interface design substantially changes performance.
- **MEDIUM** (setup and related work): "the design follows macOSWorld and MacAgentBench". The log (2026-12-01) records that the tasks were designed before those benchmarks were consulted, and MacArena's native tasks start from a blank desktop. Now: "like", plus "script-based, deterministic checks".
- Verified against the DMI PDF:
  - 27 OSWorld-W tasks; success 44.4%→74.1%; steps 8.16→4.61 (−43.5%).
  - Over 61% of tasks finished in 4 steps; 81% of failures policy-level.
  - Ablation 8.58 vs 7.94, GPT-5-mini 6.26 vs 7.02.
  - 15 tokens per control; under 3 h per app; fixed 3-step overhead.
  - §6: NSAccessibility "map naturally" to UIA, so "authors expect the design to carry over" holds.
- Verified against their sources: UFO2, AXIS, GUIrilla, AutoDroid, AppAgent, GUI ripping (GUI forest), Gorilla, RRF, Set-of-Mark.

## Phase C: data

**SERIOUS**
- "Luna is also the only configuration that solved all 36 multi-surface runs" is false: Terra solved 36/36 in every interface. Now: "S4 is the only interface in which Luna solved all 36".

**MEDIUM**
- "about fifteen" calls of slide-number search: the log shows 17 (calls 4–20). Now the generated macro `\TrajSearchCalls`.
- "Every structured error was followed by a recovery in the same run": true, but the wording hid that 2 of the 15 runs with an error failed for another reason. Now explicit, from the macros `VisitErrRuns` and `VisitErrRunsFailed`.
- "most probes needed one of the cheap restore steps": not derivable, because the restore counters overlap. Replaced by the relaunch share (7%, 7%, 16%; macros).
- "Uncapped crawls took 35, 74 and 55 min": the Pages crawl was a 25-minute capped run plus a resume (log, 2026-12-01). Fixed.
- Hand-typed numbers replaced by generated macros:
  - 60.0K and 93.8K (`CoreTokRaw*`); 12–16 tokens per control; "about 20K"; "under 75 minutes"; "a dozen" configuration items; 111 relaunches; "three of five" Keynote tasks.
  - New macros: `TokPerControlRange`, `CoreTokRange`, `CrawlMax`, `RelaunchPct*`, `*NoGainSIII`, `MsSearches`, `MsSearchFontSize`, `VisitParseEntryRef`.
- Δ was defined as a reduction (1 − ratio) but reported as a signed change. The definition is now ratio − 1 (negative means fewer calls).
- "Luna's time does not improve (+1%, −5%)" became "barely changes". "Halving the premium" was wrong: +28% → +10% is cut by about two-thirds. Fixed.

**MINOR**
- "parse errors were mostly a missing entry_ref_id": all 13 concern `entry_ref_id`. Fixed.

**C2 (abstract vs body):** consistent after the fixes.

## Phase D: originality

- 8-gram overlap with the old report (`git show 8859e4a3:paper/macdmi.tex`): 23 of 6,148 (0.4%). The shared sequences are metric definitions, LaTeX boilerplate and facts taken from the run logs, so the draft is independent.
- Web search for 3 distinctive sentences: no matches.

## Phase E: claims (beyond those above)

**Verified in code or logs**
- 11 MCP tools (`server.py`); threshold 50 and depth 6 (`common.yaml`).
- Table 1 mapping (`interfaces.py`).
- Retrieval: top 20, 10 per search, RRF k=60, clause split, path ids (`retrieve.py`, `agents.py`, `actions.py`). The document also includes the control's type, which was added to the text.
- Selector identifiers shared by up to 16 items; menus enumerable while closed; stale run-loop state; Pages Screen View (OS_DIFFERENCES, log).
- Serializer byte-identical to upstream and identical paths at any threshold (`docs/OS_DIFFERENCES.md`, upstream conformance list).
- `numbers_freeze_ab` was dropped because `visit` turned off an option that is on by default (log, 2026-12-01).
- Failure narratives match `failure_labels.csv`.
- S4 search motive: 20 of 31 searches were font-size searches.
- Dates and macOS 27.2.1 (`env.json`); topology hashes match the run's `env.json`.
- S2 runs never attempted a DMI function, so the S2 result is not a harness leak.

**MEDIUM (provenance)**
- Stability was measured on 2026-12-01 crawls before the 2026-12-02 rule republish (inserter rule). The final forests are republishes of the same crawls, with no new crawl. Now disclosed in the text and the Figure 2 caption.

**MEDIUM (causal)**
- The Luna-Keynote explanation ("declarations failed twice on opacity") was unsupported, because failed runs are outside the common-task set. Replaced by a factual per-task statement.

**MEDIUM (labelling)**
- The RQ3 bullet "Without DMI, policy" contained a mechanism (navigation) failure. Relabelled.

**MINOR (fragility)**
- Terra's S2 −32% beats S1 on only 6 of 18 tasks. Now stated as fragile.

## AI research failure-mode checklist

| Mode | Status | Evidence |
|---|---|---|
| 1 Implementation bug | CLEAR | All numbers come from `macdmi.eval.report` over logged runs. Values cross-checked against the independent `analysis` reports and the poster. CIs differ across conditions; topology hashes match `env.json` |
| 2 Hallucinated citation | CLEAR after fix (was SUSPECTED) | MacArena venue error fixed; OSWorld pages removed. All 20 references verified |
| 3 Hallucinated result | CLEAR after fix (was SUSPECTED) | One false statement (Luna 36/36) and one miscounted narrative number (15 → 17) fixed. Every number is now a macro from logs |
| 4 Shortcut reliance | FLAG (not blocking at 2.5) | The multi-surface suite was designed to need deep navigation, which favours DMI. Disclosed in Limitations; the S2 ablation separates knowledge from interface. Reviewers should probe this |
| 5 Bug as insight | CLEAR | The one result contrary to DMI (forest helps Terra, not Luna) is not a leak, since S2 had no DMI calls. It has a logged mechanism (keynote_ms_fade trajectory) and is now labelled fragile |
| 6 Methodology fabrication | CLEAR after fix (was SUSPECTED) | Stability-provenance disclosure, Pages crawl history and retrieval document fields corrected. Everything else matches code and log |
| 7 Frame-lock | CLEAR | The task-set and design changes were the user's logged decisions (2026-12-03). The near-ceiling success, which prevents an SR comparison, is stated as the first limitation |

## Tool limitation disclaimer

- Page ranges were confirmed only where a proceedings BibTeX was fetched.
- The originality check is a sample, not a plagiarism-database scan.
- Claim checks cover the high-impact population. Semantic completeness of claim extraction is not guaranteed.
