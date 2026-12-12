# Clarity Review (round 2), Phase 0: Field Analysis and Reviewer Configuration

Manuscript: `paper/report/macdmi.tex` at commit `22c4fbaa` (compiled `paper/report/macdmi.pdf`; main text ends on page 8).
Requested by: Sri Satya Vinay Venneti, 2026-12-12. Focus set by the user: **clarity for a reader who has read only the project proposal** (`docs/CSE585_Project_Proposal.pdf`). Two kinds of finding:
- **Under-framed**: a term, result or claim that appears without the few words needed to say what it is (user's example: the abstract's "The retrieved slice, at a third of the prompt, keeps most of the reduction" never says it is a slice of the navigation map retrieved by semantic similarity to the sub-task).
- **Over-detailed**: implementation internals, bugs, debugging stories or run history that do not help the reader understand the findings (user's example: the Pages crawl's 25-minute cap and resume).

The fix for an under-framed item is a few more words in the same sentence, not a new paragraph.

## Paper Basic Information
- **Title**: MacDMI: Declarative Model Interfaces for LLM Agents on macOS
- **Abstract length**: about 190 words
- **Full text length**: about 6,500 words of main text, plus a 3-part appendix
- **Number of references**: 20

## Field Analysis

| Dimension | Analysis Result |
|-----------|----------------|
| Primary Discipline | Machine learning systems: LLM-based computer-use (GUI) agents |
| Secondary Disciplines | Operating systems and desktop automation (accessibility APIs); software engineering (GUI exploration); information retrieval |
| Research Paradigm | Quantitative (systems-building plus controlled empirical evaluation) |
| Methodology Type | Experimental: 4 interfaces × 2 models × 2 task suites, 2 repetitions per cell, paired bootstrap over tasks; plus build-cost and stability measurement |
| Target Journal Tier | `criteria_binding_unavailable`. The document is the final report of a graduate course project (CSE 585), in the ICML 2026 template; no venue is a target. |
| Paper Maturity | Pre-submission: complete, numbers generated from logs, Stage 2.5 integrity check passed, earlier Stage 3 review (Major Revision) not applied |

## Target Journal
`criteria_binding_unavailable`. No journal or venue is named. Card #1 judges the report as its course instructor would.

## Coverage

