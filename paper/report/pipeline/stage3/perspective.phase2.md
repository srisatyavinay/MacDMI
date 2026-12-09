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
trigger: "relevant neighbouring-field work or practical costs are only partly addressed, or stakeholder scope is left implicit"

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

criteria_binding_unavailable

Reviewer: Peer Reviewer 3 (software engineering: model-based GUI testing and GUI ripping; practical work with macOS accessibility in assistive-technology tooling). Calibration status: NOT_CALIBRATED.

Summary. Read from model-based GUI testing, the offline crawler is a GUI ripper with differential capture and a state-restore ladder, and the paper rediscovers that field's central difficulty: an event-flow model recorded in one state does not replay from another. The paper's diagnosis ("the right control on the wrong route") and its proposed fix (replay validation at build time) are sound. The paper would be stronger if it used that field's vocabulary and prior solutions, and if it stated more plainly who pays to keep the map current and which users and apps it leaves out.

### Strength 1: Accurate diagnosis of route failures
**Evidence Anchor**: text: §5.1 "Differential capture credits a click with everything that appears after it"
This is the state-dependence problem of event-flow models, explained concretely with an example route.

### Strength 2: Safety considered for crawling on a live machine
**Evidence Anchor**: text: §3.2 "a blocklist (\code{Save.*}, \code{Print.*}, Quit and similar) keeps destructive controls from being pressed"
Exploration that clicks every control on a real desktop is risky; the paper names the risk and the mitigation, and repeats it in the Impact Statement.

### Strength 3: Practical failure modes reported with fixes
**Evidence Anchor**: text: §6 "What we would fix next."
Each failure class comes with a concrete engineering remedy (route validation, document-level verification, toggle target state). Practitioners can act on these directly.

### W1: The crawler is not positioned against GUI-ripping and web-crawling practice on state restoration and replay
**Severity**: Minor
**Evidence Anchor**: text: §7 "GUI ripping reverse-engineers an application's windows and widgets into a GUI forest for testing"
**Confidence**: 4 — model-based GUI testing is my area.
Web and Android model inference faced the same problems: Crawljax restores state by reloading and replaying event paths, and DroidBot builds a UI transition graph by exploration. Their experience with flaky, state-dependent paths, and with replay as a validator, supports the paper's proposed fix and would make it a citation-backed design choice rather than future work. One or two sentences in §7 and §6 suffice.

### W2: The maintenance cost of the map is understated by the word "small"
**Severity**: Minor
**Evidence Anchor**: text: §5.1 "Hand configuration is small"
**Confidence**: 4 — rule-finding by observation is the expensive part of model-based testing in practice.
The same sentence says each rule was found by watching the crawler fail, and coverage after the rules is 51–83% (Table 3). The count of items is small. The effort to find them, and to repeat the crawl for every app version, is not reported (person-hours were dropped, as §4 discloses). Say plainly that the cost is in discovering rules, and that a new app version requires a re-crawl and possibly new rules.

### W3: Who benefits, who bears the cost and who is left out is left implicit
**Severity**: Minor
**Evidence Anchor**: text: Impact Statement "This work aims to make computer-use agents faster and more reliable"
**Confidence**: 3 — the facts are in the paper; only their framing is missing.
The beneficiaries (people who use agents on macOS) are implicit. The costs fall on whoever builds and maintains the map per app and version, and depend on app developers exposing stable `AXIdentifier`s: name-based identifiers broke under the French UI (§5.1). Left out are non-English interfaces (15–30% of routes replay in French) and apps with poor accessibility support, which the crawler cannot map. The Impact Statement could say this in two sentences. It could also note the positive side: agents that depend on accessibility metadata give app developers a reason to improve it, which also serves screen-reader users.

### W4: Evaluation and crawling share one machine and one app version
**Severity**: Minor
**Evidence Anchor**: text: §6 "One Mac, one app version"
**Confidence**: 3 — version drift is the usual way GUI models break in practice.
For a practitioner, the key unknown is how much of the forest survives an app update. Even a small check would make the stability section practically useful: replay the stored routes after a minor iWork update, if one has shipped since 2026-12-03. If not, state this as the first open question.

### Missing references

~~~yaml suggested-references
- title: "Crawling Ajax-based web applications through dynamic analysis of user interface state changes"
  authors: ["Mesbah, A.", "van Deursen, A.", "Lenselink, S."]
  year: 2012
  doi: "10.1145/2109205.2109208"
  arxiv_id: null
- title: "DroidBot: a lightweight UI-guided test input generator for Android"
  authors: ["Li, Y."]
  year: 2017
  doi: null
  arxiv_id: null
~~~
