# Editorial Decision Package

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
| blind_to_peer_outputs | false (seats were written one after another; R1, R2, R3 and DA could see earlier cards) |
| model_family_distinct | false (one family: claude) |
| provider_distinct | false (one provider: anthropic) |
| human_distinct | false (no human reviewer) |

Correlated-error disclosure: all model-executed review seats used one model family; role separation does not remove correlated-error risk. The same session also wrote the manuscript and ran the Stage 2.5 integrity check, so the panel is not independent of the author. Agreement between seats is not evidence of independent judgement.

## Part 1: Editorial Decision Letter

Dear Authors,

Thank you for the manuscript "MacDMI: Declarative Model Interfaces for LLM Agents on macOS" (ICML 2026 template, preprint; CSE 585 project report). It was reviewed through five role-separated seats: a Journal-Fit Reviewer, three peer reviewers (methodology, domain, practical and cross-disciplinary) and a Devil's Advocate. Their execution provenance is reported above and is not reduced to a binary independence claim. No submission venue was confirmed, so no venue-alignment claim is made.

### Decision: Major Revision

### Consensus Analysis

#### Points of Agreement (Consensus)
None. No sub-claim was raised by three or four of the non-DA reviewers.

#### Below the Consensus Bar (#1100)
- [CORROBORATED] R1, R2 — The general claim about weak and strong models rests on two models; the "reverse of DMI's ablation" contrast depends on a fragile S2 effect, and model strength is not measured — SC-6
  - DA-corroborated: the DA's MAJOR row M3 reports the same sub-claim. The DA is not an independent seat and does not change the count. Transported severities: R1 Minor, R2 Minor, DA Major.
- [SINGLE-REVIEWER] EIC — The conclusion's "DMI carries over to macOS" is broader than the evidence, because the success effect could not be tested — SC-1
- [SINGLE-REVIEWER] R2 — The match with DMI's −43.5% is presented as like-for-like across different tasks, models and baseline success — SC-2
  - DA-corroborated: the DA's MAJOR row M1 reports the same sub-claim (the DMI comparison depends on task construction). Transported severities: R2 Major, DA Major.
- [SINGLE-REVIEWER] R1 — The headline magnitude depends on three Keynote tasks, and no sensitivity analysis is reported; without them, Terra's S3 change is about −41% and S2's about +1% — SC-3
  - DA-corroborated: the DA's MAJOR row M1 reports the same dependence. Transported severities: R1 Major, DA Major.
- [SINGLE-REVIEWER] R1 — "The gain follows navigation depth" is not tested; depth is confounded with the number of requested changes — SC-5
- [SINGLE-REVIEWER] R1 — Stability rates on 20 leaves are reported without uncertainty — SC-9
- [SINGLE-REVIEWER] R1 — Within-task run variance is not in the intervals — SC-10
- [SINGLE-REVIEWER] R1 — Time and cost changes lack intervals, and the run order is not reported — SC-11
- [SINGLE-REVIEWER] EIC — The most novel contributions (S4, route instability) are under-weighted — SC-12
- [SINGLE-REVIEWER] EIC — Overlapping value labels in Figure 3 — SC-13
- [SINGLE-REVIEWER] EIC — Stretched list layout on page 4 — SC-14
- [SINGLE-REVIEWER] EIC — The abstract gives two reductions but compares only one with DMI — SC-15
- [SINGLE-REVIEWER] R2 — Related work omits agent-computer interfaces for desktop agents on macOS and the Windows Agent Arena benchmark — SC-16
- [SINGLE-REVIEWER] R2 — A universal claim about macOS MCP servers rests on one citation — SC-17
- [SINGLE-REVIEWER] R2 — Why the GUI baseline is far stronger than on Office is not discussed — SC-18
- [SINGLE-REVIEWER] R3 — The crawler is not positioned against GUI-ripping and web-crawling practice on state restoration and replay — SC-19
- [SINGLE-REVIEWER] R3 — "Hand configuration is small" understates the maintenance cost — SC-20
- [SINGLE-REVIEWER] R3 — Who benefits, who bears the cost and who is left out is left implicit — SC-21
- [SINGLE-REVIEWER] R3 — One machine and one app version; robustness to app updates is untested — SC-22