| Part | Status |
|------|--------|
| Abstract, §1–§8, Impact Statement, Author Contributions (LaTeX source) | read |
| Figure 1: TikZ overview (source) | read |
| Table 1: declarations → AX mechanisms (source) | read |
| Table 2: main results (`generated/tab_main.tex`) | read |
| Table 3: build cost (`generated/tab_build.tex`) | read |
| Figures 2–4 (vector PDFs): captions and source code read | read (captions); plots not re-inspected this round |
| Appendix A–C (`generated/tab_tasks.tex`, `tab_pertask.tex`, `traj_fade.tex`) | read in round 1; captions read this round |
| Project proposal (the reader's only prior knowledge) | read |
| Embedded raster images | none |

Every part needed for a clarity review was read. Nothing needs a readable copy.

## Reviewer Configuration Cards

### Reviewer Configuration Card #1
**Role**: EIC
**Display role**: Journal-Fit Reviewer
**Identity Description**: The course instructor: a systems faculty member who works on operating systems and LLM agents, has read the team's proposal and nothing else, and grades whether the report can be followed and checked without access to the team, the code or the logs.
**Review Focus**:
  1. Check whether the abstract and the introduction let a reader who knows only the proposal follow what was built and what was found, with every term defined where it first appears (for example "retrieved slice", "core topology", "multi-surface", "navigation calls", "routes replay") [Abstract; §1].
  2. Check whether the report maps back to the proposal: its RQ1–RQ3, its planned interfaces S0–S3, and whether additions (S4, a second model) and deviations are framed clearly [§1 RQ list; §4 Interfaces; §4 Relation to the proposal].
  3. Check whether the conclusion states its claims at the same scope and with the same definitions as the results [§8 Conclusion].
**Will particularly care about**: Whether a sentence makes sense on first reading, without the reader having to reconstruct what a term refers to from later sections.
**Possible blind spots**: Statistical detail; macOS accessibility specifics.

### Reviewer Configuration Card #2
**Role**: Peer Reviewer 1
**Display role**: Peer Reviewer 1 (Methodology)
**Identity Description**: An empirical-methods researcher for LLM agent benchmarks, specializing in how evaluation metrics, comparisons and intervals are explained to readers outside the project.
**Review Focus**:
  1. Check whether the metrics are defined in plain words before their formulas: steps, core steps, "normalized", the common-task set, Δ, and what the bootstrap interval is over [§4 Metrics; Table 2 caption].
  2. Check whether each result sentence states its comparison fully: which interface against which, on which suite, for which model, and which metric [§5.2; Figure 3 caption; Figure 4 caption].
  3. Check whether table and figure captions can be read on their own [Tables 2–3; Figures 2–4].
**Will particularly care about**: Whether a reader can tell "LLM calls" from "core steps" from "normalized core steps" at every place a percentage appears.
**Possible blind spots**: Whether the system design is novel.

### Reviewer Configuration Card #3
**Role**: Peer Reviewer 2
**Display role**: Peer Reviewer 2 (Domain)
**Identity Description**: A researcher in GUI and computer-use agents who has built UFO-style Windows UI Automation agents and knows DMI's design.
**Review Focus**:
  1. Check whether the DMI background introduces its concepts (navigation graph, forest, externalization, shared subtree, core topology, `further_query`, `visit`, `entry_ref_id`) in the order the rest of the paper needs them, and whether each is used later [§3].
  2. Check the level of detail in the design section: which specifics (selector identifiers, the restore ladder, the four rule types, fuzzy matching, error codes, the MCP tool count) a reader needs for the results, and which could be shortened [§4.1–§4.4].
  3. Check whether S4 is described clearly enough to know what is retrieved, from which structure, by what query, and what the agent sees [§4.4; §4 Interfaces; §5.2 "Retrieval"].
**Will particularly care about**: Whether the comparisons with DMI's Office numbers are framed so the reader knows what is being compared.
**Possible blind spots**: Statistics; writing for non-specialists.

### Reviewer Configuration Card #4
**Role**: Peer Reviewer 3
**Display role**: Peer Reviewer 3 (Cross-disciplinary / Practical)
**Identity Description**: A practitioner who builds assistive-technology tools on the macOS Accessibility API and teaches technical writing for systems students.
**Review Focus**:
  1. Check whether macOS-specific terms (`AXIdentifier`, `AXPress`, action selector, sheet, popover, inspector, Screen View, run loop) are explained in a few words or are dropped where the reader does not need them [§4.1; §4.3; §6 "What macOS changed"].
  2. Check whether failures, bugs and limitations are told at the level of their lesson rather than as debugging or run history [§5.1 build and stability paragraphs; §5.3; §6; §4 "Models and protocol"].
  3. Check who the paper assumes benefits from MacDMI, who bears its build and maintenance costs, and which users, languages or apps fall outside its scope [§1; §5.1 French result; §6 Limitations; Impact Statement].
**Will particularly care about**: Whether the reader learns why something failed and what it means, without the account of how the team found it.
**Possible blind spots**: Agent-evaluation conventions; bootstrap statistics.

## Stakeholder Coverage

Seat: Card #4 (Peer Reviewer 3), Review Focus item 3
Check: who the paper assumes benefits from MacDMI, who bears its build and maintenance costs, and which users, languages or apps fall outside its scope [§1; §5.1; §6; Impact Statement]
Competence basis: building assistive-technology tools on macOS accessibility, whose users and maintainers are the parties in question

## Review Strategy Recommendations
- This round reviews clarity only. The runs are finished and every number is generated by `macdmi.eval.report`: reviewers propose wording, framing and cuts, not new experiments or new numbers.
- Every finding is tagged **Under-framed** (add a few words in place) or **Over-detailed** (cut or compress), with its location and a proposed rewrite.
- The 8-page limit on the main text binds: additions should be paid for by the over-detailed cuts.
- Expected tension: Card #3 may want design specifics kept that Card #4 calls internals; the synthesis keeps a detail only when a result in §5 depends on it.
