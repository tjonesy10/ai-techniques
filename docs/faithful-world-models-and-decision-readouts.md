# Faithful world models and specialized decision readouts

Four primary PDFs reviewed on 2026-12-27. These are author-reported experiments, not lab replications. The common architectural question is which component should represent the world, execute an operation, select a decision, and communicate its outcome.

## 1. World-model validity versus accuracy

[Djaffal et al., Evaluating LLM-Generated World Models for Neuro-Symbolic Reasoning, v1](https://arxiv.org/abs/2611.14419v1), Tables 1–3, §7. On a small authored POSG game set, 124/135 first attempts satisfied the contract; after repair, 134/135 passed the mechanical audit. Of those 134, only 28 matched authored references exactly and mean structural F1 was .366. Comparing reachable structure to depth three revealed invented actions/states and missing structure that simple format and checklist checks missed. The reference imposes a granularity choice; equivalent models may score differently; authors did not measure downstream planning effects or fully validate semantic judgments with humans.

**Implication:** a planner being correct relative to its model does not make the model correct. In our text-first setting, test independently authored reachable transitions, counterexamples involving omitted or invented rules, and outcomes after policy changes. For equivalent representations, compare permitted observable actions and outcomes rather than state names. Exact provenance and fresh observational tests are not optional.

## 2. Executable skills and structured neural assembly

[Bochkov, Beyond the Parameter Monolith: Reconstructive Memories, Executable Skills, and Residual Assembly for Language Models, v2](https://arxiv.org/abs/2610.04012v2), Tables 1–3, §7. Frozen codec workers, an exact VM and residual assembly share responsibility. In the VM return diagnostic (128 examples per range, length controlled), global return vectors delivered 8.59% in-range and 6.25% wider-range numeric match; token+character positional observations delivered 100% and 88.28%. The algorithm had already executed correctly; this isolates the neural readout, not end-to-end solver learning. Codec positional memory reached 48.60% teacher-forced token accuracy versus 12.15% for repeated dense cells and 55.41% for an oracle answer buffer. Cells are lossy and larger than original token IDs; selected evidence, supplied coordinates, external length control and unmatched training budgets constrain inference.

**Implication:** expose typed, ordered exact tool results to the communication model, but preserve the exact output outside the model. X347–X350 separate inference from release; similarly, evaluate whether a narrator faithfully binds a tool's result rather than giving credit just for execution. Raw text and exact deterministic serialization are mandatory baselines.

## 3. Decision models are not uniformly good verifiers

[Laskar et al., Can Decision Models Replace LLMs in Real-World Contact Center Classification and Judging Tasks?, v1](https://arxiv.org/abs/2611.22949v1), Tables 2–6. Mean six classification accuracies: OpenJev 27B 75.9%, Qwen 3.8 27B 78.6%; OpenJev-Flash 9B 71.1% at reported local A100 median .40s versus 1.22s for OpenJev and 1.58s for Qwen. Intent answerable accuracy OpenJev 92.2% vs Qwen 86.4%, but abstention recall 27.1% vs 81.3%. GPT-6-Luna-Decisions agreed with itself on preferred response after order reversal in only 48.9%; Gemini-3.8-Flash 83.5%. API price estimates are publication-specific, local cost not provided. Private PII-redacted call data, partly synthetic intents and no live outcomes limit replication.

**Implication:** choosing a known option, detecting when none is valid, and judging unsupported claims deserve distinct tests. Test options in both orders and use an external authority check; do not turn classification confidence into authorization. X273/X277 already show analogous failure modes.

## 4. Fast decisions, cognitive behavior and action rules

[Hou and Yamada, CogJev, v3](https://arxiv.org/abs/2611.00911v3), Table 3, §4.3 and limitations. 24 tasks/27 modes; on 26 directional targets, Nox and Intern each fail to beat Uniform on three; stricter checks reduce their robust superiority counts to 20/23 and 18/23. On WCST Nox autonomous accuracy 32.14%, yet human prediction NLL 1.552 vs uniform 1.386; Minitaur human prediction NLL 1.344. Best policy, predictive human model and explanation renderer need not be the same component. One-token matched generation adds little overhead relative to direct decisions, so compare equal token budgets rather than free-text deliberation against direct logits. Training overlap, differing capacity, retention and sourced task adaptations are unresolved.

**Implication:** choose components by observable job, not architectural label. An agent negotiating ambiguity should predict the user only when needed, separate from acting correctly on an explicit rule or asking a clarifying question. A frozen decision classifier may steer cheap execution, but policy shift and missing evidence need independent testing.

## Next test direction

Combine these ideas without assuming their results compose: a source-faithful candidate world model, independent observational transition checks, an executable planner, and a distinct output renderer. Compare format-only validation, structural equivalence, and action-outcome checks on held source families. Test deliberately constructed mechanically valid but semantically wrong candidates, including divergence beyond the validation horizon; keep exact machine-readable outcome independent of text rendering. Compare a bounded one-token decision model only where an actual available checkpoint can run, count every inference and invalid choice, and retain alternatives when the available observation cannot resolve the world. These are research hypotheses, not positive findings.