Devil's Advocate rows with no non-DA counterpart (recorded, not counted): M2, an unsupported premise that multi-surface tasks are common and hard for people; M4, the S3-vs-S2 contrast that answers RQ2's decomposition question is not quantified.

#### Points of Disagreement
None. No reviewer disputed another's finding, so no arbitration was needed.

### Decision Rationale

The decision is mechanical under the reviewer_full contract: four mandatory dimensions (methodology, domain accuracy, argumentative coherence, and contribution) each scored warn, which fires F3 (Major Revision). No seat scored block, and the Devil's Advocate filed no CRITICAL issue.

The panel's findings agree in substance. The system, the evaluation and the reporting are sound, and every seat names real strengths: a byte-level conformance test against upstream, a paired design with a defined unit of analysis, disclosed exclusions, a reported null result, and a diagnosed mechanism for route failures. What needs revision is how the results are framed against their evidence.

Four findings drive the decision. (1) The conclusion's "DMI carries over" claims more than an efficiency result can show (SC-1). (2) The match with DMI's −43.5% is offered as evidence across unlike settings (SC-2). (3) The headline magnitude, and the whole S2 effect, depend on three Keynote tasks (SC-3). (4) "The gain follows navigation depth" is not tested by a design in which depth and the number of changes vary together (SC-5).

The Devil's Advocate adds that the cleanest test of the declarative interface, S3 against S2, is robust to the outlier tasks yet unquantified (M4). It is a constructive point: the paper's strongest evidence is under-used.

All required revisions can be made from the existing logs (sensitivity analyses, intervals, one added contrast) and by rewriting the abstract, conclusion and discussion. None requires new runs. The decision does not rest on confidence values; they are scope disclosures only.

### Blocking Issues (0–3, immutable source order)

| Transport ref | Blocking issue | Source reviewer(s) | Evidence anchor | Resolving roadmap item |
|---------------|----------------|--------------------|-----------------|------------------------|
| R1 | The conclusion claims that DMI carries over, but the success effect was untestable | EIC | text: §8 "DMI carries over to macOS." | REV-1 |
| R2 | The headline magnitude rests on three Keynote tasks; no sensitivity analysis | R1 (DA-corroborated) | table: Table 5, rows keynote_ms_numbers, keynote_ms_show and keynote_ms_fade, column Terra S1 | REV-2 |
| R3 | "The gain follows navigation depth" is untested | R1 | text: §5.2 "The gain follows navigation depth" | REV-3 |

R4 (the DMI comparison, REV-4) is also required; it is listed in the roadmap rather than here because this table holds at most three rows.

---

## Part 2: Revision Roadmap

> Items are in immutable source order (seat order EIC, R1, R2, R3, DA, then finding order). `R<n>` and `S<n>` are transport references, not ranks. The machine `revision-roadmap/1.1` JSON core was not emitted: the manuscript has no bound block manifest, so `proposed_targets[]` cannot be filled. This markdown roadmap is the record.

### Required Revisions (Must Fix)

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Rewrite the conclusion's first sentence and align the abstract: say what carried over (the build pipeline, fewer LLM calls on multi-surface tasks) and that the effect on success could not be tested | SC-1 | major | text: §8 "DMI carries over to macOS." | 4 — editorial claim scope | EIC | must_fix | sentence: §8, Abstract | claim_scope_unsupported: claim |
| R2 | Report a sensitivity analysis of the multi-surface Δ for each interface without the three Keynote outlier tasks (or leave-one-task-out); state that S2's Terra effect comes from three tasks | SC-3 | major | table: Table 5, rows keynote_ms_numbers, keynote_ms_show and keynote_ms_fade, column Terra S1 | 5 — arithmetic from Table 5 | R1 | must_fix | re_analysis: §5.2, generated numbers | evidence_gap_remains: claim |
| R3 | Rephrase "the gain follows navigation depth" as "on multi-surface tasks", or relate each task's reduction to a logged depth measure (presses on target paths, surfaces, sub-checks) | SC-5 | major | text: §5.2 "The gain follows navigation depth" | 4 — suites differ in more than one factor | R1 | must_fix | re_analysis: §5.2, §6 | claim_scope_unsupported: claim |
| R4 | Keep DMI's −43.5% as context only; state that tasks, models and baseline success differ; drop "close to" and "about what DMI achieved" as evidence of carry-over (abstract, §5.2, §8) | SC-2 | major | text: §5.2 "close to DMI's" | 4 — DMI's setting as summarised in §1–§2 | R2 | must_fix | sentence: Abstract, §5.2, §8 | interpretive_ambiguity_remains: claim |

