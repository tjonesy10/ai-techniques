# X170: executable arithmetic plus numeric-source membership

**Registered structural gates pass; semantic binding remains almost entirely unsolved.** Correct arithmetic plus evidence that a number appears in the relevant text is not proof that it is the intended number.

[Protocol](../../docs/finqa-evidence-binding-protocol.md), [preregistration](preregistration.json), [pinned source](source-manifest.json). Registration `22912dd2385f972fe3b2210ed8256b5e3b264e54`; implementation freeze `595b2c1ea49b3522cd8aa66e5d50ae68ab6a4345`. Same official [FinQA](https://aclanthology.org/2021.emnlp-main.300/) public test as X169. No model calls. Supplied gold programs and gold evidence are privileged diagnostic inputs, not model proposals or retrieval results. All 1,147 records entered the eligibility census; 62 unsupported steps and one unsupported operand excluded. All remaining 1,084 match the numeric annotated execution answer within 0.00001.

| Candidate class | Rows | Arithmetic-only accepted | Question membership | Gold + question | Full + gold + question |
|---|---:|---:|---:|---:|---:|
| Reference | 1,084 | 1,084 | 5 | 1,061 | 1,062 |
| Wrong claim (+1) | 1,084 | 0 | 0 | 0 | 0 |
| Fabricated absent literal, correct execution | 1,080 | 1,080 | 0 | 0 | 0 |
| Different in-source literal, correct execution | 1,076 | 1,076 | 18 | 1,057 | 1,059 |

Gold+question retains 97.88% of eligible references, rejects all wrong claims and absent literal changes, satisfying the frozen 80%/100%/100% gates. **It accepts 98.23% of in-source distractor programs.** Those altered programs produce answers distinct from the annotated execution reference; this establishes disagreement, not proof that every modified interpretation is impossible. Four eligible rows could not produce an absent-literal mutation, eight could not produce a present-distractor mutation under the fixed selection protocol. Full-report context recovers one extra reference at the cost of two extra in-source distractor acceptances. Question-only membership is extremely conservative and unusable for this workload.

Exact fractions and explicit references avoid generated-arithmetic mistakes. They do not verify units, argument roles, dates, table row/column identities, purpose, annotation correctness or semantic intent. The supplied source snippets can be incorrect in the dataset; numeric normalization can miss equivalent representations. Explicit constant tokens are not independently grounded by this test. Source provenance must be lifted from a membership set into typed field/role/entity/time bindings; independently verified calculations are then downstream of those bindings.

All 1,147 census records and all 4,324 eligible candidate classes (1,084 + 1,084 + 1,080 + 1,076) were independently reconstructed using a separate parser, evaluator and scanner for four policies each. Exact repeated semantic receipts; six intentionally modified records rejected by exact comparison against independently recomputed receipts. No raw operands or program text published. Whole load/compute/serialization run 0.696 s (repeat 0.687 s), peak process RSS 69,524 KiB (repeat 69,448 KiB), uncompressed receipts 289,389 bytes. No energy measurement.

Reproduce from pinned source:
```sh
python tools/x170_run.py /path/to/finqa
python tools/x170_run.py /path/to/finqa --repeat
python tools/x170_audit.py /path/to/finqa
```

[Audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
