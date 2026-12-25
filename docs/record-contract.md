# Record contract

One UTF-8 JSON object per line; stable IDs and explicit references. Null means unknown, never zero or false. Preserve paper revisions. Keep raw source, author observations, researcher interpretations and test results separate.

| Record | What it stores |
|---|---|
| Question | Falsifiable question, acceptance metrics, priority |
| Paper | arXiv ID, exact version when checked, canonical URL, retrieval date/method, screening depth, questions |
| Technique | One mechanism or tagged benchmark, input/output, controlled `layer`, `kind`, source locator, implementation readiness, when_to_use, cost_latency, local_evidence, limits |
| Result | One reported finding and numerical measurements with units, scope, benchmark, evidence type, verification status, power boundary |
| Limitation | Scope/confounds, source locator, assessment kind |
| Artifact | Code/data/model/paper link, version, access status, license, revision |
| Architecture | Component or candidate composition, inputs/outputs or flow, technique IDs, claim status |
| Relationship | Directional technique relationship, testable premise, hypothesis status |
| Experiment | Baseline, design, metrics, acceptance and stop rules, runs |
| Discovery | Search question, actual retrieval route, date, returned IDs, reviewed paper IDs, status |
| Run | Actual test record: experiment ID, date, frozen dataset/hash, environment and versions, configuration, repetitions/seeds, measured values, uncertainty, logs, cost, failures, verdict |
| Preregistration | Hypothesis, primary metric, baseline, held-out split and success threshold frozen before results |
| Replication | Verdict and evidence for an adversarial rerun of a prior local result |
| Frontier point | One quality-cost observation tied to a run, with measured/estimated/unknown cost kind |

For quantitative comparisons add baseline identifier, normalization, sample count, uncertainty, model/checkpoint, prompt template, hardware, runtime, software revision, data split and settings as known. Keep predicted/estimated/simulated quantities separate from measured ones, and source-reported measurements separate from independently reproduced measurements. If a field cannot be sourced, leave it null and explain.

## Energy boundary

The primary operating target is average **whole local system input power**, from calibrated wall meter or documented equivalent DC input, over a declared representative duty cycle. Include idle, startup, memory/storage, model loads, tools and retries. Record active mean and peak separately. For a fixed workload, energy in joules is the integral of input watts over elapsed seconds. Report total joules divided by independently accepted outcomes; if none pass, report zero successes and total energy, not finite joules/success. Include wall-input boundary, meter calibration, sampling rate, workload timing, concurrent tasks, ambient temperature and uncertainty. Report external compute separately; a cloud API must not silently count as zero energy. Training and embodied hardware energy are separate accounting categories.

Only compare a Pareto frontier across identical workload, acceptance rubric, hardware/boundary and budgets, or clearly stratified comparable groups. Do not combine energy ratios from unrelated papers or convert price, token count, TDP or configured power limits to measured watts.

## Revision and verification

New paper versions append or supersede prior records with explicit provenance; new findings do not silently rewrite old claims. A failed replication is a result, not deletion. Validate every ID and reference before committing. Do not store private data, API tokens, or full copyrighted paper text.

## Automated integrity check

Run `python3 tools/validate_corpus.py`, `python3 tools/validate_resources.py`, `python3 tools/validate_prereg.py`, `python3 tools/build_findings.py --check`, `python3 tools/build_frontier.py --check`, `python3 tools/build_site.py --check`, `python3 tools/check_markdown_links.py` and `python3 -m unittest discover -s tests -v`. Technique layers use a controlled vocabulary; `kind` is `technique` or `benchmark`; `status` is `candidate` or `locally_tested`. This baseline checks required fields, strict JSON, unique IDs and arXiv revisions, typed references, internally consistent paper links, source locators, basic numeric constraints and reciprocal experiment/run references. New run rows must at minimum include `id`, `experiment_id`, and an actual-execution `status`; the experiment protocol still requires complete reproducibility evidence beyond these structural checks. Expand the checker and adversarial tests as the contract evolves. A passing checker does not establish source accuracy, valid measurements, or independent replication.

### Frontier comparison boundary

A frontier point needs a declared workload/cost `boundary` in addition to `family`, metric names, quality direction, cost unit and cost kind. Only identical signatures can dominate. Measured and estimated costs must be separate families; unknown costs stay off the frontier. The declared scope is reviewed by a person/agent and the generator guards structural consistency; it is not proof that the underlying measurements are comparable. Include unfavorable, materially distinct workload strata and distinguish proxy coverage from correct accepted outcomes.
