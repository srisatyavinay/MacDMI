contract_role: domain

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: warn
trigger: "comparisons with prior results are made across unlike settings without enough caveat, or some related work or terminology is imprecise"

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Peer Reviewer 2 (GUI and computer-use agents; Windows UIA-based agents in the UFO line; OSWorld-style benchmarks). Calibration status: NOT_CALIBRATED. Reference date: the manuscript reports runs on 3 December 2026 [§4]; coverage date for missing works is 2026-12-09. Every work suggested below was published in 2024 or earlier.

Summary. The port is faithful to DMI in the parts that matter: identifier construction, back-edge removal, cost-based externalization, the core topology, `visit` semantics and the three-call overhead. It is conformance-tested against upstream at the byte level, which is rare and valuable. DMI's numbers are reported correctly. The macOS-specific decisions (selector-identifier replacement, surface tagging instead of z-order, contexts for selection-dependent inspectors) are well motivated and, in my view, the paper's main domain contribution. My concerns are about how the results are set against DMI's, and about related work on agent-computer interfaces for desktop agents.

### Strength 1: Faithful, conformance-tested port
**Evidence Anchor**: text: §3 "our serializer and entry-reference data are byte-identical to upstream's"
This lets a reader attribute differences between the Office and iWork results to the platform and tasks rather than to the reimplementation.

### Strength 2: Correct platform reasoning
**Evidence Anchor**: text: §3.1 "Closed macOS menus are enumerable, so the crawler reads the menu bar without clicking it."
The section shows a working knowledge of NSAccessibility behaviour that the original DMI paper only asserted would map naturally.

### Strength 3: Accurate account of the ported system
**Evidence Anchor**: text: §2 "so DMI defines \emph{core steps} as LLM calls minus three"
The background section summarises DMI's offline and online phases and its metric accurately and briefly.

### W1: The match with DMI's −43.5% is presented as if like-for-like
**Severity**: Major
**Evidence Anchor**: text: §5.2 "close to DMI's"
**Confidence**: 4 — DMI's evaluation setting, as the paper itself summarises it in §1 and §2.
DMI's −43.5% came from OSWorld-W Office tasks with GPT-5 models, where the GUI-only baseline solved under half the tasks. Steps were averaged over a different success set. Here the tasks were written to cross surfaces, the models differ, the baseline succeeds almost always, and the mean is over successful runs. Two effects of similar size under such different conditions do not show the same effect; the similarity may be coincidental. The abstract and the conclusion repeat the comparison. Minimum remedy: keep DMI's number as context but say explicitly that the settings differ (tasks, models, baseline success), and drop "close to" and "about what DMI achieved" as evidence of carry-over.

### W2: "Stronger" and "weaker" are assumed, and the ablation contrast rests on a fragile effect
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "This is the reverse of DMI's ablation"
**Confidence**: 3 — model capability is not measured in the paper.
The paper calls Terra the stronger model and Luna the smaller one, but reports no capability measure. Terra's S2 gain is described as fragile in the same paragraph. "The reverse of DMI's ablation" should be softened to "unlike DMI's ablation, in our setting...", with the fragility attached.

### W3: Related work omits agent-computer interfaces for desktop agents that run on macOS
**Severity**: Minor
**Evidence Anchor**: absence: §7 Related work — expected desktop agents that define their own agent-computer interface or run on macOS with accessibility input (for example Agent S and OS-Copilot) and the Windows Agent Arena benchmark; checked §1, §7, the bibliography
**Confidence**: 4 — these are standard references in the computer-use agent literature.
Agent S introduced an explicit agent-computer interface over the accessibility tree and evaluated on OSWorld, including macOS. OS-Copilot built a self-improving agent on macOS. Windows Agent Arena is the Windows counterpart of OSWorld that UFO-line work reports on. Positioning against Agent S's interface design would sharpen the claim that declarations, not just a better action space, are what help.

### W4: A universal claim about macOS MCP servers rests on one citation
**Severity**: Minor
**Evidence Anchor**: text: §1 "expose only imperative clicks, typing and key presses"
**Confidence**: 3 — the MCP server ecosystem changes quickly.
Either cite a survey of servers checked (with date) or soften to "the open-source servers we examined".

### W5: The paper does not discuss why the GUI baseline is so much stronger than on Office
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "success here cannot separate the interfaces"
**Confidence**: 3 — candidate explanations are plausible but untested here.
For the field, the interesting question is why the S1 baseline nearly always succeeds where DMI's solved under half. Candidates: easier tasks with the target pre-selected, a newer model generation, or the UFO2-style observation with the labelled control list. A short paragraph with the evidence available (for example, the single-surface tasks drawn from simple edits) would help readers judge how far the efficiency result generalises.

### Missing references

~~~yaml suggested-references
- title: "Agent S: An Open Agentic Framework that Uses Computers Like a Human"
  authors: ["Agashe, S."]
  year: 2024
  doi: null
  arxiv_id: "2410.08164"
- title: "OS-Copilot: Towards Generalist Computer Agents with Self-Improvement"
  authors: ["Wu, Z."]
  year: 2024
  doi: null
  arxiv_id: "2402.07456"
- title: "Windows Agent Arena: Evaluating Multi-Modal OS Agents at Scale"
  authors: ["Bonatti, R."]
  year: 2024
  doi: null
  arxiv_id: "2409.08264"
~~~