### Suggested Revisions (Should Fix)

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|---|---|---|---|---|---|---|---|---|
| S1 | One introduction sentence stating what is new relative to DMI (S4, route-instability mechanism) | SC-12 | minor | text: §1 "A retrieval variant" | — | EIC | should_fix | sentence: §1 | reader_traceability_reduced: section |
| S2 | Remove or stagger the overlapping value labels in Figure 3 | SC-13 | minor | figure: Figure 3a and 3b, bar value labels | — | EIC | should_fix | section: Figure 3 generator | editorial_conformance_unmet: figure |
| S3 | Fix the stretched interface list on page 4 | SC-14 | minor | text: §4 "All four share the UFO2-style agent, observation and action schema" | — | EIC | should_fix | sentence: §4 layout | editorial_conformance_unmet: section |
| S4 | Say which metric DMI's 43.5% corresponds to, or keep one metric in the abstract | SC-15 | minor | text: Abstract "its navigation calls by" | — | EIC | should_fix | sentence: Abstract | interpretive_ambiguity_remains: section |
| S5 | Add counts (k/20) or binomial intervals to the stability figure and qualify the abstract's range | SC-9 | minor | figure: Figure 2b, bars for each app and condition | 4 — binomial width at n=20 | R1 | should_fix | re_analysis: Figure 2 | reporting_requirement_unmet: figure |
| S6 | Report a two-level bootstrap (tasks, then runs within task) for the multi-surface S3 and S4 contrasts | SC-10 | minor | text: §6 "the bootstrap treats tasks as the unit and does not model run-to-run variance within a task" | 4 | R1 | should_fix | re_analysis: §5.2 | reporting_requirement_unmet: claim |
| S7 | State the run order of interfaces on 3 December and give intervals for the time and cost changes | SC-11 | minor | absence: §4 Models and protocol — expected the order in which interfaces were run (interleaved or in blocks) and intervals for the time and cost changes; checked §4, §5.2 Time and cost, Table 2 caption | 3 | R1 | should_fix | re_analysis: §4, §5.2 | method_reproducibility_unresolved: section |
| S8 | Restate the model-strength rule as an observation about Terra and Luna, soften "the reverse of DMI's ablation", and attach the fragility | SC-6 | minor | text: §6 "Weak models benefit most from moving mechanism into code" | 4 | R1, R2 (DA M3 corroborating, major) | should_fix | sentence: §5.2, §6 | claim_scope_unsupported: claim |
| S9 | Add Agent S, OS-Copilot and Windows Agent Arena to related work and position declarations against an agent-computer interface | SC-16 | minor | absence: §7 Related work — expected desktop agents that define their own agent-computer interface or run on macOS with accessibility input (for example Agent S and OS-Copilot) and the Windows Agent Arena benchmark; checked §1, §7, the bibliography | 4 | R2 | should_fix | section: §7, refs | reader_traceability_reduced: section |
| S10 | Soften or support the claim about open-source macOS MCP servers | SC-17 | minor | text: §1 "expose only imperative clicks, typing and key presses" | 3 | R2 | should_fix | sentence: §1 | claim_scope_unsupported: claim |
| S11 | Add a short paragraph on why the GUI baseline nearly always succeeds here | SC-18 | minor | text: §5.2 "success here cannot separate the interfaces" | 3 | R2 | should_fix | section: §5.2 or §6 | interpretive_ambiguity_remains: section |
| S12 | Cite GUI-ripping and web-crawling work on replay and state restoration (Crawljax, DroidBot) in §7 and §6 | SC-19 | minor | text: §7 "GUI ripping reverse-engineers an application's windows and widgets into a GUI forest for testing" | 4 | R3 | should_fix | sentence: §6, §7 | reader_traceability_reduced: section |
| S13 | Say that the configuration cost is in discovering rules and that each app version needs a re-crawl | SC-20 | minor | text: §5.1 "Hand configuration is small" | 4 | R3 | should_fix | sentence: §5.1 | interpretive_ambiguity_remains: claim |
| S14 | Name in the Impact Statement who benefits, who bears the maintenance cost, and who is left out (non-English UIs, apps with poor accessibility) | SC-21 | minor | text: Impact Statement "This work aims to make computer-use agents faster and more reliable" | 3 | R3 | should_fix | sentence: Impact Statement | reporting_requirement_unmet: section |
| S15 | Check replay after an app update, or name version robustness as the first open question | SC-22 | minor | text: §6 "One Mac, one app version" | 3 | R3 | consider | new_data: §5.1 or sentence: §6 | evidence_gap_remains: claim |
| S16 | Support or rephrase the premise that multi-surface tasks are where people get lost | — | major (DA band) | text: §6 "which is where people also get lost" | 4 | DA (M2) | should_fix | sentence: §6 | claim_scope_unsupported: claim |
| S17 | Report the S3-vs-S2 contrast with a bootstrap interval for both models and lead the declarative claim with it | — | major (DA band) | text: §5.2 "Declarations still add to the map for both models" | 4 | DA (M4) | should_fix | re_analysis: §5.2, Table 2 | evidence_gap_remains: claim |

