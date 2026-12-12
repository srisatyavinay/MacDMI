# Editorial Decision Package (clarity review, round 2)

## Calibration Resolution

`calibration_status: NOT_CALIBRATED`

Current runtime boundary: this package is not upgraded from any candidate or prose-named profile. `PROFILE_MEASURED` is unavailable.

## Sprint-Contract Audit Lines

criteria_binding_unavailable

Step 1, role-scoped scoring matrix (assessed eligible seats only):

| Dimension | Priority | Eligible seats | Assessed scores | Verdict |
|---|---|---|---|---|
| D1 methodology_rigor | mandatory | methodology | methodology=warn | warn |
| D2 domain_accuracy | mandatory | domain | domain=warn | warn |
| D3 argumentative_coherence | mandatory | da, methodology | da=warn, methodology=warn | warn |
| D4 cross_disciplinary_relevance | high | perspective | perspective=warn | warn |
| D5 writing_and_structure | normal | eic | eic=warn | warn |
| D6 venue_fit_and_contribution | mandatory | eic | eic=warn | warn |

Step 2, failure conditions:
- F1 (any mandatory dimension has a fatal block; any): no block anywhere. Not fired.
- F2 (any mandatory dimension scores 'block'; any): not fired.
- F3 (two or more mandatory dimensions score 'warn' or worse; majority): D1 (n=1, owner warn), D2 (n=1, owner warn), D3 (n=2, both warn), D6 (n=1, owner warn) each satisfy the quantifier; 4 ≥ 2. Fired.
- F4 (any high-priority dimension scores 'block'; any): D4 is warn. Not fired.
- F5 (any dimension scores 'warn' or worse; any): fired.
- F0 (every dimension scores 'pass'; all): not fired.

Step 3: the highest-severity fired condition is F3 (70), whose action is major_revision.

dimension_verdicts: [D1=warn, D2=warn, D3=warn, D4=warn, D5=warn, D6=warn]
fired_conditions: [F3, F5]
da_critical_adjudications: []
editorial_decision=major_revision

## Panel Execution Provenance (`review-panel-provenance/1.0`, replay-validated)

| Axis | Value |
|---|---|
| role_separated | true |
| fresh_context | false (all five seats ran inline in one session) |
| blind_to_peer_outputs | false (seats were written one after another; later seats could see earlier cards) |
| model_family_distinct | false (one family: claude) |
| provider_distinct | false (one provider: anthropic) |
| human_distinct | false (no human reviewer) |

Correlated-error disclosure: all model-executed review seats used one model family; role separation does not remove correlated-error risk. The same model family helped write the manuscript, so the panel is not independent of the author. Agreement between seats is not evidence of independent judgement.

## Part 1: Editorial Decision Letter

Dear Authors,

Thank you for the manuscript "MacDMI: Declarative Model Interfaces for LLM Agents on macOS" (ICML 2026 template, preprint; CSE 585 project report). At your request this round reviewed **clarity only**, for a reader who has read the project proposal and nothing else. Five role-separated seats took part: the course instructor (Journal-Fit Reviewer), three peer reviewers (methodology, domain, and macOS accessibility with technical writing) and a Devil's Advocate. No new experiments or numbers are requested.

### Decision: Major Revision

The label is mechanical under the reviewer contract (every dimension scored warn). In substance, the revision is a rewrite of wording: no result changes.

### Consensus Analysis

#### Points of Agreement (Consensus)
- [CONSENSUS-3] EIC, R1, R2 — The retrieval variant (S4) is named before it is explained: the abstract does not say what the "retrieved slice" is a slice of, how it is retrieved, or which prompt it is a third of; §4.4 describes the ranking mechanism before saying what the agent receives — SC-1

#### Below the Consensus Bar (#1100)
- [CORROBORATED] EIC, R1 — Core terms are used before they are defined, and one quantity carries several names (navigation forest, map, core topology; navigation calls, core steps, core LLM calls) — SC-2
  - DA-corroborated: the DA's strongest counter-argument makes the same point. Not counted.
