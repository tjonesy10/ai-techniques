# X391: Explicit ordinal co-reference on MRCR

**Decision:** adopt exact ordinal scan for this restricted benchmark interface, not a broad memory or general intelligence claim. Do not adopt per-chat full postings for single-query use.

Frozen before scoring: [protocol](../../docs/mrcr-ordinal-memory.md), commit bab8d45abe5c71e223b3def581438ff687779acd. [Pinned data](../../benchmarks/mrcr/x391-source.json): first MRCR 2needle shard, 400 conversations; five format-inspection rows and 44 song query targets excluded. 351 evaluated, all remaining physical rows. Source query is synthetic and explicitly states writing format, topic, ordinal and prefix. This is a favorable structured interface, not an adversarial paraphrase or a learned LLM test.

| Arm | Exact coordinate and answer | Wrong proposed | CPU seconds incl. source decode | CPU seconds/correct |
|---|---:|---:|---:|---:|
| First exact request | 172/351 | 179 | 2.397 | 0.01393 |
| Latest exact request | 179/351 | 172 | 2.522 | 0.01409 |
| Ordinal scan | 351/351 | 0 | 2.409 | 0.00686 |
| Materialized postings | 351/351 | 0 | 2.580 | 0.00735 |

Ordinal scan passes 5/5 gates, exceeds the latest baseline by 49.0 percentage points; costs 50.8% less CPU per correct than the cheaper-per-correct baseline. Postings pass equality but not CPU gate, ~7.1% more full CPU. Two counterfactual query lookups (first/last per chat, no publisher score) cost 0.273s scan vs 0.283s postings including construction; no break-even demonstrated. Input JSON was 291.2 MB across evaluated chats, logical postings serialized 4.75 MB, selected exact response bodies 651,246 bytes (0.224% of input bytes). This is a logical output reduction, not a reduction in source storage, peak RAM or necessarily LLM tokens. Combined process peak RSS 985,460 KiB (not per-arm). Common CPU 2.299s charged to each arm; conservative overhead from combined run, no per-arm isolated wall time. Source retrieval uses exact recorded response; no generation or model forward.

Independent evaluator verified 1,404 nonnull coordinate/hash receipts against source and publisher index (user message index + 1) and answer, no discrepancies. Wrong coordinate, digest and prefix digest rejected. No source text or actual responses redistributed; records contain source coordinates and digests. This does not validate the truth of the synthetic writing itself. The answer is simply the exact desired prior response. Entire first shard now development data. Next: freeze a fresh 4- or 8-needle shard and test access to the correct nth text under lexical variation, or multiple queries over the same histories. For natural questions, compare semantic mapping of format/topic separately from ordinal lookup. Do not credit general retrieval or reasoning ability from this narrow deterministic grammar.
