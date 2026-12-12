contract_role: methodology

## Dimension Scores

### D1: methodology_rigor
score: warn
trigger: "the design is sound but a metric, interval or comparison is stated only by formula, by symbol or by an undefined term, so a reader must reconstruct it"

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: warn
trigger: "a claim names a quantity the paper does not define or measure, or uses a different definition in different sections"

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Peer Reviewer 1 (Methodology), reading for whether the metrics and comparisons can be followed by someone outside the project. Calibration status: NOT_CALIBRATED.

Summary. The design is sound and the paper reports its intervals, its exclusions and its null results. The problem for a reader is that the same quantity appears under several names ("steps", "LLM calls", "core steps", "navigation calls", "normalized core steps", "core LLM calls") and two token measures (per call and per run) are used side by side, so a percentage often cannot be placed without returning to §4. Several result sentences also give a count ("fewer on 12 tasks") without its denominator or its unit.

### Strength 1: Metric definitions follow the prior work exactly
**Evidence Anchor**: text: §4 "Following DMI, success rate (SR) is over all runs"
Adopting DMI's definitions makes the comparison with Office meaningful, and the paper says so.

### Strength 2: Intervals and their unit are stated
**Evidence Anchor**: text: §4 "which treats tasks as the unit of variation"
The reader is told what was resampled and why.

### W1: The metrics are given as formulas before they are explained in words
**Severity**: Major
**Evidence Anchor**: text: §4 "let $T_m$ be the tasks that every interface solved at least once"
**Confidence**: 5 — the plain-word meaning of "normalized" and of Δ appears nowhere else.
Under-framed. A reader meets $T_m$, $c_{s,t}$ and a ratio of sums before learning why they exist. Proposed opening: "Core steps are the LLM calls a run spends on the task itself: all calls minus the three that every run spends on assigning, reporting and verifying. Because an unsolved task has no step count, we compare interfaces only on the tasks that all of them solved, and call this average normalized core steps; Δ is its percentage change against S1." Then keep the formula.

### W2: One quantity has many names
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "Normalized core LLM calls per task (calls beyond the three fixed ones)."
**Confidence**: 5
Under-framed. The abstract says "navigation calls", Table 2 says "Core", the text says "core steps", Figure 3 says "core LLM calls". Pick "core steps" (defined once as "calls beyond the three fixed ones") and use it everywhere; use "LLM calls" only for the total.

### W3: "A third of the prompt" mixes two token measures
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "Retrieval keeps most of the gain at a third of the prompt."
**Confidence**: 5 — Figure 4 reports prompt tokens per AppAgent call (31.2K to 10.9K); Table 2 reports total tokens per successful run (130K to 57K).
Under-framed. Say "a third of the prompt tokens per agent call" here and in the abstract, so the reader does not try to match it with Table 2.

### W4: Task counts do not say what was fewer
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "so this result is fragile"
**Confidence**: 4
"Fewer on 16/18 tasks" and "fewer calls on only 6/18 tasks" (§5.2) read as fractions of something unnamed. Write "S3 needed fewer core steps than S1 on 16 of the 18 tasks".

### W5: "Prompt caching" is used without saying what it does
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "prompt caching absorbs much of it"
**Confidence**: 4
Under-framed. One clause: "the provider's prompt caching, which bills a repeated prompt prefix at a discount".

### W6: A paragraph heading claims a quantity the paper does not measure
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "The gain follows navigation depth"
**Confidence**: 4 — depth is not measured per task; the suites differ in depth and in the number of changes asked for.
The heading reads as a measured relation. Say what was compared: "The gain appears on multi-surface tasks, not on single-surface ones".

### W7: The re-run disclosure is told as run history
**Severity**: Minor
**Evidence Anchor**: text: §4 "the app was not found running after a reset"
**Confidence**: 3
Over-detailed. The disclosure matters; its cause does not. "Two runs that failed before the agent's first call were re-run; no agent failure was re-run."

### W8: The Table 2 caption's task counts are unexplained
**Severity**: Minor
**Evidence Anchor**: text: Table 2 caption "Terra 18 and 12 tasks"
**Confidence**: 4
Under-framed: say "(Terra: all 18 multi-surface and all 12 single-surface tasks; Luna: 16 and 12)", so the reader knows these are the common-task sets for the two suites.

### Coverage Receipt
Polarity: none empty. Dimensions examined: D1 (metric definitions, interval method, disclosures, comparisons in §5.2 and Table 2) and D3 (whether claims in the abstract, results and conclusion use the same quantities).
## Arithmetic Receipts

### AR1
procedure_id: grim
evidence_anchor: table: Table 2, row Terra S1 GUI-only (multi-surface), column Steps
reported_inputs: mean LLM calls 10.19; successful runs N = 36 (Solved 36/36); integer call counts; precision 2 decimals
assumptions: steps are integer call counts averaged without weights over the 36 successful runs, as the Table 2 caption states; rounding rule unstated, and 10.19 is not at a rounding boundary so half-up and half-even give the same interval
derivation: 10.19 × 36 = 366.84; candidate integer totals 366 and 367 give 366/36 = 10.1667 and 367/36 = 10.1944; 10.1944 rounds to 10.19
derived_value_or_range: 367/36 = 10.1944
comparison_rule: an attainable mean must fall in the rounding interval of the reported value at 2 decimals
rounding_interval: [10.185, 10.195)
nearest_achievable: 366/36 = 10.1667 and 367/36 = 10.1944
status: consistent

### AR2
procedure_id: grim
evidence_anchor: table: Table 2, row Luna S1 GUI-only (multi-surface), column Steps
reported_inputs: mean LLM calls 9.26; successful runs N = 34 (Solved 34/36); integer call counts; precision 2 decimals
assumptions: steps are integer call counts averaged without weights over the 34 successful runs; rounding rule unstated, and 9.26 is not at a rounding boundary
derivation: 9.26 × 34 = 314.84; 314/34 = 9.2353 and 315/34 = 9.2647; 9.2647 rounds to 9.26
derived_value_or_range: 315/34 = 9.2647
comparison_rule: an attainable mean must fall in the rounding interval of the reported value at 2 decimals
rounding_interval: [9.255, 9.265)
nearest_achievable: 314/34 = 9.2353 and 315/34 = 9.2647
status: consistent

### AR3
procedure_id: grim
evidence_anchor: table: Table 2, row Luna S3 GUI+DMI (single-surface), column Steps
reported_inputs: mean LLM calls 6.74; successful runs N = 23 (Solved 23/24); integer call counts; precision 2 decimals
assumptions: steps are integer call counts averaged without weights over the 23 successful runs; rounding rule unstated, and 6.74 is not at a rounding boundary
derivation: 6.74 × 23 = 155.02; 155/23 = 6.7391 and 156/23 = 6.7826; 6.7391 rounds to 6.74
derived_value_or_range: 155/23 = 6.7391
comparison_rule: an attainable mean must fall in the rounding interval of the reported value at 2 decimals
rounding_interval: [6.735, 6.745)
nearest_achievable: 155/23 = 6.7391 and 156/23 = 6.7826
status: consistent