### Source-Traceability Checklist

- [ ] R1 — obligation `must_fix`: scope the conclusion and abstract to what carried over
- [ ] R2 — obligation `must_fix`: sensitivity of Δ to the three Keynote tasks
- [ ] R3 — obligation `must_fix`: rephrase or test "follows navigation depth"
- [ ] R4 — obligation `must_fix`: caveat the DMI −43.5% comparison
- [ ] S1 — obligation `should_fix`: say what is new relative to DMI
- [ ] S2 — obligation `should_fix`: Figure 3 labels
- [ ] S3 — obligation `should_fix`: page 4 list layout
- [ ] S4 — obligation `should_fix`: abstract metric for the DMI comparison
- [ ] S5 — obligation `should_fix`: stability uncertainty
- [ ] S6 — obligation `should_fix`: two-level bootstrap
- [ ] S7 — obligation `should_fix`: run order, time and cost intervals
- [ ] S8 — obligation `should_fix`: model-strength claim
- [ ] S9 — obligation `should_fix`: related work on agent-computer interfaces
- [ ] S10 — obligation `should_fix`: MCP server claim
- [ ] S11 — obligation `should_fix`: why the baseline is strong
- [ ] S12 — obligation `should_fix`: GUI-ripping and crawling citations
- [ ] S13 — obligation `should_fix`: configuration cost wording
- [ ] S14 — obligation `should_fix`: stakeholders in the Impact Statement
- [ ] S15 — obligation `consider`: app-update robustness
- [ ] S16 — obligation `should_fix`: premise about where people get lost
- [ ] S17 — obligation `should_fix`: quantify S3 vs S2

### Response Letter Template
Respond to every item above in the R→A→C format of `templates/revision_response_template.md`.

---

## Part 3: Reviewer Report Summary (Appendix)

### Journal-Fit Review Report Summary
- Scores: D5 warn, D6 warn
- Key point: careful, traceable work whose conclusion claims more carry-over than an efficiency-only result supports; the retrieval slice and the route finding deserve more weight.

### Reviewer 1 (Methodology) Summary
- Scores: D1 warn, D3 warn; receipts AR1–AR3 (GRIM) consistent
- Key point: sound paired design; the headline magnitude rests on three tasks, and "follows navigation depth" is untested.

### Reviewer 2 (Domain) Summary
- Scores: D2 warn
- Key point: a faithful, conformance-tested port; the match with DMI's numbers is presented across unlike settings, and some related work is missing.

### Reviewer 3 (Perspective) Summary
- Scores: D4 warn
- Key point: the crawler meets GUI ripping's classic replay problem; cite that work, and state maintenance cost and stakeholder scope plainly.

### Devil's Advocate Summary
- Scores: D3 warn; CRITICAL: none; MAJOR: M1–M4
- Key challenge: the S1-to-S3 gain mixes knowledge gaps on a few tasks with the declarative mechanism; the robust S3-vs-S2 contrast should lead.

---

## Attachment: Suggested-Reference Check (advisory, #1001)

