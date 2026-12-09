contract_role: methodology

## Dimension Scores

### D1: methodology_rigor
score: warn
trigger: "the design is sound but limited, for example few repetitions, intervals that ignore a variance source, a task set that bounds generality, or secondary claims resting on few units"

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: warn
trigger: "some claims are stated more strongly than their evidence"

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Peer Reviewer 1 (empirical methods for LLM-agent benchmarks: small paired designs, bootstrap inference, run-to-run variance). Calibration status: NOT_CALIBRATED.

Summary. The design is a within-task comparison with the model held fixed, which is the right design for the question. The metric follows DMI and is defined precisely: core steps over the tasks every interface solved, with a ratio-of-sums change and a task-level percentile bootstrap. Exclusions and re-runs are disclosed. I recomputed several reported means from their stated N (receipts below), and they are consistent. My concerns are about how much the headline numbers depend on a few tasks, and about one interpretive claim the design does not test. Both can be addressed from the existing logs; no new runs are needed.

### Strength 1: Paired, model-fixed design with a defined unit of analysis
**Evidence Anchor**: text: §4 Metrics "which treats tasks as the unit of variation"
Each task is run under every interface and model, and inference resamples tasks. This matches the claim being made (a change in effort per task) and avoids pooling runs as if they were independent tasks.

### Strength 2: Disclosure of exclusions and re-runs
**Evidence Anchor**: text: §4 "no agent failure was re-run"
The two set-aside attempts are counted, described and explained, and the rule (only pre-first-call infrastructure failures are re-run) is stated.

### Strength 3: Null result reported with its interval
**Evidence Anchor**: text: §5.2 "its interval includes zero for both models"
The single-surface comparison is reported as inconclusive rather than as a small gain.

### W1: The headline magnitude rests on three Keynote tasks; no sensitivity analysis is reported
**Severity**: Major
**Evidence Anchor**: table: Table 5, rows keynote_ms_numbers, keynote_ms_show and keynote_ms_fade, column Terra S1
**Confidence**: 5 — arithmetic from Table 5 (core steps = calls − 3; Terra solved all 18 multi-surface tasks in every interface).
From Table 5, Terra's multi-surface core-step totals are 129.5 (S1), 88.0 (S2) and 53.0 (S3), reproducing Table 2's 7.19, 4.89 and 2.94. Three Keynote tasks (S1 calls 19.5, 15.5 and 27.0) contribute 53 of S1's 129.5. Without them, S3's change is 45.5/76.5 − 1 ≈ −41% instead of −59%, and S2's is 77.5/76.5 − 1 ≈ +1% instead of −32%. The direction of the S3 effect is robust (fewer calls on 16 of 18 tasks). But the reported magnitude, and the entire S2 effect, come from three tasks where Terra's GUI agent searched for one menu item. The paper says S2 is "fragile" but gives no number. Minimum remedy: report a leave-these-tasks-out (or leave-one-task-out) sensitivity for the multi-surface Δ of each interface. The logs already contain this. State in the text that S2's effect is three tasks.

### W2: "The gain follows navigation depth" is not tested by the design
**Severity**: Major
**Evidence Anchor**: text: §5.2 "The gain follows navigation depth"
**Confidence**: 4 — the two suites differ in more than one factor, as §4 describes them.
The two suites differ in at least two ways at once. Multi-surface tasks cross surfaces (depth), and they also ask for three or four changes instead of one. No analysis separates the two, and depth is never measured per task. The S3/S1 contrast is therefore equally consistent with "the gain grows with the number of targets declared in one call". Minimum remedy: either rephrase as "on multi-surface tasks", or relate each task's reduction to a logged depth measure from the existing logs. Candidate measures are the number of presses on the targets' forest paths (the executor logs these), the number of surfaces, and the number of sub-checks. A stronger option: add one multi-target single-surface contrast already in the suite (`pages_title_style` asks for three properties on one surface, and Terra's S3 took more calls than S1 there).

### W3: Stability rates on 20 leaves are reported without uncertainty
**Severity**: Minor
**Evidence Anchor**: figure: Figure 2b, bars for each app and condition
**Confidence**: 4 — binomial interval width at n = 20.
With 20 leaves per app, a 60% replay rate (12/20) has a 95% Wilson interval of roughly 39–78%, so the apps' replay rates are not distinguishable from each other. Add intervals or counts (k/20) to the figure. The abstract's range should not read as a precise estimate.

### W4: Within-task run variance is not reflected in the intervals
**Severity**: Minor
**Evidence Anchor**: text: §6 "the bootstrap treats tasks as the unit and does not model run-to-run variance within a task"
**Confidence**: 4 — standard two-level resampling argument.
This is disclosed. A two-level bootstrap (resample tasks, then runs within each task) can be computed from the existing logs and would show whether the intervals widen materially. Report it, at least for the multi-surface S3 and S4 contrasts.

### W5: Time and cost comparisons lack intervals and the run order is not reported
**Severity**: Minor
**Evidence Anchor**: absence: §4 Models and protocol — expected the order in which interfaces were run (interleaved or in blocks) and intervals for the time and cost changes; checked §4, §5.2 Time and cost, Table 2 caption
**Confidence**: 3 — latency drift of a hosted API over a day is plausible but not shown.
Per-call latency through a hosted provider can drift over a day. If interfaces ran in blocks, the time comparison (per-call latency 4.8 s in S1 vs 6.7 s in S3) is partly confounded with time of day. State the run order, and give bootstrap intervals for the time and cost changes as for core steps.

### W6: The model-strength generalisation rests on two models
**Severity**: Minor
**Evidence Anchor**: text: §6 "Weak models benefit most from moving mechanism into code"
**Confidence**: 4 — two models are one contrast, and the S2 contrast is three tasks (W1).
A claim about weak and strong models in general needs more than one pair of models. Rephrase it as an observation about Terra and Luna.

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
