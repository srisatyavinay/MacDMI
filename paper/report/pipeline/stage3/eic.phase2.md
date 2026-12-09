contract_role: eic

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: warn
trigger: "specific passages, figures or tables are unclear"

### D6: venue_fit_and_contribution
score: warn
trigger: "the contribution is real but its novelty or significance is undersold, oversold in places"

## Review Body

criteria_binding_unavailable

Reviewer: Journal-Fit Reviewer (senior researcher in LLM agents and ML systems; field-general, no confirmed venue). Calibration status: NOT_CALIBRATED.

Summary. The paper ports the Declarative Model Interface (DMI) from Windows UI Automation to the macOS Accessibility API, adds a retrieval variant that replaces the full navigation map with a per-sub-task slice, and evaluates four interfaces with two models on 30 iWork tasks (480 runs). The work is careful, honest about its limits, and unusually traceable: every number is generated from logs. Its main weakness as a contribution is framing. The evidence supports "DMI's efficiency gain and its build pipeline carry over to macOS on tasks whose targets are off-screen". The conclusion's unqualified sentence goes further than that, because the reliability effect that made DMI's Office result notable cannot be measured here (success is at the ceiling). The most novel elements (the retrieval slice and the finding that a quarter to two-fifths of crawled routes do not replay) deserve more weight than the port itself. The paper is a good fit for a workshop or a systems-for-agents track as it stands, and a clear course report.

### Strength 1: Clear research questions answered in order
**Evidence Anchor**: text: §1 "We test it."
The three RQs (build, efficiency, failures) are stated up front and the Results section answers them in the same order, each with a bold one-line claim. A reader can find the answer to each question quickly.

### Strength 2: Traceability of every number
**Evidence Anchor**: text: Author Contributions "the module that generates every number, table and figure in this paper from the run logs"
For an empirical agent paper this is a real strength: a reader can regenerate the tables, and the paper discloses re-runs and exclusions.

### Strength 3: Honest scoping of negative and null results
**Evidence Anchor**: text: §5.2 "On single-surface tasks the change is small and its interval includes zero for both models"
The paper reports the single-surface null result, the fragile S2 result and its own port-introduced failures instead of hiding them.

### Strength 4: A finding with value beyond the port
**Evidence Anchor**: text: §5.1 "The failures are not identifier drift."
The route-instability analysis explains a mechanism (differential capture credits side effects) that applies to any exploration-based navigation model, not only to macOS.

### W1: The conclusion's headline claim is broader than the evidence
**Severity**: Major
**Evidence Anchor**: text: §8 "DMI carries over to macOS."
**Confidence**: 4 — editorial judgement of claim scope against the paper's own stated limits.
DMI's largest Office effect was on success (44.4% to 74.1%). Here success is at the ceiling in every interface, which the Limitations paragraph says plainly. The conclusion's first sentence, and the abstract's comparison with DMI's 43.5%, will be read as "DMI's results carry over", which the evaluation cannot show. Minimum remedy: rewrite the first sentence of the conclusion (and align the abstract) to say what carried over: the build pipeline, and the reduction in LLM calls on multi-surface tasks. Then state in one clause that the effect on success could not be tested.

### W2: The most novel contributions are under-weighted in the framing
**Severity**: Minor
**Evidence Anchor**: text: §1 "A retrieval variant"
The contributions list leads with the port. The retrieval slice (S4) and the route-instability finding are what a reader of the field has not seen before. One sentence in the introduction should say what is new relative to DMI. The abstract could also give the route finding its mechanism, not only its rate.

### W3: Overlapping value labels in Figure 3
**Severity**: Minor
**Evidence Anchor**: figure: Figure 3a and 3b, bar value labels
In the rendered PDF, neighbouring value labels run together (for example the single-surface Luna group and the Numbers group in panel b), so they read as one number. Drop the labels where error bars are shown, or stagger or shrink them.

### W4: Stretched list layout on page 4
**Severity**: Minor
**Evidence Anchor**: text: §4 "All four share the UFO2-style agent, observation and action schema"
The four-item interface list in §4 is spread vertically with large gaps in the rendered PDF (flush-bottom column balancing). It looks unfinished; use ragged-bottom layout or rebalance the floats.

### W5: The abstract gives two reductions but compares only one with DMI
**Severity**: Minor
**Evidence Anchor**: text: Abstract "its navigation calls by"
The abstract reports a reduction in total LLM calls (compared with DMI's 43.5%) and a larger reduction in navigation (core) calls with a CI. A reader skimming the abstract may take the larger number as the DMI-comparable one. Say which metric DMI's number refers to, or keep only one metric in the abstract.

### Coverage Receipt
Polarity: none empty; both strengths and weaknesses are listed. Dimensions examined: D5 (structure, figures, tables, template and page limit: main text ends on page 8 under the ICML preprint template) and D6 (contribution, novelty against DMI, scope of claims).
