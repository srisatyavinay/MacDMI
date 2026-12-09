# Review Letter

## Decision

Major revision. All five reviewers found the system, the evaluation and the reporting sound, and none found a defect that invalidates the main result. Four points need revision. The conclusion and abstract claim more carry-over from DMI than an efficiency-only result can show. The match with DMI's Office number is offered as evidence across unlike settings. The headline reduction depends on three Keynote tasks. The claim that the gain follows navigation depth is not tested. All of these can be fixed from the existing logs and by rewriting; no new runs are needed.

## Strengths

- The port is conformance-tested against upstream DMI at the byte level, so differences from the Office results can be attributed to platform and tasks rather than to the reimplementation [§3].
- The design is paired, with the model held fixed and tasks as the unit of inference; exclusions and re-runs are disclosed [§4].
- The single-surface null result is reported with its interval rather than as a small gain [§5.2].
- Every number, table and figure is generated from the run logs [Author Contributions].
- The route-instability analysis explains a mechanism (differential capture credits side effects) that matters for any exploration-built navigation model [§5.1].
- Practical failures come with concrete fixes, and the safety of crawling on a live machine is addressed [§3.2; §6].
- Recomputed step means in Table 2 are consistent with their stated numbers of runs [Table 2].

## Required Changes

Scope of the headline claims

1. [§8; Abstract] The conclusion opens with “DMI carries over to macOS.” DMI's largest Office effect was on success, which is at the ceiling here, so this cannot be shown. Say what carried over (the build pipeline, and fewer LLM calls on multi-surface tasks) and that the effect on success could not be tested.
2. [Abstract; §5.2; §8] The reduction is called “close to DMI's” and later about what DMI achieved, but tasks, models and baseline success all differ. Keep DMI's number as context, state that the settings differ, and do not present the similarity as evidence of carry-over.

Analyses that the existing logs support

3. [§5.2; Table 5] Three Keynote tasks contribute 53 of Terra's 129.5 S1 core steps. Without them, the S3 change is about −41% instead of −59%, and the S2 change is about +1% instead of −32%. Report this sensitivity (or a leave-one-task-out version) for every interface, and say that Terra's S2 effect comes from three tasks.
4. [§5.2; §6] “The gain follows navigation depth” is not tested. The two suites differ both in surfaces crossed and in the number of changes requested, and depth is not measured per task. Either rephrase it as a result on multi-surface tasks, or relate each task's reduction to a logged depth measure such as presses on the target paths, surfaces crossed, or sub-checks.

## Suggested Changes

5. [§1] Add one sentence saying what is new relative to DMI: the retrieved slice and the route-instability mechanism.
6. [Figure 3] Neighbouring value labels run together; remove them where error bars are shown, or stagger them.
7. [§4, page 4] The four-item interface list is stretched vertically; fix the column balancing.
8. [Abstract] The abstract gives two reductions but compares only one with DMI; say which metric DMI's number refers to, or keep one metric.
9. [Figure 2] Give the stability rates as counts out of 20 or with binomial intervals, and qualify the range in the abstract.
10. [§5.2; §6] Report a two-level bootstrap (tasks, then runs within each task) for the multi-surface S3 and S4 contrasts.
11. [§4; §5.2] State the order in which the interfaces were run on 3 December, and give intervals for the time and cost changes.
12. [§5.2; §6] Restate the claim about weak and strong models as an observation about Terra and Luna, soften the comparison with DMI's ablation, and note that the S2 effect is fragile.
13. [§7] Add Agent S, OS-Copilot and Windows Agent Arena, and position declarations against an agent-computer interface.
14. [§1] The claim that open-source macOS MCP servers expose only imperative actions rests on one citation; support it with the servers checked and a date, or soften it.
15. [§5.2 or §6] Add a short paragraph on why the GUI baseline nearly always succeeds here when DMI's solved under half its Office tasks.
16. [§6; §7] Cite GUI-ripping and web-crawling work on state restoration and replay (Crawljax, DroidBot) to support the proposed route validator.
17. [§5.1] “Hand configuration is small” understates the cost: say that the effort lies in discovering rules and that each app version needs a re-crawl.
18. [Impact Statement] Name who benefits, who bears the maintenance cost, and who is left out (non-English interfaces, apps with poor accessibility support).
19. [§5.1 or §6] If an iWork update has shipped since the runs, check route replay after it; otherwise name version robustness as the first open question.
20. [§6] The claim that multi-surface tasks are “which is where people also get lost” has no support; cite evidence or rephrase it as a hypothesis.
21. [§5.2; Table 2] Report the S3-versus-S2 contrast with a bootstrap interval for both models; it isolates the declarative interface and, for Terra, barely changes without the three Keynote tasks.

## Questions for the Authors

- Were the interfaces run interleaved or in blocks on 3 December?
- What explains the near-ceiling success of the GUI baseline: easier tasks, the newer models, or the labelled control list?
- Has an iWork update shipped since the runs, and do the stored routes still replay after it?
- How large is the S3-versus-S2 contrast with an interval, for each model?

## Appendix

### How This Review Was Run

Five AI-simulated reviewer roles ran: a Journal-Fit Reviewer, three peer reviewers (methodology, domain, practical and cross-disciplinary) and a Devil's Advocate, followed by an editorial synthesis. All roles ran in one session on one model family, one after another, so later roles could see earlier reports, and the same session wrote the manuscript. The decision followed the panel contract's rule mechanically. This letter is for reading; a re-review or the revision coach uses the decision package, not this letter.

### Limits of This Review

The review is AI-simulated and not calibrated against human reviewers. The whole manuscript was read, including the figures and appendix tables. The roles are not independent of each other or of the authors' drafting session, so agreement between them is weak evidence.

### Reviewer Summaries

- Journal-Fit Reviewer: careful, traceable work whose conclusion claims more carry-over than an efficiency-only result supports; the retrieval slice and the route finding deserve more weight.
- Methodology reviewer: a sound paired design; the headline magnitude rests on three tasks, and the navigation-depth claim is untested.
- Domain reviewer: a faithful, conformance-tested port; the match with DMI's numbers is presented across unlike settings, and some related work is missing.
- Practical and cross-disciplinary reviewer: the crawler meets GUI ripping's classic replay problem; cite that work and state maintenance cost and stakeholder scope plainly.
- Devil's Advocate: no critical issue; the gain over the GUI baseline mixes knowledge gaps on a few tasks with the declarative mechanism, and the robust S3-versus-S2 contrast should lead.

### Advisory Checks

- Suggested-reference check: all five works the reviewers suggested were found in a bibliographic index.
- Reviewer claim check: did not run (it needs a separate subagent); every anchored quotation in the reports was checked to occur verbatim in the manuscript instead.
- Acronym check: run on text extracted from the PDF; it lists terms used without a definition (for example GUI, API, UIA and BM25) for the authors to consider.

### Item Map

| Item | Record ref |
|------|------------|
| 1 | R1 |
| 2 | R4 |
| 3 | R2 |
| 4 | R3 |
| 5 | S1 |
| 6 | S2 |
| 7 | S3 |
| 8 | S4 |
| 9 | S5 |
| 10 | S6 |
| 11 | S7 |
| 12 | S8 |
| 13 | S9 |
| 14 | S10 |
| 15 | S11 |
| 16 | S12 |
| 17 | S13 |
| 18 | S14 |
| 19 | S15 |
| 20 | S16 |
| 21 | S17 |
