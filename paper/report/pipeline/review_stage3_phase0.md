# Stage 3 Review, Phase 0: Field Analysis and Reviewer Configuration

Manuscript: `paper/report/macdmi.tex` (compiled `paper/report/macdmi.pdf`, 12 pages; main text ends on page 8).
Integrity input: `paper/report/pipeline/integrity_stage2_5.md` (Stage 2.5 PASS after corrections; Mode 4, shortcut reliance, flagged for the review to probe).

## Paper Basic Information
- **Title**: MacDMI: Declarative Model Interfaces for LLM Agents on macOS
- **Abstract length**: about 190 words
- **Full text length**: about 6,500 words of main text, plus a 3-part appendix
- **Number of references**: 20

## Field Analysis

| Dimension | Analysis Result |
|-----------|----------------|
| Primary Discipline | Machine learning systems: LLM-based computer-use (GUI) agents |
| Secondary Disciplines | Operating systems and desktop automation (accessibility APIs); software engineering (GUI exploration and model-based testing); information retrieval (tool and API retrieval) |
| Research Paradigm | Quantitative (systems-building plus controlled empirical evaluation) |
| Methodology Type | Experimental: a within-task comparison of 4 interfaces × 2 models × 2 suites, 2 repetitions per cell, with paired bootstrap intervals over tasks; plus a build-cost and stability measurement of the crawler |
| Target Journal Tier | `criteria_binding_unavailable`. The ICML 2026 template (preprint mode) is a hard formatting requirement, and the document is a CSE 585 course project report. No submission venue was named. Field-general maturity: workshop to main-track systems-for-agents paper |
| Paper Maturity | Pre-submission. All sections are complete, every number is generated from logs, the Stage 2.5 integrity check passed, and the bibliography is verified |

## Target Journal
`criteria_binding_unavailable`. The ICML template is the required format, not a confirmed submission target, so no venue-alignment claim is made. The Journal-Fit Reviewer judges readiness for peer-reviewed ML-systems venues in this field, with the course-report context in mind.

## Coverage

| Part | Status |
|------|--------|
| Body §1–§8, Impact Statement, Author Contributions (LaTeX source) | read |
| Abstract | read |
| Figure 1: TikZ overview (source) | read |
| Table 1: declarations → AX mechanisms (source) | read |
| Table 2: main results (`generated/tab_main.tex`, and rendered page 5) | read |
| Table 3: build cost (`generated/tab_build.tex`, and rendered page 5) | read |
| Figure 2: stability (vector PDF, rendered page 4) | read |
| Figure 3: core steps by suite and by app (vector PDF, rendered page 6) | read |
| Figure 4: prompt tokens vs core steps (vector PDF, rendered page 6) | read |
| Appendix A, Table 4: task instructions (`generated/tab_tasks.tex`) | read |
| Appendix B, Table 5: per-task results (`generated/tab_pertask.tex`) | read |
| Appendix C: example trajectory (`generated/traj_fade.tex`) | read (source); not checked as rendered |
| Macro values (`generated/numbers.tex`) | read in Stage 2.5; the rendered PDF values are used here |
| Embedded raster images | none |

Every part was read. Nothing needs a readable copy.

## Reviewer Configuration Cards

