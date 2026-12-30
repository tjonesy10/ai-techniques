# X509: matching typed annotations does not establish intent

[Protocol](../../docs/typed-dag-evidence-protocol.md), frozen on remote main at `e989f289f99e573d1b8a3ffaa44494ad24292993` before opening reserved test annotations. [Source-only manifest](../X508-source-preflight-001/source-audit.json). Both arms get publisher-supplied mathematical programs; neither translates natural language independently.

| Outcome, all 256 frozen groups | Linear program only | Linear plus matching literal tree |
| --- | ---: | ---: |
| Emitted | 209 | 207 |
| Matches parseable selected answer | 125 | 124 |
| Differs from parseable selected answer | 23 | 22 |
| Emitted, answer unscorable by restricted parser | 61 | 61 |
| Held | 47 | 49 |

Of the 207 two-annotation agreements, 188 are multi-step, 146 have parseable selected answers, and 22 of those differ (15.07%). Agreement excludes one known correct and one known wrong linear output. It retains 99.2% of baseline correct outputs, but reduces known wrong outputs by just 4.35%. The option parser is deliberately narrow; a mismatch may reflect a source annotation error, source numeral/index convention, rounding/unit semantics or other unsupported interpretation. It is **not** proof that 22 source examples have incorrect mathematical answers. 61 unscorable outputs are not successes and remain explicitly unknown.

The independent AST interpreter matches all 256 reconstructed program and receipt projections. All 1,536 altered fields are rejected, including stale revision and extra dependencies. A fresh run reproduces every receipt byte. This demonstrates faithful bounded replay of the pinned data, not semantic faithfulness to the question or independence of the two publisher annotations.

| Frozen gate | Outcome |
| --- | --- |
| At least 100 emitted/answer-scoreable linear cases | Pass (148) |
| Retain at least 90% of baseline correct | Pass (124/125) |
| Reduce known wrong by at least 50% | Fail (1/23) |
| Zero known wrong or unscorable dual emissions | Fail (22 and 61) |
| All reference receipts match | Pass (256) |
| All receipt mutations rejected and repeat exact | Pass (1,536) |

**4/6 gates, no adoption.** The dual-source rule offers almost no improvement over single-source execution. Both encodings come from the same annotation pipeline; independent representations are not independent evidence.

## Resource accounting

Local CPU, exact fractions, standard-library Python. Joint scoring and receipt generation 0.02298 CPU seconds; complete primary subprocess including archive read, decoding, grouping and writes 0.963 CPU seconds / 0.964 wall, peak RSS 78,448 KiB. Joint full CPU per dual answer match 0.00776 s, versus joint 0.00770 s per linear answer match; **shared timing cannot establish differential arm cost**. Independent audit 0.383 CPU seconds. Repeat 0.921 CPU seconds; all recorded in process JSON files. No model or power measurements.

## Reproduction

Download the pinned MathQA archive as described in the [source preflight](../X508-source-preflight-001/README.md). Use a separate temporary output directory:
```sh
python tools/x509_dag.py /tmp/mathqa.zip test /tmp/x509-reproduce
python tools/x509_verify.py /tmp/mathqa.zip /tmp/x509-reproduce/receipts.jsonl runs/X508-source-preflight-001/source-audit.json
cmp /tmp/x509-reproduce/receipts.jsonl runs/X509-heldout-001/receipts.jsonl
python -m unittest discover -s tests -p test_x509_dag.py -v
```

## Next action

Stop trying to certify the same annotation with another representation of it. Verify independent semantic input separately, for example an externally specified unit, operand role, and result property from a source that did not construct its label from the same formula. For persistent worker tasks, keep the original user intent, approved typed program, revision-bound source reads and independently recomputed result distinct. Test selective revalidation of changed source/dependency records versus full replay on genuinely independent operational constraints; do not add another agreement threshold tuned on these scored rows.

Validation: 4,430 ledger records; preregistration, resource and link validation passed. All generated artifacts matched their checks. Full pinned-dependency suite ran 538 tests (537 passed, one optional Torch test skipped).
