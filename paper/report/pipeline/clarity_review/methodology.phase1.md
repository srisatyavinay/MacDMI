## Contract Paraphrase

D1 methodology_rigor: seen through how methods and metrics are explained, this asks whether the experimental design, the handling of logged data, the reported statistics and the material released for reproduction are good enough for peer review in this field, and whether a reader can follow how each was done. It is mandatory and only the methodology seat scores it.

D2 domain_accuracy: seen through how methods and metrics are explained, this asks whether domain claims match current evidence, whether prior systems and their reported numbers are described correctly, and whether field terminology is used correctly and explained. It is mandatory and owned by the domain seat.

D3 argumentative_coherence: seen through how methods and metrics are explained, this asks whether the central thesis holds together, whether each claim is carried by the evidence offered for it, whether any fallacy undermines the main line, and whether a premise the core claim relies on, including who gains, who pays and who is excluded, is left unsupported. It is mandatory; the devil's advocate owns it and the methodology seat may also score it.

D4 cross_disciplinary_relevance: seen through how methods and metrics are explained, this asks whether readers from neighbouring fields can follow the framing and definitions, and whether claims that borrow from other fields are backed. It is high priority and scored by the perspective seat.

D5 writing_and_structure: seen through how methods and metrics are explained, this asks whether the manuscript is well organised and clearly written, whether its figures and tables do their job, and whether it follows the conventions of the required format. It is normal priority and scored by the editorial seat.

D6 venue_fit_and_contribution: seen through how methods and metrics are explained, this asks whether the work suits the configured venue and makes an original, significant contribution for its readers. It is mandatory and scored by the editorial seat; with no confirmed venue, fit is judged against the course report's purpose and peer-reviewed venues of the field in general.

## Scoring Plan

### D1: methodology_rigor
dimension_id: D1
what_to_look_for: metrics defined in plain words before their formulas, the unit of analysis and the interval method stated, each comparison naming its conditions, model and task set, exclusions and re-runs disclosed briefly, and released code and logs named
what_triggers_block: the main metric cannot be understood from the text, or a comparison is reported without saying what it compares
what_triggers_warn: the design is sound but a metric, interval or comparison is stated only by formula, by symbol or by an undefined term, so a reader must reconstruct it
what_triggers_fatal: reported results cannot be traced to logged data or the data were altered or selected after seeing outcomes

### D3: argumentative_coherence
dimension_id: D3
what_to_look_for: each headline claim is phrased so that its measured quantity is clear, causal or general wording matches the design, and claims in abstract, results and conclusion use the same definitions
what_triggers_block: a central conclusion cannot be matched to any reported measurement
what_triggers_warn: a claim names a quantity the paper does not define or measure, or uses a different definition in different sections
what_triggers_fatal: the core thesis is refuted by the paper's own data

criteria_binding_unavailable

[CONTRACT-ACKNOWLEDGED]
