# X390: Calibrated source-bound relation interpretation

[Protocol](../../docs/kqa-pro-relation-calibration.md) · [Pinned KQA Pro](../../benchmarks/kqa-pro/x389-source.json) · [Audit](audit.json)

Given Find → Relate → FilterConcept → What topology, infer anchor, predicate, direction and target concept from text; execute read-only typed relationship and transitive concept membership. Source anchored in exact pinned KB. Partition training-file data before predictions by normalized entity name, exclude X388's 12,000 training IDs: 705/241/252 queries (640/223/228 distinct groups); 686 usable masked train examples, 428 observed label triples. Test labels not used to fit or choose selective rule. On calibration lexical 130 correct/31 wrong; selected policy 149/29 (confidence ≥.3, margin ≥.2, agreement with global, else lexical fallback). No fit changes after test.

| Metric (252 held-out) | Lexical | Global learned | Local learned | Selective |
|---|---:|---:|---:|---:|
| Exact entity, relation, direction, concept and answer | 142 | 72 | 132 | 155 |
| Answer exact only | 154 | 89 | 164 | 171 |
| Nonnull packets | 166 | 95 | 219 | 178 |
| Wrong nonnull | 24 | 23 | 87 | 23 |
| Abstentions | 86 | 157 | 33 | 74 |
| CPU seconds | 5.092 | 5.700 | 5.705 | 6.509 |
| CPU s / both-exact | .03586 | .07916 | .04322 | .04199 |
| UTF-8 JSON bytes | 22,987 | 13,227 | 29,661 | 24,377 |

Selective: 61.5% both-exact vs lexical 56.3% (+5.16pp); 13 additional correct, one fewer wrong proposal. Unfiltered local factorized ranking does **not** beat lexical; it accepts 87 incorrect interpretations, illustrating that source-valid composition is not intent-valid. Selective policy reduces those 87→23 and recovers modest coverage beyond lexical, but remains 17.1% more CPU per exact than lexical. Source/common CPU 5.013s; fit .045s; calibration .785s; audit 3.158s separate. Peak process 1,022,452 KiB including source loading and all arms, no small-memory runtime claim. Anchor correct 222/252, all 222 source-valid at correct anchor for gold triple. 658 nonnull source-coordinate packets independently verified, zero audit errors, four intentional corruptions rejected. Publisher answer alone is less stringent than exact intent binding.

**6/6 frozen gates passed**, limited adoption of calibrated selection for this given-topology diagnostic. Wrong accepted remains 23/178; not safe as an authorization gate, and the one fewer wrong than lexical is not evidence of a robust risk reduction. Calibration limits are empirical, not guarantees. This same-source entity-separated split is not a new independent corpus or contamination-resistant model benchmark. No GPU, paid compute, wall power or arbitrary query execution. Next: transfer to independently phrased relational queries, calibrate on separate source, measure selective prediction risk/coverage and source-intent checks; preserve lexical-only fallback as a serious comparator.
