contract_role: domain

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: warn
trigger: "domain terms or comparisons with prior work are introduced without the words that say what they are, or the design is described at a level of internal detail the results do not need"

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

Reviewer: Peer Reviewer 2 (Domain), a GUI-agent researcher who knows UFO2 and DMI. Calibration status: NOT_CALIBRATED.

Summary. The account of DMI is accurate and its numbers are quoted correctly. The design section, however, is pitched at someone maintaining the code: it lists action-selector strings, the full restore ladder, accessibility action names, fuzzy-matching weights and error-code names, most of which no result depends on. Meanwhile the one design element the results do depend on that is new, S4, is described by its mechanism (fusion, clause splitting, round-robin merge) before the reader is told plainly what the agent receives. The RQ3 failures are reported by task identifier, which a reader cannot decode without the appendix.

### Strength 1: DMI is summarised correctly and compactly
**Evidence Anchor**: text: §3 "DMI removes back edges to obtain a single-source DAG"
The offline/online split, externalization and the core topology are described faithfully.

### Strength 2: Prior numbers are quoted with their setting
**Evidence Anchor**: text: §1 "On 27 Microsoft Office tasks, DMI raised a UFO2 agent's success from 44.4\% to 74.1\%"
The reader learns DMI's task count and baseline along with its result.

### W1: S4 is described by its mechanism, not by what the agent gets
**Severity**: Major
**Evidence Anchor**: text: §4.4 "replaces it with the controls retrieved for each assigned sub-task"
**Confidence**: 5 — the query (the HostAgent's sub-task text) and the result (about 20 controls with their paths) must be assembled from four sentences.
Under-framed and over-detailed. Lead with one sentence: "S4 gives the agent, instead of the whole map, the 20 controls of the full forest whose descriptions are closest in meaning to its current sub-task (for example, 'set the opacity to 40%'), each shown with the path that reaches it; the agent can ask for 10 more with `search_controls`." Then compress the ranking to one sentence (embedding similarity combined with keyword matching, because control names are short). The clause splitting and round-robin merge can go.

### W2: Background introduces an acronym and an argument name it does not need
**Severity**: Minor
**Evidence Anchor**: text: §3 "(UNG) whose edges mean"
**Confidence**: 4
Under-framed. "UNG" is never used again. "Single-source DAG" and "back edges" can be "removes cycles". The `entry\_ref\_id` chain matters later (it causes all parse errors in §5.3), so explain it in words: "for a control inside a shared subtree, the agent also names the reference through which to enter it".

### W3: The conformance claim is stated at test-report detail
**Severity**: Minor
**Evidence Anchor**: text: §4 "yields exactly upstream's click paths"
**Confidence**: 4
Over-detailed. "Byte-identical ... at any externalization threshold" is a test log. Proposed: "On upstream's own Office forests, our pipeline reproduces upstream's output exactly."

### W4: The menu-identifier rule cites an internal string and count
**Severity**: Minor
**Evidence Anchor**: text: §4.1 "shared by up to 16 items"
**Confidence**: 4
Over-detailed. The lesson is "many menu items report their internal action name as their identifier, so several items share one; we use the visible name instead". The selector string and the count of 16 can go.

### W5: The restore ladder is listed step by step
**Severity**: Minor
**Evidence Anchor**: text: §4.2 "It climbs a ladder of increasingly expensive steps"
**Confidence**: 4
Over-detailed. The results use only one fact from it (how often a full relaunch was needed, §5.1). Proposed: "After each probe the crawler restores the starting state with the cheapest step that works, from pressing Escape or undoing the change up to relaunching the app on a fresh document."

### W6: Executor internals exceed what the results use
**Severity**: Minor
**Evidence Anchor**: text: §4.3 "vetoed by a differing"
**Confidence**: 4
Over-detailed. The fallback action names, fuzzy-matching weights, the error-code list and "11 tools" are not used by any result (§5.3 says fuzzy matching was never needed). Keep: reverse search from the screen, presses until the target appears, structured errors with a hint, and the MCP server.

### W7: The S2 comparison with DMI does not say which number is which
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "normalized steps 8.58 vs"
**Confidence**: 4
Under-framed. Say "(8.58 normalized steps with the forest vs. 7.94 without)".

### W8: Failures are reported by task identifier
**Severity**: Minor
**Evidence Anchor**: text: §5.3 "and never applied bold, which only one of five cells had"
**Confidence**: 5
Under-framed. `numbers\_ms\_mixed`, `pages\_ms\_body`, `keynote\_ms\_numbers` and `keynote\_title\_style` mean nothing in the main text. Name each by what it asks: "a Numbers task asking to make selected cells bold at 14 pt", "a Pages task setting body text to Times New Roman Italic", "a Keynote task that includes making a shape 50% opaque", "a Keynote task to make a slide title italic".

### W9: The parse-error explanation uses an argument name
**Severity**: Minor
**Evidence Anchor**: text: §5.3 "almost all a missing chain for a control in a shared subtree"
**Confidence**: 4
Under-framed. Say "all parse errors came from controls inside shared subtrees, where the agent left out the reference through which to enter the subtree".
