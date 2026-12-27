# X389: Entity-local grounding and verified attribute reads

[Protocol](../../docs/kqa-pro-attribute-binding.md) · [Pinned source](../../benchmarks/kqa-pro/x389-source.json) · [Audit](audit.json)

289 remaining KQA Pro validation Find→QueryAttr questions, excluding all X388 sampled rows. Given the two-operation task family, infer entity and key from question text, then execute a narrow local attribute read with no arbitrary query language. Training examples 2,745 with 174 keys, normalized entity-name disjoint from 288 held-out names. Entity anchor correct on 281/289; gold unique entity on all 289, unique source answer matching publisher on 288. No labels, choices or answer text supplied to candidate ranking.

| Metric | Local lexical | Global learned | Local learned |
|---|---:|---:|---:|
| Both exact entity/key and answer | 218 | 223 | 258 |
| Answer exact | 218 | 224 | 260 |
| Binding exact | 219 | 223 | 258 |
| Nonnull proposals | 219 | 228 | 271 |
| Wrong nonnull (not both exact) | 1 | 5 | 13 |
| Abstentions | 70 | 61 | 18 |
| CPU s including file reads/index/anchors | 9.039 | 9.673 | 9.483 |
| CPU s per both-exact | .04146 | .04338 | .03676 |
| Serialized UTF-8 packet bytes | 19,076 | 19,483 | 22,695 |

Local ranking improves both-exact from 75.4% lexical and 77.2% global to 89.3%; relative to global, +35 correct but +8 wrong and -43 abstentions. It uses 15.3% less CPU per exact than global including common preprocessing. Common CPU 9.033s dominates: excluding it, local fit+score .450s vs global .641s, lexical .0061s. Local fit cost .222s. Peak process RSS 1,021,928KiB, includes source and both learned arms, no small-deployment claim. Audit CPU 4.998s. 718 nonnull independent source-coordinate packets, no audit errors; all three corruptions rejected. Source integrity verifies what was read, not whether it answered the intended question; 13 source-valid yet wrong proposals illustrate that distinction.

**5/6 gates, not adopted**: absolute, lexical gain, global gain, CPU/exact, audit pass. Wrong nonnull gate fails. No fitting after score. This narrowly supports local candidate routing, but only in given topology and on unique entity-name questions; not a general query compiler. The result is especially relevant to memory lookup: factual answers can be correct as stored while the decision to retrieve them is wrong. Next use a separate calibration split to improve selective abstention (confidence margins, agreement, exact lexical anchor), then fresh test source; require no increase in wrong accepted rather than optimizing coverage alone.

License correction: source mirror labels MIT, but the original [KQA Pro project](https://github.com/shijx12/KQAPro_Baselines) states dataset CC BY-SA 4.0. This supersedes the mirror-only license declaration in X388. No raw data or source-provided code published or executed. Retain frozen original manifest as historical record; document corrected upstream scope in resource catalog. No power measurement, paid compute, or API calls.