Suggested-reference check (script output, not a reviewer finding; #1001)
Seats read: R2, R3 (complete).

| Seat | # | Reference | Result |
|---|---|---|---|
| R2 | 1 | Agashe, S. (2024) "Agent S: An Open Agentic Framework that Uses Computers Like a Human" arXiv:2410.08164 | Found in an index |
| R2 | 2 | Wu, Z. (2024) "OS-Copilot: Towards Generalist Computer Agents with Self-Improvement" arXiv:2402.07456 | Found in an index |
| R2 | 3 | Bonatti, R. (2024) "Windows Agent Arena: Evaluating Multi-Modal OS Agents at Scale" arXiv:2409.08264 | Found in an index |
| R3 | 1 | Mesbah, A. et al. (2012) "Crawling Ajax-based web applications through dynamic analysis of user interface state changes" doi:10.1145/2109205.2109208 | Found in an index |
| R3 | 2 | Li, Y. (2017) "DroidBot: a lightweight UI-guided test input generator for Android" | Found in an index |

"Found" means an index holds a record with this DOI or arXiv ID and title, or with this title. It does not show that the work supports the recommendation, or that the authors and year are right.

## Attachment: Reviewer Claim Check (advisory, #1002)

The reviewer claim check did not run: it needs a separate tool-less subagent, and none was dispatched in this session. Each anchored quotation in the five cards was instead checked to occur verbatim in the manuscript source (all found).

## Attachment: Acronym Check (advisory, #849)

Input: text extracted from the compiled PDF (the checker reads plain text only).

### Acronym check (advisory; no reply needed)
Coverage: body (partial)
Not in this input: English abstract, Chinese abstract.
Not checked:
- Body, line 66: LLM (the initials before its parentheses do not spell it)
- Body, line 89: UNG (the initials before its parentheses do not spell it)
- Body, line 536: WCRE (the initials before its parentheses do not spell it)
- Body, line 551: ICML (the initials before its parentheses do not spell it)
- Body, line 718: AV (the initials before its parentheses do not spell it)
- Body, line 719: AS (the initials before its parentheses do not spell it)
- Body, line 722: AH (the initials before its parentheses do not spell it)
- Body, line 724: AG (the initials before its parentheses do not spell it)
- Body, line 729: AP (the initials before its parentheses do not spell it)

| Scope | Line | Rule | Acronym | Uses |
|---|---|---|---|---|
| Body | 1 | Not defined | MacDMI | 18 |
| Body | 7 | Not defined | SWE | 3 |
| Body | 8 | Not defined | GUI | 43 |
| Body | 11 | Defined again | DMI | 58 |
| Body | 15 | Not defined | API | 9 |
| Body | 21 | Not defined | UI | 8 |
| Body | 27 | Defined after first use | AI | 6 |
| Body | 34 | Not defined | RQ1 | 2 |
| Body | 37 | Not defined | RQ2 | 1 |
| Body | 42 | Not defined | RQ3 | 2 |
| Body | 49 | Not defined | cOS | 2 |
| Body | 50 | Not defined | MI | 1 |
| Body | 60 | Not defined | AX | 2 |
| Body | 92 | Not defined | DAG | 1 |
| Body | 123 | Not defined | UIA | 2 |
| Body | 136 | Not defined | AXPres | 2 |
| Body | 145 | Not defined | BM25 | 2 |
| Body | 160 | Not defined | AXPick | 1 |
| Body | 165 | Not defined | FOUND | 2 |
| Body | 165 | Not defined | NOT | 3 |
| Body | 166 | Not defined | ERROR | 1 |
| Body | 166 | Not defined | PARSE | 1 |
| Body | 188 | Not defined | ID | 1 |
| Body | 385 | Not defined | GPT | 5 |
| Body | 459 | Not defined | AXIS | 2 |
| Body | 498 | Not defined | ACM | 3 |
| Body | 498 | Not defined | SIGIR | 1 |
| Body | 508 | Not defined | GUIr | 1 |
| Body | 511 | Not defined | DATA | 1 |
| Body | 511 | Not defined | FM | 1 |
| Body | 511 | Not defined | ICLR | 1 |
| Body | 516 | Not defined | NLP | 1 |
| Body | 536 | Not defined | IEEE | 1 |
| Body | 549 | Not defined | AIWILD | 1 |
| Body | 565 | Not defined | OS | 1 |
| Body | 711 | Not defined | AC | 1 |
| Body | 716 | Not defined | AA | 1 |
| Body | 738 | Defined again | AI | 6 |