### Reviewer Configuration Card #1
**Role**: EIC
**Display role**: Journal-Fit Reviewer
**Identity Description**: A senior researcher in LLM agents and ML systems who has chaired programme committees for agent and computer-use venues. Judges whether a systems-plus-evaluation paper makes a contribution beyond engineering.
**Review Focus**:
  1. Check whether the contribution goes beyond "a port of DMI": the retrieval variant (S4), the forest-vs-declaration split, and the route-instability finding [§1 contributions list; §3.4; §5.1].
  2. Check whether the abstract's and the conclusion's headline claims match the evidence and its stated limits (the ceiling on success, two repetitions, the authors' own tasks) [Abstract; §8; §6 Limitations].
  3. Check whether the paper reads clearly to an ML reader who has not read DMI: the background, the S1–S4 definitions and the core-step metric [§2; §4].
**Will particularly care about**: Whether "DMI carries over to macOS" is stated with the right scope, and whether the paper's main lesson (the gain follows navigation depth) is new or expected.
**Possible blind spots**: Statistical detail and the macOS accessibility specifics.

### Reviewer Configuration Card #2
**Role**: Peer Reviewer 1
**Display role**: Peer Reviewer 1 (Methodology)
**Identity Description**: An empirical-methods researcher for LLM agent benchmarks. Specializes in small-sample paired designs, bootstrap inference, and variance across repeated stochastic runs.
**Review Focus**:
  1. Check the normalized-core-step metric and its common-task restriction (T_m = tasks every interface solved at least once), the ratio-of-sums Δ, and whether the bootstrap over tasks fits two runs per cell [§4 Metrics; Table 2 caption].
  2. Check whether the multi-surface suite's design (tasks built to need deep navigation) is reported in a way that bounds the claim, and whether the single-surface null result is interpreted correctly from its interval [§4 Apps and tasks; §5.2; §6 Limitations].
  3. Check the support for the fragile or secondary claims: S2 helps Terra (fewer calls on 6/18 tasks), S4 "keeps most of the gain", Luna's Keynote result, and the time and cost changes [§5.2; Figure 3b; Table 5].
  4. Check whether the stability numbers (measured before the final rule update) and the 20-leaf sample support the "60–75% replay" conclusion [§5.1 Stability; Figure 2 caption].
**Will particularly care about**: Whether any headline percentage hides a dependence on a few tasks (for example Terra's Keynote S1 outliers at 19.5, 15.5 and 27 calls in Table 5).
**Possible blind spots**: Whether the system design is novel; the macOS engineering.

### Reviewer Configuration Card #3
**Role**: Peer Reviewer 2
**Display role**: Peer Reviewer 2 (Domain)
**Identity Description**: A researcher in GUI and computer-use agents who has worked on Windows UIA-based agents (UFO-style) and on OSWorld-style benchmarks.
**Review Focus**:
  1. Check whether the comparison with DMI's Office numbers (−43.5% steps, 61% one-shot, 81% policy failures, the GPT-5 ablation) is like-for-like: models, tasks, the baseline's observation and the step definition [§1; §5.2; §5.3].
  2. Check the related-work coverage of computer-use agents, accessibility-tree agents, macOS benchmarks and GUI exploration, including the claim that open-source macOS MCP servers expose only imperative actions [§1 ¶3; §7].
  3. Check the faithfulness of the port to DMI: identifiers, externalization threshold, core depth, the `visit` semantics and the fixed three-call overhead [§2; §3.1–§3.3; Table 1].
**Will particularly care about**: Whether the near-ceiling success rate means the baseline is too strong or the tasks too easy to test DMI's main Office claim, which was about success.
**Possible blind spots**: Statistical inference; deployment and accessibility-ecosystem concerns.

### Reviewer Configuration Card #4
**Role**: Peer Reviewer 3
**Display role**: Peer Reviewer 3 (Cross-disciplinary / Practical)
**Identity Description**: A software-engineering researcher in model-based GUI testing and GUI ripping, with practical experience of macOS accessibility in assistive-technology tooling.
**Review Focus**:
  1. Check the crawler against GUI-ripping and model-based-testing practice: differential capture, the state-restore ladder, the "right control on the wrong route" failure, and the proposed route validator [§3.2; §5.1 Stability; §6 "What we would fix next"].
  2. Check the practical cost of keeping the map: re-crawl per app version, hand-written rules found by watching failures, the coverage lost to the rules, and the safety of crawling on a live machine [§5.1; Table 3; §6 Limitations; Impact Statement].
  3. Check who the paper assumes benefits from MacDMI, who bears its costs (modellers, app developers whose accessibility metadata it depends on), and which users or apps fall outside its scope (non-English interfaces, apps with poor accessibility support) [§1; §5.1 French result; §6; Impact Statement].
**Will particularly care about**: Whether the approach can be maintained in practice, given that a quarter to two-fifths of the routes do not replay.
**Possible blind spots**: LLM-agent evaluation conventions and bootstrap statistics.

## Stakeholder Coverage

Seat: Card #4 (Peer Reviewer 3), Review Focus item 3
Check: who the paper assumes benefits from MacDMI, who bears its build and maintenance costs, and which users, languages or apps fall outside its scope [§1; §5.1; §6; Impact Statement]
Competence basis: experience with macOS accessibility in assistive-technology tooling, and with the maintenance cost of model-based GUI testing

## Review Strategy Recommendations
- The paper is a systems-plus-evaluation report under a strict 8-page cap, written for a course. Reviewers should keep requests for new experiments separate from requests for reframing or disclosure, because the runs are finished and the budget is spent.
- Expected tension: R1 (statistics) and R2 (domain) may disagree on whether near-ceiling success is a design flaw or a finding. The Devil's Advocate should test the Mode 4 concern: whether the main result is partly built into the multi-surface suite's design.
- Every number is generated by `macdmi.eval.report`. Reviewers should question how a number is interpreted, not its arithmetic; Stage 2.5 verified the values.
- Known open layout item: the list in §4 on page 4 is stretched (vertical justification). This is a Stage 5 fix, not a review finding.
