contract_role: da

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: warn
trigger: "an alternative explanation or scope limit is acknowledged but not reflected in the headline framing"

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Devil's Advocate (fixed seat). Calibration status: NOT_CALIBRATED.

What the paper does well. It discloses almost every limit I would raise: the task suite was built to need deep navigation, success is at the ceiling, runs were repeated only twice, the failure labels are unconfirmed, and stability was measured before the final rule update. My challenge is therefore about where these disclosures sit, not whether they exist.

**Strongest counter-argument.** The headline result can be read as a property of the task set rather than of declarative interfaces. The authors wrote 18 multi-surface tasks, each requiring three or four changes on at least two surfaces, with the target object pre-selected. On those tasks the GUI-only agent is not worse at acting; it is worse at knowing where one setting lives. The paper's own example shows this. Terra spent 17 calls on one task looking for "show slide numbers on all slides", and that task plus two other Keynote tasks account for 53 of Terra's 129.5 S1 core steps (Table 5). Give the GUI agent the map as text (S2) and Terra's S1 surplus on those tasks disappears. So the large S1-to-S3 drop, the number set against DMI's 43.5%, mixes two things: a few knowledge gaps that any hint would close, and the mechanical benefit of declaring. A sceptic would conclude that the paper shows "a map helps an agent find buried settings", which is not new, and that the macOS port's own contribution is smaller than the headline suggests. The best evidence against this sceptic is in the paper but not reported as a number. The S3-vs-S2 contrast holds the map fixed and adds only declarations. From Table 2 it is about −40% for Terra and −29% for Luna, and for Terra it barely changes without the three Keynote tasks (Table 5). The paper leads with its most fragile contrast and leaves its most robust one unquantified.

**Ignored alternative explanations.** (1) Knowledge, not mechanism, explains most of the S1-to-S3 gap on the outlier tasks (above). (2) Multiple targets per call, not depth, may explain why multi-surface tasks gain and single-surface tasks do not: one `visit` declares several targets at once, and single-surface tasks mostly ask for one change. (3) Luna's weaker S2 result may reflect prompt length (Luna's S2 prompts are the longest in Table 2) rather than model strength.

**Missing stakeholder perspectives.** The paper assumes the people who benefit are users whose tasks look like the multi-surface suite. Who bears the maintenance cost, and which languages and apps fall outside, appear only in Limitations.

**Minor issues (not tabled).** (a) Luna labelled its own failures as the LLM judge; a judge from the same model as the agent may share its blind spots. The authors checked the labels, but a different judge model would remove the question. (b) The stability numbers describe crawls before the final rule update. This is disclosed in the caption, but the abstract reports them without the qualifier. (c) The paper's one-shot comparison (17% vs DMI's 61%) is explained by the logs, but it also undercuts the "about what DMI achieved" framing; say so in the same place.

**Observations (non-defects).** The single-surface suite is a genuine control and the paper reports its null result. The executor's reliability numbers come from the logs and are not in dispute.

#### CRITICAL
| # | Dimension | Issue Description | Evidence Anchor | Confidence |
|---|-----------|-------------------|-----------------|------------|

#### MAJOR
| # | Dimension | Issue Description | Evidence Anchor | Confidence |
|---|-----------|-------------------|-----------------|------------|
| M1 | D3 | The headline reduction and its comparison with DMI depend on the authors' task construction and on three Keynote tasks; the scope limit is disclosed in Limitations but the abstract and conclusion state the number without it. Remedy: state in the abstract that the suite was built to need deep navigation, and report the reduction without the three tasks. | text: Abstract "On tasks that cross several surfaces, DMI cuts the stronger model's LLM calls by" | 4 — arithmetic from Table 5 and the paper's own disclosure |
| M2 | D3 | Unsupported premise about who benefits: the practical relevance of the main result assumes multi-surface tasks are common and hard for users, but no evidence is given, and the paper says existing benchmarks mostly ask for one change. Remedy: cite evidence or rephrase as a hypothesis about where the method would matter. | text: §6 "which is where people also get lost" | 4 — the claim has no citation or data in the paper |
| M3 | D3 | Overgeneralisation: the Discussion states a general rule about weak and strong models from two models, and the S2 contrast behind it comes from three tasks. Remedy: restate it as an observation about Terra and Luna, with the fragility attached. | text: §6 "strong models benefit from the knowledge alone" | 4 — two models form one contrast |
| M4 | D3 | RQ2 asks whether the gain comes from the forest as knowledge or from the declarative interface, but the S3-vs-S2 contrast, which answers it directly and is robust to the outlier tasks, is reported only qualitatively. Remedy: report S3 vs S2 with a bootstrap interval for both models and lead the declarative claim with it. | text: §5.2 "Declarations still add to the map for both models" | 4 — computed from Table 2 and Table 5 |

