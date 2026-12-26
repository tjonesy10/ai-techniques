# X296: out-of-fold memory proposal admission — completed, both gates failed

Frozen X294 configuration; fresh source-disjoint shards 016–018, 384 raw dialogues, 3,212 eligible test turns, 608 supported single mutations. No gold span/current state in proposals. Refitted calibration (1,895 rows) byte-identical to the earlier aborted X294 calibration; same thresholds. 8,227 train examples, four out-of-fold fits, 451/608 unrestricted exact candidates.

| Admission score | Releases | Correct | Wrong | Supported recall |
|---|---:|---:|---:|---:|
| Confidence | 0 | 0 | 0 | 0% |
| Novel | 0 | 0 | 0 | 0% |
| Supportedness | 10 | 9 | 1 | 1.48% |
| Exact correctness | 144 | 141 | 3 | 23.19% |

Correctness prediction achieves 97.92% precision but fails the registered 25% supported recall threshold; no autonomy promotion. Unseen service recall only 90/499 (18.04%), versus seen 51/109 (46.79%). 

Fixed 321-review budget: exact-correctness score 273/321 (85.05%), supportedness score 272/321 (84.74%), confidence and novel 248/321 each (77.26%), hash 48/321 (14.95%). Correctness improves by only one correct review over strongest alternative (0.31 percentage points), not the required 10 pp. Neither gate passes. A learned admission head is a triage score, not independent source verification. Improve proposal coverage and calibration transfer before testing a further gate.

Shared fit and score across all policies: 79.35 CPU seconds, 79.42 wall seconds, 294,724 KiB peak RSS; proposer and heads each 1,049,621 serialized bytes. No power or human labor measured. Independent source join/score-to-decision audit verified all 5,107 rows, calibration/ranking and seven corruption controls. Full repeat identical for cal/test/thresholds/preflight. See [report](report.json), [audit](audit.json), [preflight](preflight.json), [manifest](receipt-manifest.json) and [source attribution](NOTICE.md). Reconstruct ordered original JSONL with `gzip -dc cal-*.jsonl.gz > cal.jsonl` and similarly test. No raw literal utterances/values or model weights published.

[Preregistered protocol](../../docs/sgd-mutation-admission-fresh.md). The identical experiment was rerun after an ephemeral cloud instance reset before result publication; the fresh rerun and independent repeat are the published receipts.
