# X74 — OpenFrontier label audit result

## Result
A pinned metadata-only stratified sample of 14 training rows (two per each of seven source labels in 1,763 math rows) had all 14 publisher flags set to verified. Before viewing any teacher solution or flag, we committed 12 independently derived candidate answers and two abstentions at [0dece56](https://github.com/tjonesy10/ai-techniques/commit/0dece56268f759e8604e96983620710184c9f0ce). The frozen protocol is [5f30c50](https://github.com/tjonesy10/ai-techniques/commit/5f30c50448e4384d5525ca26ed8b702062e300a6).

| Blind disposition | Rows |
|---|---:|
| Match to source final answer | 11 |
| Mismatch (interpretation, resolved after reveal) | 1 |
| Unresolved | 2 |

The apparent mismatch is a useful **negative control on the auditor**, not evidence of a bad source label. For of10k_001818 the frozen calculation treated dotted digits as concatenated numbers (minimum 1604). The literal multiplicative interpretation gives 2, matching the source; after reveal, exhaustive product enumeration and an explicit witness verified 2. Do not count this as a successful blind audit or a wrong source label. For the parallelogram the independent reviewer found two possible orientations; the source gives one conditional result. The heart geometry row had a referenced figure that was not independently reviewed. No replacements and no teacher-trace validation.

Thus 11/14 are supported by the blind check, not a dataset-wide correctness estimate. All 14 source flags alone would have admitted every case. The audit supports **requiring independent verification and preserving interpretation uncertainty** before using labels as objective rewards. Seven numeric derivations were executed using exact arithmetic, enumeration and/or bounded mathematical checks, and five nonnumeric/predicate answers used explicit conceptual proofs; the agent wrote these, not a second external adjudicator. No source label defect demonstrated.

## Reproduce
Download only the pinned main training Parquet (96,151,486 bytes, SHA-256 e1fc054c69ebbd75961202e16813c9392b533954eefb47d4ab82b743f8cb35cb); retain original upstream rights. Use Python 3.12.16, pyarrow 25.0.1. The repository contains no raw prompts, rationale text or full dataset. From repo root:

```sh
python tools/openfrontier_freeze_sample.py /path/to/main.parquet > /tmp/manifest.json
cmp /tmp/manifest.json runs/X74-dev-001/manifest.json
python tools/openfrontier_check_math.py
python tools/openfrontier_audit_labels.py /path/to/main.parquet runs/X74-dev-001/manifest.json runs/X74-dev-001/frozen-answers.json > /tmp/report.json
cmp /tmp/report.json runs/X74-dev-001/report.json
# Optional whole-column decoding baseline
python tools/openfrontier_audit_labels.py /path/to/main.parquet runs/X74-dev-001/manifest.json runs/X74-dev-001/frozen-answers.json --full > /tmp/full.json
cmp /tmp/report.json /tmp/full.json
```

Manifest rerun byte-identical; all 14 frozen prompt hashes verified, all distinct, and all source boxed labels extracted with balanced braces. Six deliberate invalid or unsupported comparison inputs rejected. Candidate exact checks ran 0.544 seconds and 8,576 KiB peak process RSS. Conceptual proofs are in [frozen answers](frozen-answers.json), not machine-checked. The complete [report](report.json) includes all IDs, hashes and final-answer dispositions.

## Resource comparison
Two sequential process measurements on the same CPU and local file, sparse route first. Both produce byte-identical reports and include source hash, validation, post-reveal calculation, and output serialization.

| Materialization | Row groups | Rows decoded | Time | Peak RSS |
|---|---:|---:|---:|---:|
| Selected row groups | 8 | 2,000 | 0.797 s | 177,120 KiB |
| Whole columns | 41 | 10,051 | 0.738 s | 664,904 KiB |

Selected-group decoding used 73.4% less peak resident memory but was not faster in this single pass. Both downloaded the whole pinned file, so do not claim lower network transfer or energy. Actual source license permits publisher's packaging but upstream prompts retain licenses. No paid inference or training; wall power and total joules unknown. Timing is one paired observation, not a hardware benchmark.

## Next
Before any student training, develop a larger independently checkable, benign exact-answer subset with explicit task semantics and disjoint prompt families, and separately verify held-out external data for overlap. Use deterministic exact/task-specific checks rather than training from an unreviewed teacher flag. For source items needing human interpretation or external figures, retain uncertainty. Consider a compact reward/policy experiment only after independently verified labels and clear split.

Ledger validator passed 518 records after the result registration.
