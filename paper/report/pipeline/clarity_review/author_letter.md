# Review Letter (clarity review)

## Decision

Major revision, of the wording only. This round asked one question: can a reader who has read only the project proposal follow the paper? The five reviewers agree that the evidence is clear and honestly reported, but the first page uses the authors' internal vocabulary before defining it, and parts of the design and results sections tell the reader how the system was debugged rather than what was found. No result, number or experiment needs to change. Cutting the internals and run history makes room for the few words each undefined term needs.

## Strengths

- The research questions are stated in the introduction and answered in the same order in the results, each with a one-line answer [§1; §5].
- The slide-number example (17 calls of searching in the GUI-only run, one declaration with the map) makes the main result concrete [§5.2].
- The paper relates itself to the proposal in a separate paragraph [§4].
- DMI and its numbers are described correctly, with their setting [§1; §3].
- Failures are explained by mechanism, and each port-introduced failure comes with a fix [§5.1; §5.3].
- Metric definitions follow DMI, and the interval method and its unit are stated [§4].

## Required Changes

The abstract and first page

1. [Abstract; §1; §4.4; §5.2] The sentence “The retrieved slice, at a third of the prompt, keeps most of the reduction.” does not say what the slice is a slice of, how it is retrieved, or which prompt it is a third of. Say that the fourth interface gives the agent only the controls of the map closest in meaning to its current sub-task, each with its path, instead of the whole map; that this cuts the prompt tokens per agent call to about a third; and that it keeps most of the reduction in LLM calls. In §4.4, lead with this sentence and compress the ranking mechanism to one sentence.
2. [Abstract; §1; §4; §5] Several terms are used before they are defined: navigation forest, the four interfaces, surfaces, and navigation calls. Give each a few words at first use (for example, the forest is a map of which click reveals which control, with one path to every control). Use one name per quantity throughout: the map is called forest, core topology, map and slice in different places, and the calls beyond the three fixed ones are called navigation calls, core steps and core LLM calls.

Metrics and comparisons

3. [§4 Metrics] The metrics appear as formulas before their meaning. Open with plain words: core steps are the calls a run spends on the task itself; normalized core steps average them over the tasks every interface solved, so that interfaces are compared on the same tasks; Δ is the percentage change against S1. Then give the formula.
4. [Abstract; §5.2; §8] Whenever a DMI number is compared, name the metric and say that the tasks, models and baseline differ. In the comparison with DMI's forest-only ablation, say which number is with the forest and which without.

## Suggested Changes

5. [Abstract] Rewrite the last sentence: identifiers survive relaunching the app and resizing the window, but only 60–75% of the stored click paths reach their control when replayed after a restart.
6. [§1] Rewrite the contributions list in plain words, and complete the fragment at the end of contribution 4 (“are not” what).
7. [§4] In the relation to the proposal, add that crawls ran on the evaluation Mac with a blocklist rather than in an isolated environment, that S1 corresponds to the proposal's accessibility-tree baseline, and that the second model was added.
8. [§8] Write that DMI's design carries over, and say in a clause that its effect on success could not be tested here.
9. [§5.2; Table 2] Say what the task counts such as 16/18 in the results count (fewer core steps than S1 on 16 of the 18 tasks); explain the task counts in the Table 2 caption; define prompt caching in a clause.
10. [§5.2] Replace the heading “The gain follows navigation depth” with the comparison actually made: the gain appears on multi-surface tasks and not on single-surface ones.
11. [§4; §5.1; Figure 2] Cut run history: the Pages crawl's cap and resume, the order in which rule updates were applied, and the cause of the two re-run attempts.
12. [§3] Drop the acronym UNG, say that DMI removes cycles, and explain the subtree reference in words.
13. [§4] Compress the design internals to what the results use: conformance in one clause, the menu-identifier rule as a lesson, the state restore in one sentence, and the executor without action names, matching weights, error-code names or the tool count.
14. [§5.3] Name each failed task by what it asks, not by its identifier, and explain the parse errors in words.
15. [§5.1; §6] Replace the debugging anecdotes with their lessons: rules were found by watching the crawler fail; drop the sentence on run loops and Screen View; state the toggle lesson without the dropped task.
16. [§4.1; §5.1] Gloss the macOS terms at first use (developer-assigned identifier, formatting sidebar, pop-up panel, attached dialog), and describe the stability procedure and the coverage exclusions in plain words.
17. [§6 or Impact Statement] In one sentence, say who maintains the map for each app version and which interfaces (non-English) and apps (poor accessibility data) fall outside the results.
18. [§6] The clause that multi-surface tasks are where people also get lost has no source; drop it or state it as an expectation.

## Questions for the Authors

- Which single name should the paper use for the map: navigation forest, or map with forest given once as DMI's term?

## Appendix

### How This Review Was Run

Five AI-simulated reviewer roles ran: the course instructor as Journal-Fit Reviewer, three peer reviewers (methodology, domain, and macOS accessibility with technical writing) and a Devil's Advocate, followed by an editorial synthesis. All roles ran in one session on one model family, one after another, so later roles could see earlier reports. The decision label followed the panel contract's rule mechanically. This letter is for reading; a re-review uses the decision package, not this letter.

### Limits of This Review

The review is AI-simulated and not calibrated against human reviewers. It reviewed clarity only, at the authors' request, and did not re-examine the statistics or the related work. The roles are not independent of each other or of the authors' drafting assistant, so agreement between them is weak evidence.

### Reviewer Summaries

- Course instructor: the results answer the proposal's questions in order, but the abstract and contributions use vocabulary the reader does not yet have.
- Methodology reviewer: one quantity has many names, the metrics come as formulas first, and two token measures are mixed.
- Domain reviewer: DMI is described correctly; the design section is pitched at a maintainer, while the retrieval variant is described by mechanism before purpose.
- macOS accessibility and writing reviewer: good lessons told as debugging history; macOS terms and the stability procedure need a few words.
- Devil's Advocate: no critical issue; each headline number can be read in more than one way by a reader without the authors' vocabulary.

### Advisory Checks

- Suggested-reference check: no reviewer suggested a reference in this round.
- Reviewer claim check: did not run (it needs a separate subagent); every anchored quotation in the reports was checked to occur verbatim in the manuscript instead.
- Acronym check: run on text extracted from the PDF; it lists terms used without a definition (for example GUI, API, UIA, DAG and BM25) for the authors to consider.

### Item Map

| Item | Record ref |
|------|------------|
| 1 | R1 |
| 2 | R2 |
| 3 | R3 |
| 4 | R4 |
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
