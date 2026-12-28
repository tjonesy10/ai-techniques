# X431 — field-specific evidence indices

**Six of seven gates pass; use the deterministic parser here, not a model.** A constrained source-index representation improves actual Dory2.0-4B Q4 one-loop exact raw field cards from 5/18 to 17/18 without regression, and reduces CPU per exact card by 79.9%. The same candidate generator and simple ranker achieve 18/18 without inference. This is a useful representation improvement, not evidence of model necessity or general semantic verification.

## Comparison

[Frozen protocol](../../docs/indexed-field-evidence.md), [registration](preregistration.json), published freeze `b4c0caca9bfad1dd2f1a2fc200a9e80bb5d9447c`. All 18 cases from Project90's separate text-field-extract skill, same upstream project as X430 but disjoint case set, inspected inputs and instructions before freeze; public development transfer rather than blind holdout. Strict raw evidence reference, not normalized values or region. Both model arms constrained to fixed-key JSON, six threads, 1024 context and 96 output-token cap. Indexed arm sees candidate IDs plus full text/line contexts; this combines representation, extra evidence and output-space restriction, so gains cannot be attributed to grammar alone. Candidate generation uses typed regex and generic label priorities. No upstream code executed.

| Measure | Raw strings | Source indices | Ranked parser |
|---|---:|---:|---:|
| Complete exact cards | 5/18 | 17/18 | 18/18 |
| Correct fields | 74/108 | 107/108 | 108/108 |
| Strict well-typed object | 17/18 | 18/18 | 18/18 |
| Source-present complete / wrong | 7 / 2 | 18 / 1 | 18 / 0 |
| Strong agreement complete / wrong | 5 / 0 | 17 / 0 | 18 / 0 |
| Input / output tokens | 2994 / 1332 | 6029 / 545 | 0 / 0 |
| Inference CPU s | 1222.518 | 836.446 | none |
| Inference CPU s / exact | 244.504 | 49.203 | not comparable |

All 86 non-null reference values selectable; all 18 cards fully covered when including the null option. Twelve paired gains and zero regressions. Indexed CPU drops 31.6% in total despite twice the input tokens, since fewer tokens are generated; this is a single hardware/runtime observation, not general speedup. One indexed error was an omitted phone field in a single-field note, demonstrating that valid index 0 is not proof of absence. The strong diagnostic blocked that error. Source occurrence alone accepted all 11 wrong alternative field assignments; strict reference grading and strong agreement rejected them all. Also 18/18 invalid index and 18/18 duplicate-key controls rejected. The ranker was developed with input shapes visible so its perfect score is development evidence; do not claim novel unseen schema performance.

36 actual forwards, one shared load 1.04 CPU/wall seconds; 366.450 wall seconds including compile and prompt construction, child CPU 2061.232 s, peak child RSS 3,437,960 KiB; candidate construction plus prompts 0.00451 CPU s. Parser selection alone 0.000024 CPU s, excluding the shared candidate generation; full source/evidence/outcome audit 0.00826 CPU s. Download/build excluded. Independent repeat of captured outputs matched all classifications, counts and inference receipt excluding fresh timing; not a second inference. Four targeted unit tests passed. No power or paid compute. Inkling checkpoint cannot fit current scratch.

Six gates pass (coverage, gain, nonregression, CPU, controls, strong agreement), parser-beaten gate fails. Route to deterministic extraction where the grammar has been admitted; retain unresolved fields and explicit provenance. In the next independent dataset, test conflicting/late corrections and alternative document formats where deterministic ranking is less likely to suffice. A model should help on unresolved semantic ranking only, not duplicate a well-performing parser. For more complex tool trajectories consider NESTful as reviewed in [08:30 scan](../../docs/research-scans/2026-12-28-0830.md). Do not rerun this cohort to tune.

## Reproduce

Acquire the [pinned fixture](https://raw.githubusercontent.com/Students-of-Local/project-90/00d585b968ecb808ca0649441b8f72c9495d84b2/skills/text-field-extract/evals/heldout.jsonl), SHA256 `7a01fbc990bca96ab14f10ec53fad60c50da53699c2bdfacddb87d2511bc25d4`, and pinned weights/runtime described in [Dory smoke](../../docs/dory2-cpu-smoke.md). Run:

```sh
python3 -m tools.x431_span_probe heldout.jsonl MODEL_ROOT /tmp/x431
python3 -m tools.x431_span_audit heldout.jsonl /tmp/x431
python3 -m unittest discover -s tests -p test_x431_span_audit.py
```

Public synthetic [captured readouts](model.tsv), [independent grading](audit.json), [resource receipt](receipt.json). Start 09:06:08 UTC, finish 09:12:18 UTC on Dec 28, 2026.

Publication checks: 3,666 validated records, 51 pinned resources, preregistration, links, generated artifacts and diff validation passed. Full test suite: 386 passed with pinned temporary dependencies.
