# X196: complete scientific evidence retrieval (negative fusion result)

## Decision

**Keep full-document then sentence BM25 as the inexpensive proposal baseline.** On a fresh scientific claim dataset, it recovered a complete annotated rationale in 133/188 positive claims (70.74%) within 3 documents × 3 sentences, compared with 105/188 (55.85%) for the more elaborate title-fusion/diverse policy. Full-document BM25 identified an annotated abstract for 157/188 vs 132/188. Semantic entailment is still required, and no retrieved claim is deemed verified. Retrieval diversity alone is not a substitute.

Official SciFact dev census: 300 claims, 188 positive, 209 annotated claim-doc pairs ({'CONTRADICT': 71, 'SUPPORT': 138}), 338 alternative rationale sets; 14 pairs require multiple sentences in every annotated option. 112 claims lack labeled evidence: count resource usage but not positive recall. An unannotated result is not necessarily wrong. No test labels, no claim-global truth or clinical recommendation, no inference model, no training. Source paper and licenses are pinned.

## Primary budget: 3 documents × 3 sentences

| Policy | any gold doc (/188) | claim complete (/188) | pair complete (/209) | SUPPORT complete (/138) | CONTRADICT complete (/71) | retrieved text bytes (all 300) |
|---|---:|---:|---:|---:|---:|---:|
| full_diverse | 157 | 131 | 133 | 93 | 40 | 577,399 |
| full_top | 157 | 133 | 135 | 95 | 40 | 575,639 |
| fused_diverse | 132 | 105 | 106 | 68 | 38 | 567,187 |
| fused_top | 132 | 107 | 108 | 70 | 38 | 568,710 |

## Full budget sweep: complete positive claims

| policy | 1×1 | 1×3 | 3×1 | 3×3 | 5×1 | 5×3 |
|---|---:|---:|---:|---:|---:|---:|
| full_diverse | 76 | 117 | 82 | 131 | 86 | 138 |
| full_top | 74 | 118 | 80 | 133 | 84 | 140 |
| fused_diverse | 50 | 81 | 64 | 105 | 64 | 108 |
| fused_top | 48 | 82 | 62 | 107 | 62 | 110 |

Known annotated source diagnostic (not end-to-end): top1 sentence BM25 fully recovers 92/209 pairs, diverse 94/209; at top3 standard 165/209 vs diverse 164/209. The complexity did not help at the registered budget, even when retrieval was bypassed. The paper's F1 includes stance and sentence selection; these recall results are not directly comparable.

**Registered gates: 2/4.** Fused/diverse loses 28/188 (14.89 pp) claim completeness vs baseline (gain fails); bytes 567,187 vs 575,639, −1.47% (passes), doc recall worse by 25/188 (fails), independent audit passes. Full/diverse alone loses two complete claims and increases bytes. Preserve the negative; do not retune on these claims.

Complete first execution 2.305s, including index load/build 0.749s, both document policies 0.826s, sentence orders 0.604s, known source diagnostic 0.060s. Peak 223,216 KiB, 591,955 index postings. Repeat 2.321s. All resource components are shared across four policies; no isolated policy speedup, physical power, paid API or human-review time claim.

Independent full corpus scalar scan 3,109,800 doc scores, 20,270 distinct claim/doc sentence candidates, 8,036 budget/oracle outcomes, 6 deliberate corruptions rejected, byte-identical receipts repeat. Audit 3.684s. Only aggregate results public.

## Reproduce

[Source manifest](source-manifest.json), [registered protocol](../../docs/scientific-rationale-retrieval-protocol.md), [audit](audit.json), [timing](timing.json), [repeat](repeat-timing.json). Official archive and data hashes enforced; no third-party code was run.

```sh
python -m tools.x196_run /path/to/scifact /tmp/x196/first
python -m tools.x196_run /path/to/scifact /tmp/x196/repeat
python -m tools.x196_audit /path/to/scifact /tmp/x196/first /tmp/x196/repeat /tmp/x196/audit.json
```

Next: differentiate source retrieval from actual claim-document entailment. Train cheap lexical pair classifiers on disjoint annotated training sources, compare against claim-only artifact baselines and hold publication without evidence. This is research, not medical decision support.
