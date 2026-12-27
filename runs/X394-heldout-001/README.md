# X394: Source-preserving memory paraphrase boundary

**Decision:** retain explicit grammar expansion as a controlled interface, not an open-language memory solution. All eight registered gates pass. Frozen remote commit d6624aa57c01bf618cd71b1d8a9a6bc67eed9fd0; [protocol](../../docs/mrcr-paraphrase-boundary.md), [source](../../benchmarks/mrcr/x394-source.json).

Second 4needle MRCR shard: 400 physical histories, 39 official song targets excluded, 361 evaluated. Each history has one untouched official request, three positive controlled paraphrase variants, and five invalid queries. Only source coordinates and response hashes are recorded; no response text published.

| Arm | Original | Query-only rewrite | Historical rewrite | Both rewritten | Invalid queries correctly rejected | Wrong nonnull |
|---|---:|---:|---:|---:|---:|---:|
| Literal | 361/361 | 0/361 | 0/361 | 0/361 | 1444/1805 | 361 |
| Query extended | 361/361 | 361/361 | 0/361 | 0/361 | 1805/1805 | 0 |
| Both extended | 361/361 | 361/361 | 361/361 | 361/361 | 1805/1805 | 0 |

Literal silently accepted all 361 inconsistent ordinal suffixes (e.g., a number with an incompatible suffix). Extended query compiler rejects them, plus absent identity, impossible ordinal, missing ordinal and disjunction. Extending query syntax alone is insufficient when historical requests use different wording. Explicit historical identity compilation restores all 1,083 controlled paraphrase targets. Independent audit confirms original publisher reference and checks all 9,747 decisions against expected coordinates or null; 2,527 correct nonnull receipts, three altered fields rejected. The negative labels follow controlled fixture construction, not human evaluation of arbitrary ambiguous language.

Shared decode and variant construction CPU 3.484s. Per-arm retrieval+receipt CPU 1.090 / 1.364 / 1.468s; shared-common inclusive estimates 4.574 / 4.849 / 4.952s. Full extension costs 8.27% more than literal across nine equally sized cases, with 4× as many positive acceptances (3.43ms vs 12.67ms CPU/correct, including shared estimate). Actual combined process 7.518 CPU seconds and 1,403,160 KiB peak RSS. No per-arm RSS or wall power measured. The pooled comparisons include generation of all nine variants even for arms that cannot parse them.

This is not a general paraphrase benchmark: exact templates are known in advance, the heldout source histories are fresh but the transformation grammar is constructed, and there is no semantic topic substitution, negation, coreference, or independently written paraphrase. Do not extrapolate 100% to general recall. Next: freeze unknown rewrite templates separately or use independently authored multi-session questions, compare lexical candidate proposals and exact identity verification, and explicitly test topic ambiguity and missing scope.
