# X469: Compositional readout on independently sourced MALLS

**Reference update (2026-12-29):** [X474](../X474-reference-001/README.md) audited coverage by expert-corrected FOLIO/MALLS sources. Original scores below measure agreement with pinned anonymous shape labels, not semantic fidelity; coverage and corrected subset results are reported separately.

[Protocol](../../docs/wsp-malls-compositional-protocol.md) · [implementation](../../tools/x469_malls_compositional.py) · [independent source/trace audit](../../tools/audit_x469_malls_compositional.py)

**Three of six frozen gates passed; no adoption.** Used public MALLS v0.1 ([pinned dataset](https://huggingface.co/datasets/yuan-yang/MALLS-v0/tree/d3cb90d034130c1269f4f49515d235e03271127e), CC BY-NC 4.0), author-reported GPT-4-generated auto-verified training and human-verified testing. 8,000 training rows after exact-text deduplication, two conflicting groups removed, and four common multivariable shapes withheld; 135 supported shape labels in sampled train. 400 held-out rows, one exact text overlap held, 144 supported and 256 unsupported within the narrow fragment. Of the 144, 136 had seen shapes, 8 were withheld shapes; 16 multivariable cases. No source text, full annotations, or trained coefficients redistributed.

| Arm | Exact supported /144 | Supported top5 /144 | Unsupported held /256 | Wrong non-hold /400 |
|---|---:|---:|---:|---:|
| Flat multiclass SGD | 31 | 118 | 244 | 26 |
| Factorized greedy | 37 | 37 (top1) | 240 | 36 |
| Factorized constrained beam | 30 | 110 | 242 | 30 |

Greedy gave six additional correct shapes but ten more wrong proposals than flat. No invalid greedy shape was emitted under the declared structural checks, yet all methods got **0/16** multivariable top1. Flat top5 got 2/16; factor beam 0/16. Neither factorized arm produced the correct shape for any of the eight specifically withheld test cases, even in top5. The .90 score gate held everything (0 correct, 0 wrong). Zero wrong through total abstention is not a useful result. Beam ranked valid but semantically wrong topologies, and did not beat simple greedy or flat. No evidence of compositional transfer to unseen shapes.

Useful resource result: factorized coefficients 9,216,576 bytes versus flat 17,409,088 (47.1% smaller; shared TF-IDF vocabulary/feature matrix and code excluded). Both trained on identical inputs, factor fit 4.949 CPU s versus flat 35.312 s (7.13x faster), plus shared vectorizer fitting 1.724 s. Test vectorization .0510 s, flat logits .0431 s, factor logits .0441 s plus greedy .00476 s or beam 5.889 s. Including shared test vectorization, greedy .0998 s/37 correct vs flat .0941 s/31 correct, a small CPU/correct improvement (~11%); higher error count defeats release. Beam search overhead dominates and has no compensating quality win. Full primary 49.208 CPU seconds, 287,952 KiB peak RSS; separate independent audit 2.405 CPU s. Both controls rejected; 144 gold + 190 candidate traces exactly reproduced, repeat byte-identical. No wall power inferred.

This is **anonymous finite-Horn program topology prediction**, not full semantic parsing or an actual looped transformer; synthetic slot facts used for exact recurrence validation. Stronger language-to-binding proposals, especially real pretrained looped models on disjoint sources, are higher priority than further search over this poor candidate distribution. Use actual semantic names and typed source slots when feasible; never make structural validity an authority boundary. Do not retune on this cohort.

Reproduce:
```sh
mkdir -p /tmp/malls-data
for split in train test; do
  curl -fsSL "https://huggingface.co/datasets/yuan-yang/MALLS-v0/resolve/d3cb90d034130c1269f4f49515d235e03271127e/MALLS-v0.1-${split}.json" > "/tmp/malls-data/${split}.json"
done
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x469_malls_compositional.py /tmp/malls-data /tmp/x469
python3 tools/audit_x469_malls_compositional.py /tmp/malls-data /tmp/x469
python3 tools/x469_malls_compositional.py /tmp/malls-data /tmp/x469-repeat
cmp /tmp/x469/receipts.json.gz /tmp/x469-repeat/receipts.json.gz
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```
