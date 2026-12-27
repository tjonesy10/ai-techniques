# X387: Factored predicate composition on CFQ MCD1

[Protocol](../../docs/cfq-predicate-composition.md) · [Source](../../benchmarks/cfq/x387-source.json) · [Audit](audit.json)

The preregistered experiment tested whether a cheap factorized predictor could produce new combinations of typed predicates rather than retrieving an entire previous combination. We used 12,000 randomly selected MCD1 train questions and 1,000 sampled test questions; none of the test strings exactly matched selected training. The task was deliberately weaker than SPARQL compilation: identify the exact annotated multiset of relation paths, entity types, query head and FILTER count, not variables, direction of individual edges, joins or answers.

| Metric | Nearest full signature | Factorized ridge |
|---|---:|---:|
| Exact multiset | 5 / 1,000 | 432 / 1,000 |
| Unseen multiset exact (931 questions) | 0 / 931 | 372 / 931 |
| Micro atom precision | 47.5% | 89.3% |
| Micro atom recall | 43.2% | 68.4% |
| CPU seconds incl. shared read/parse/vectorization | 0.860 | 3.113 |
| CPU seconds per exact signature | 0.172 | 0.00721 |
| Total serialized proposal bytes | 195,507 | 220,640 |

The factorized arm gained 42.7 percentage points overall and 40.0% exact among novel gold multisets. It is 3.62× more CPU-expensive overall, failing the preregistered <=3× gate, but ~24× less CPU per exact (partial) signature on this sample. It also emits more bytes. Learned coefficient/intercept storage was 1,750,336 bytes; normalized sparse training vector payload for nearest was 3,350,844 bytes. Neither is a full deployment footprint; process peak RSS was 357,212 KiB including both arms and data. Audit CPU was 1.118 seconds. Both methods produced errors; neither authorizes a query.

**5/6 gates passed; not adopted under the frozen criteria.** 1,000 paired receipts, no audit integrity errors, three deliberate corruptions rejected. These are annotated atom counts, not independent real-world truth or correct executable plans. CFQ is generated from a grammar with limited vocabulary, so the result does not establish transfer to human phrasing or X386; full topology and binding remain untested. Nearest signature is a deliberately inexpensive and noncompositional baseline. Public benchmark; no frontier ranking or contamination-free claim. All resource costs exclude file download; no power measurement or paid compute.

Next: freeze a fresh MCD split or an independent human-paraphrased annotated source before making improvements. Add relation endpoint binding or full executable form as a separate measured gate; test sparse independent predictors against retrieval and a simple grammar. Do not retune on these 1,000 rows.
