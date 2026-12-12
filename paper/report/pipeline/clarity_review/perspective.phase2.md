contract_role: perspective

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: warn
trigger: "specific platform terms, bug accounts or run histories need framing or cutting, or stakeholders are left implicit"

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Peer Reviewer 3 (Cross-disciplinary / Practical), a macOS accessibility practitioner who teaches technical writing. Calibration status: NOT_CALIBRATED.

Summary. The paper's lessons are good ones: a crawler can store the right control behind the wrong route; text fields that apply a value only on commit fool a declaration that checks the control; rules found by watching the crawler fail cost coverage. But several of these lessons arrive wrapped in the story of how the team found them (time caps, resumed crawls, rule updates applied after measurement, run-loop bugs, a dropped task). A reader needs the lesson, not the debugging log. Separately, a few macOS terms are used bare, and the stability measurement uses three internal terms in one sentence.

### Strength 1: Failures are explained by mechanism
**Evidence Anchor**: text: §5.1 "The crawl stores \emph{the right control on the wrong route}."
This sentence is the kind of lesson a practitioner can reuse.

### Strength 2: Each port-introduced failure comes with a fix
**Evidence Anchor**: text: §5.3 "each has a concrete fix"
The reader leaves §5.3 knowing what to change.

### W1: The Pages crawl time carries its run history
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "(a 25-minute capped run, then a resume)"
**Confidence**: 5
Over-detailed. The number of minutes is the result; how the run was split is not. Delete the parenthesis.

### W2: The configuration rules are told as debugging anecdotes
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "a colour panel that recoloured text on every swatch probe"
**Confidence**: 4
Over-detailed. Keep the point ("each rule was found by watching the crawler fail, so a new app needs a human in the loop") and drop the three anecdotes, or keep one.

### W3: The stability caveat describes the order of engineering changes
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "the inserter rule and serialization changes were applied afterwards without re-crawling"
**Confidence**: 4
Over-detailed. Proposed: "Stability was measured on the crawls before the final configuration rules were applied, so the replay rates describe the crawler rather than exactly the forests used in the runs." The same applies to the Figure 2 caption.

### W4: The stability measurement uses three undefined terms
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "replaying sampled core leaves from a fresh start reaches only"
**Confidence**: 5
Under-framed. "Core leaves", "fresh start" and "the leaf's own context" (Figure 2) need words: "we sampled 20 end controls per app from the map, relaunched the app with the starting selection, pressed the stored path, and checked that the control appeared".

### W5: The coverage paragraph explains exclusions in crawler vocabulary
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "inspectors of objects that gallery probes inserted"
**Confidence**: 4
Under-framed. Say "sidebars for objects the crawler itself inserted while probing the insert menus, colour swatches, and table cell-reference tabs".

### W6: macOS terms are used bare
**Severity**: Minor
**Evidence Anchor**: text: §4.1 "when present, else the name"
**Confidence**: 4
Under-framed. `AXIdentifier` ("an identifier the app's developer assigns"), inspector ("the formatting sidebar"), popover and sheet ("a pop-up panel" and "a dialog attached to the window") each need a few words at first use. `AXPress`, `AXPick` and `AXShowMenu` can be "the control's accessibility press action".

### W7: The macOS-differences paragraph ends with two implementation bugs
**Severity**: Minor
**Evidence Anchor**: text: §6 "a process without a run loop sees stale front-most and running-application lists"
**Confidence**: 5
Over-detailed. These are setup problems, not findings. Delete the last sentence of "What macOS changed".

### W8: The toggle fix is justified by a dropped task
**Severity**: Minor
**Evidence Anchor**: text: §6 "an earlier task was dropped from our suites because"
**Confidence**: 4
Over-detailed as told; the lesson is valuable. Proposed: "... set rather than flipped: declaring an already-checked menu item turns it off."

### W9: Who maintains the map and who is outside its scope is not stated together
**Severity**: Minor
**Evidence Anchor**: text: Impact Statement "This work aims to make computer-use agents faster and more reliable"
**Confidence**: 3
The paper's results imply three groups without naming them: the person who must re-crawl and re-configure each app version (§5.1), users of non-English interfaces, where identifiers and routes degrade (§5.1), and apps whose accessibility data are poor. One sentence in the Discussion or Impact Statement would make this explicit.