- [CORROBORATED] EIC, R3 — "Routes replay from a fresh start", "core leaves" and the contribution fragment "its routes are not" do not say what was measured — SC-3
- [CORROBORATED] R1, R3 — Run history and engineering order appear in the results (the Pages crawl's 25-minute cap and resume; stability measured before a rule update applied without re-crawling; the cause of two re-runs) — SC-4
- [SINGLE-REVIEWER] EIC — The conclusion's "DMI carries over to macOS" does not say what carried over — SC-5
  - DA-corroborated: the DA's MAJOR row M2. Transported severities: EIC Minor, DA Major.
- [SINGLE-REVIEWER] R2 — Comparisons with DMI's numbers do not say which number is which or that the settings differ — SC-6
  - DA-corroborated: the DA's MAJOR row M1. Transported severities: R2 Minor, DA Major.
- [SINGLE-REVIEWER] R1 — The metrics are given as formulas before they are explained in words — SC-7
- [SINGLE-REVIEWER] R1 — "The gain follows navigation depth" names a quantity that is not measured — SC-8
  - DA-corroborated: the DA's MAJOR row M3.
- [SINGLE-REVIEWER] EIC — The contributions list leads with internal mechanism names — SC-9
- [SINGLE-REVIEWER] EIC — The relation to the proposal omits the isolated-environment change and the second model — SC-10
- [SINGLE-REVIEWER] R1 — Task counts such as "16/18" do not say what was fewer; the Table 2 caption's task counts are unexplained; "prompt caching" is undefined — SC-11
- [SINGLE-REVIEWER] R2 — Background uses an acronym (UNG) and an argument name (`entry_ref_id`) without explaining them — SC-12
- [SINGLE-REVIEWER] R2 — The design section carries internals no result uses: the conformance-test detail, the selector string, the restore ladder, accessibility action names, fuzzy-matching weights, error-code names, the MCP tool count — SC-13
- [SINGLE-REVIEWER] R2 — RQ3 failures are reported by task identifier — SC-14
- [SINGLE-REVIEWER] R3 — Configuration rules and macOS differences are told as debugging anecdotes (colour panel, run-loop and Screen View bugs, a dropped task) — SC-15
- [SINGLE-REVIEWER] R3 — macOS terms (AXIdentifier, inspector, popover, sheet) are used bare; coverage exclusions are explained in crawler vocabulary — SC-16
- [SINGLE-REVIEWER] R3 — Who maintains the map and who is outside its scope is left implicit — SC-17
  - DA-corroborated in part: the DA's MAJOR row M4 (an unsupported premise about who benefits).

#### Points of Disagreement
None. R2 and R3 both ask to cut design internals; no seat asked to keep one that another asked to cut.

### Decision Rationale

The decision is mechanical: four mandatory dimensions scored warn, which fires F3 (Major Revision). No seat scored block and the Devil's Advocate filed no CRITICAL issue.

The panel agrees on one diagnosis. The paper's evidence is clear and honestly reported, but its first page is written in the authors' internal vocabulary, and parts of its middle are written for someone maintaining the code. A reader who knows only the proposal cannot interpret the abstract's numbers (SC-1, SC-2, SC-3) or the comparison with DMI (SC-6), and meets formulas before meanings in the metrics (SC-7). At the same time, about a column of text goes to run history, debugging anecdotes and implementation internals that no result depends on (SC-4, SC-13, SC-15). Cutting the second pays for fixing the first within the 8-page limit.

### Blocking Issues (0–3, immutable source order)

| Transport ref | Blocking issue | Source reviewer(s) | Evidence anchor | Resolving roadmap item |
|---------------|----------------|--------------------|-----------------|------------------------|
| R1 | The retrieved slice is not defined in the abstract | EIC, R1, R2 | text: Abstract "The retrieved slice, at a third of the prompt, keeps most of the reduction." | REV-1 |
| R2 | Core terms in the abstract are not defined where they appear | EIC, R1 | text: Abstract "an offline crawler that maps each app into a navigation forest" | REV-2 |
| R3 | Metrics are given as formulas before words | R1 | text: §4 "let $T_m$ be the tasks that every interface solved at least once" | REV-3 |

R4 (DMI comparisons, REV-4) is also required; it is listed in the roadmap rather than here because this table holds at most three rows.

---

## Part 2: Revision Roadmap

> Items are in immutable source order (seat order EIC, R1, R2, R3, DA, then finding order). `R<n>` and `S<n>` are transport references, not ranks. The machine `revision-roadmap/1.1` JSON core was not emitted: the manuscript has no bound block manifest. This markdown roadmap is the record.

### Required Revisions (Must Fix)

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Say in the abstract, the introduction and §4.4 what S4 gives the agent: the controls of the map closest in meaning to its current sub-task, with their paths, instead of the whole map; say "a third of the prompt tokens per agent call" | SC-1 | major | text: Abstract "The retrieved slice, at a third of the prompt, keeps most of the reduction." | 5 | EIC, R1, R2 | must_fix | sentence: Abstract, §1, §4.4, §5.2 | interpretive_ambiguity_remains: claim |
| R2 | Define navigation forest ("map"), the four interfaces, surfaces and core steps in a few words at first use; use one name per quantity throughout | SC-2 | major | text: Abstract "an offline crawler that maps each app into a navigation forest" | 5 | EIC, R1 | must_fix | sentence: Abstract, §1, §4, §5 | reader_traceability_reduced: section |
| R3 | Open the Metrics paragraph with the plain-word meaning of core steps, normalized core steps and Δ, then the formula | SC-7 | major | text: §4 "let $T_m$ be the tasks that every interface solved at least once" | 5 | R1 | must_fix | sentence: §4 Metrics | reader_traceability_reduced: section |
| R4 | Name the metric and the differing setting whenever a DMI number is compared (abstract, §5.2, §8), and say which S2 number is with and which without the forest | SC-6, SC-5 | major (DA band) | text: Abstract "DMI reported 43.5" | 4 | R2, EIC (DA M1, M2 corroborating) | must_fix | sentence: Abstract, §5.2, §8 | interpretive_ambiguity_remains: claim |

### Suggested Revisions (Should Fix)

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|---|---|---|---|---|---|---|---|---|
| S1 | Rewrite the abstract's last sentence: identifiers survive relaunch and resize; only 60–75% of stored click paths reach their control when replayed after a restart | SC-3 | minor | text: Abstract "of the crawled routes replay from a fresh start" | 4 | EIC | should_fix | sentence: Abstract | interpretive_ambiguity_remains: claim |
| S2 | Rewrite the contributions list in plain words; complete contribution 4's fragment | SC-9, SC-3 | minor | text: §1 "an accessibility crawler with context-aware differential capture and a state-restore ladder" | 4 | EIC | should_fix | sentence: §1 | reader_traceability_reduced: section |
| S3 | Add the isolated-environment change, the S1↔AX-Imp mapping and the second model to "Relation to the proposal" | SC-10 | minor | text: §4 "and \Sfour{} was added" | 4 | EIC | should_fix | sentence: §4 | reader_traceability_reduced: section |
| S4 | Conclusion: "DMI's design carries over"; say success could not be tested | SC-5 | minor | text: §8 "DMI carries over to macOS." | 4 | EIC (DA M2 corroborating) | should_fix | sentence: §8 | claim_scope_unsupported: claim |
| S5 | Say what "fewer on 16/18 tasks" counts; explain the Table 2 caption's task counts; define prompt caching in a clause | SC-11 | minor | text: §5.2 "so this result is fragile" | 4 | R1 | should_fix | sentence: §5.2, Table 2 caption | reader_traceability_reduced: claim |
| S6 | Replace "The gain follows navigation depth" with the two-suite comparison | SC-8 | minor | text: §5.2 "The gain follows navigation depth" | 4 | R1 (DA M3 corroborating) | should_fix | sentence: §5.2 | claim_scope_unsupported: claim |
| S7 | Cut run history: the Pages cap and resume, the order of rule updates, the cause of the two re-runs (here and in the Figure 2 caption) | SC-4 | minor | text: §5.1 "(a 25-minute capped run, then a resume)" | 5 | R1, R3 | should_fix | sentence: §4, §5.1, Figure 2 | editorial_conformance_unmet: section |
| S8 | Background: drop "UNG", say "removes cycles", explain the subtree reference in words | SC-12 | minor | text: §3 "(UNG) whose edges mean" | 4 | R2 | should_fix | sentence: §3 | reader_traceability_reduced: section |
| S9 | Compress §4 internals to what results use (conformance in one clause, menu rule as a lesson, restore ladder in one sentence, executor without action names, weights, codes or tool count) | SC-13 | minor | text: §4.2 "It climbs a ladder of increasingly expensive steps" | 4 | R2 | should_fix | section: §4 | editorial_conformance_unmet: section |
| S10 | Name RQ3 failures by what the task asks, not by identifier; explain parse errors in words | SC-14 | minor | text: §5.3 "and never applied bold, which only one of five cells had" | 5 | R2 | should_fix | sentence: §5.3 | reader_traceability_reduced: claim |
| S11 | Replace debugging anecdotes with their lesson (rules found by watching failures; drop the run-loop/Screen View sentence; the toggle lesson without the dropped task) | SC-15 | minor | text: §6 "a process without a run loop sees stale front-most and running-application lists" | 5 | R3 | should_fix | sentence: §5.1, §6 | editorial_conformance_unmet: section |
| S12 | Gloss macOS terms at first use; explain the stability procedure and the coverage exclusions in plain words | SC-16, SC-3 | minor | text: §5.1 "replaying sampled core leaves from a fresh start reaches only" | 5 | R3 | should_fix | sentence: §4.1, §5.1 | reader_traceability_reduced: section |
| S13 | State who maintains the map, and which languages and apps fall outside, in one sentence | SC-17 | minor | text: Impact Statement "This work aims to make computer-use agents faster and more reliable" | 3 | R3 (DA M4 in part) | should_fix | sentence: §6 or Impact Statement | reporting_requirement_unmet: section |
| S14 | Drop or soften "which is where people also get lost" | — | major (DA band) | text: §6 "which is where people also get lost" | 4 | DA (M4) | should_fix | sentence: §6 | claim_scope_unsupported: claim |

### Source-Traceability Checklist

- [ ] R1 — obligation `must_fix`: define the retrieved slice
- [ ] R2 — obligation `must_fix`: define core terms, one name per quantity
- [ ] R3 — obligation `must_fix`: metrics in words first
- [ ] R4 — obligation `must_fix`: frame DMI comparisons
- [ ] S1 — obligation `should_fix`: abstract's last sentence
- [ ] S2 — obligation `should_fix`: contributions list
- [ ] S3 — obligation `should_fix`: relation to the proposal
- [ ] S4 — obligation `should_fix`: conclusion scope
- [ ] S5 — obligation `should_fix`: counts, caption, caching
- [ ] S6 — obligation `should_fix`: navigation-depth heading
- [ ] S7 — obligation `should_fix`: cut run history
- [ ] S8 — obligation `should_fix`: background terms
- [ ] S9 — obligation `should_fix`: compress design internals
- [ ] S10 — obligation `should_fix`: failures by task content
- [ ] S11 — obligation `should_fix`: anecdotes to lessons
- [ ] S12 — obligation `should_fix`: macOS terms, stability procedure
- [ ] S13 — obligation `should_fix`: stakeholders
- [ ] S14 — obligation `should_fix`: "where people get lost"

### Response Letter Template
Respond to every item above in the R→A→C format of `templates/revision_response_template.md`.

---

## Part 3: Reviewer Report Summary (Appendix)

### Journal-Fit Review Report Summary
- Scores: D5 warn, D6 warn
- Key point: the results answer the proposal's questions in order, but the abstract and contributions use vocabulary the reader does not yet have.

### Reviewer 1 (Methodology) Summary
- Scores: D1 warn, D3 warn; receipts AR1–AR3 (GRIM) consistent
- Key point: one quantity has many names and the metrics come as formulas first; two token measures are mixed.

### Reviewer 2 (Domain) Summary
- Scores: D2 warn
- Key point: DMI is described correctly; the design section is pitched at a maintainer, while S4, the new part, is described by mechanism before purpose.

### Reviewer 3 (Perspective) Summary
- Scores: D4 warn
- Key point: good lessons told as debugging history; macOS terms and the stability procedure need a few words.

### Devil's Advocate Summary
- Scores: D3 warn; CRITICAL: none; MAJOR: M1–M4
- Key challenge: each headline number can be read in more than one way by a reader without the authors' vocabulary.

---

## Attachment: Suggested-Reference Check (advisory, #1001)

Suggested-reference check (script output, not a reviewer finding; #1001)
Seats read: R2, R3 (partial).
Not read:
- R2: the report has no suggested-references block.
- R3: the report has no suggested-references block.
No suggested reference could be read.

## Attachment: Reviewer Claim Check (advisory, #1002)

The reviewer claim check did not run: it needs a separate tool-less subagent, and none was dispatched in this session. Each quoted excerpt in the five cards' text anchors was instead checked to occur verbatim in the manuscript source (all found).

## Attachment: Acronym Check (advisory, #849)

Input: text extracted from the compiled PDF (the checker reads plain text only).

### Acronym check (advisory; no reply needed)
Coverage: body (partial)
Not in this input: English abstract, Chinese abstract.
Not checked:
- Body, line 106: LLM (the initials before its parentheses do not spell it)
- Body, line 1602: AV (the initials before its parentheses do not spell it)
- Body, line 1603: AS (the initials before its parentheses do not spell it)
- Body, line 1606: AH (the initials before its parentheses do not spell it)
- Body, line 1608: AG (the initials before its parentheses do not spell it)
- Body, line 1613: AP (the initials before its parentheses do not spell it)

| Scope | Line | Rule | Acronym | Uses |
|---|---|---|---|---|
| Body | 1 | Not defined | MacDMI | 17 |
| Body | 7 | Not defined | SWE | 3 |
| Body | 10 | Not defined | GUI | 45 |
| Body | 22 | Defined again | DMI | 61 |
| Body | 26 | Not defined | API | 9 |
| Body | 41 | Not defined | UI | 7 |
| Body | 50 | Not defined | RQ1 | 2 |
| Body | 63 | Not defined | RQ2 | 2 |
| Body | 67 | Not defined | RQ3 | 2 |
| Body | 79 | Not defined | MI | 1 |
| Body | 96 | Not defined | AX | 2 |
| Body | 144 | Not defined | DAG | 1 |
| Body | 156 | Not defined | AXIS | 2 |
| Body | 205 | Not defined | UIA | 2 |
| Body | 239 | Not defined | AXPres | 2 |
| Body | 273 | Not defined | AXPick | 1 |
| Body | 275 | Not defined | FOUND | 2 |
| Body | 275 | Not defined | NOT | 3 |
| Body | 276 | Not defined | ERROR | 1 |
| Body | 276 | Not defined | PARSE | 1 |
| Body | 316 | Not defined | BM25 | 2 |
| Body | 414 | Not defined | USD | 1 |
| Body | 644 | Not defined | ID | 1 |
| Body | 806 | Not defined | GPT | 5 |
| Body | 1061 | Not defined | ACM | 3 |
| Body | 1061 | Not defined | SIGIR | 1 |
| Body | 1079 | Defined after first use | AI | 5 |
| Body | 1082 | Not defined | DATA | 1 |
| Body | 1082 | Not defined | FM | 1 |
| Body | 1082 | Not defined | ICLR | 1 |
| Body | 1085 | Not defined | NLP | 1 |
| Body | 1122 | Not defined | IEEE | 1 |
| Body | 1136 | Not defined | AIWILD | 1 |
| Body | 1152 | Not defined | OS | 1 |
| Body | 1595 | Not defined | AC | 1 |
| Body | 1600 | Not defined | AA | 1 |
| Body | 1622 | Defined again | AI | 5 |
