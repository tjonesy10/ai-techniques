# X474 — retrospective reference-integrity audit

[Protocol](../../docs/wsp-reference-integrity-protocol.md) · [implementation](../../tools/x474_reference_integrity.py) · [independent audit](../../tools/audit_x474_reference_integrity.py) · [scan](../../docs/research-scans/2026-12-29-0830.md)

All five audit gates passed; no adoption/generalization claim. Brunello et al. ([primary paper](https://arxiv.org/abs/2606.02837v2)) publish separate human corrections. We independently counted released annotations, not independently judged linguistic truth. Scores from X468/X469/X472 are still valid measures of anonymous shape agreement against their original version. They do not measure source-language faithfulness.

Exact source binding used full NL and whitespace-normalized original FOL, with unique matches on both sides; 98 of 100 curated MALLS records joined the previously pinned test file. Across the full released reference datasets, 42/100 MALLS and 117/275 FOLIO records are marked originally incorrect; 51/100 and 49/275 are marked ambiguous. Changed formula counts are 45 and 156 respectively (a change is not necessarily an error).

| Previous experiment | Receipts checked | Exact curator matches | Marked incorrect | Ambiguous | Eligible corrected shape comparison |
|---|---:|---:|---:|---:|---:|
| X469 | 400 | 43 | 20 | 20 | 23 |
| X472 | 12 | 0 | — | — | 0 |
| X468 | 343 | 6 premises in 3 matched stories | 0 in matched stories | 2 premises in 1 story | 0 |

X468's original public v0.0 story data cannot be assumed identical to the curated newer version. The six matched premises belong to three exact story matches out of 73 source stories. No corrected premise shape re-score: new story formulas can merge/reorder premises. The other 337 receipts are unverified by these curator files. X472's 48 generations remain unassessed against the corrected source; none of its 12 rows joined, so no claim that annotation noise explains its failure.

Among X469's 43 matched rows, 4 anonymous shape targets change (2 supported-to-HOLD, neither reverse), but **16 of the 20 originally incorrect references retain the same anonymous shape**. Thus even a perfect topology agreement metric would miss most of these annotated defects. 20 ambiguous rows excluded from corrected scoring. No parser disagreement.

| X469 arm | Original exact /23 | Corrected exact /23 | Supported exact old/new | Wrong executable old/new |
|---|---:|---:|---:|---:|
| Flat | 15 | 16 | 0/6 → 0/5 | 3 → 3 |
| Greedy factor | 15 | 16 | 0/6 → 0/5 | 4 → 4 |
| Beam factor | 15 | 16 | 0/6 → 0/5 | 3 → 3 |

The one-point gain in exact count is entirely a change in expected HOLD, not a recovered successful parse. Neither new annotation nor anonymous shape score proves a real-world interpretation. Do not generalize this nonrandom subset. No new model calls or retraining; no private data or raw formulas re-published. Original dataset licensing remains authoritative where more restrictive.

Independent curated-first brute-force join and existing separate parser verifies all 755 old receipts, all aggregates and rejects three corruptions. Exact deterministic repeat, score SHA256 044af91e8fbbd77157eeb004bbfb8c34965b4e5c112ad49807e5080d2a5f44a1. CPU 0.128 primary, 0.176 audit, 0.136 repeat seconds; peak RSS 29,816 / 30,148 / 29,684 KiB. Data acquisition was prior to freeze (two public downloads plus inert Git data extraction; 4.2/3.2 elapsed seconds respectively, no measured CPU). No energy claimed.

Reproduce after downloading the exact original test/validation files and extracting the two JSONL files from [curator pinned commit](https://github.com/dslab-uniud/Fixing-FOLIO-and-MALLS/tree/bac88aa1ca01c4b2fcf7ca05dad0a2c5623b2588/core/dataset/datasets). All hashes are in score.json and implementation. Do not run curator code.
```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x474_reference_integrity.py /tmp/malls-data/test.json /tmp/folio-data/folio-validation.jsonl /tmp/malls-curated.jsonl /tmp/folio-curated.jsonl /tmp/x474.json
python3 tools/audit_x474_reference_integrity.py /tmp/malls-data/test.json /tmp/folio-data/folio-validation.jsonl /tmp/malls-curated.jsonl /tmp/folio-curated.jsonl /tmp/x474.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

Next: freeze a genuinely new source-grounded evaluation with ontology and argument roles, licensed interpretations or explicit hold, positive/contrastive truth probes, and a separate exact execution backend. Validate real language meaning rather than optimize anonymous shape agreement. FOL-Proof supplies a pattern of independent linguistic derivation, but its implementation was not accessible via alphaXiv; do not treat paper as runnable. Use declared controlled fragment, not speculative unrestricted semantic proof. A small model can propose links when missing proof obligations identify the needed grounding, never serve as the sole authority.
