# X120: real open-set text identity with selective clarification

**Registered result:** Unseen top-5 lexical/combined/dense 375/384/375 of400. Combined high-score simulated review 90/100 vs random 77/100, zero wrong links; no auto-link gate qualifies. Gates {'recall_5': True, 'auto_gate': False, 'review_gain': True}.

[Preregistered protocol](../../docs/open-set-entity-clarification-experiment.md); [registration](preregistration.json). Reuse frozen X119 title+brand classifiers on WDC 50% corner-case source. Only validation and fully unseen members, with independently checked offer/cluster separation. Each cohort contains 500 real query offers, reference catalog of 400 distinct other offers, 100 queries intentionally absent. Cluster identity is used only for constructing fixture and scoring. No real identity merges or human communication.

| Split | Arm | Top 1 /400 | Top 5 /400 | Top 20 /400 | Always top-1 wrong /500 | Unknown falsely linked /100 | Gated correct/wrong |
|---|---|---:|---:|---:|---:|---:|---:|
| valid | lexical | 278 | 371 | 393 | 222 | 100 | 0 / 0 |
| valid | combined | 280 | 381 | 395 | 220 | 100 | 0 / 0 |
| valid | dense | 223 | 358 | 396 | 277 | 100 | 0 / 0 |
| unseen | lexical | 283 | 375 | 394 | 217 | 100 | 0 / 0 |
| unseen | combined | 292 | 384 | 400 | 208 | 100 | 0 / 0 |
| unseen | dense | 227 | 375 | 395 | 273 | 100 | 0 / 0 |

All calibrated positive gates on validation failed eligibility. This does not mean the classifier has zero accuracy; it means no tested threshold achieves both required precision and useful coverage. The rank shortlist can still help humans or an authoritative external evidence tool.

## Fixed budget: 100 simulated multiple-choice requests

| Split | Arm | Selection | Correct links | Wrong links | Unresolved | Unknown requests | Known outside shortlist | Exact-ID oracle known links |
|---|---|---|---:|---:|---:|---:|---:|---:|
| valid | lexical | hash-random | 82 | 0 | 418 | 14 | 4 | 86 |
| valid | lexical | high-score | 92 | 0 | 408 | 8 | 0 | 92 |
| valid | lexical | low-score | 38 | 0 | 462 | 48 | 14 | 52 |
| valid | lexical | low-margin | 58 | 0 | 442 | 31 | 11 | 69 |
| valid | combined | hash-random | 82 | 0 | 418 | 14 | 4 | 86 |
| valid | combined | high-score | 93 | 0 | 407 | 7 | 0 | 93 |
| valid | combined | low-score | 45 | 0 | 455 | 47 | 8 | 53 |
| valid | combined | low-margin | 64 | 0 | 436 | 28 | 8 | 72 |
| valid | dense | hash-random | 79 | 0 | 421 | 14 | 7 | 86 |
| valid | dense | high-score | 83 | 0 | 417 | 11 | 6 | 89 |
| valid | dense | low-score | 58 | 0 | 442 | 34 | 8 | 66 |
| valid | dense | low-margin | 64 | 0 | 436 | 24 | 12 | 76 |
| unseen | lexical | hash-random | 76 | 0 | 424 | 19 | 5 | 81 |
| unseen | lexical | high-score | 92 | 0 | 408 | 6 | 2 | 94 |
| unseen | lexical | low-score | 41 | 0 | 459 | 45 | 14 | 55 |
| unseen | lexical | low-margin | 52 | 0 | 448 | 38 | 10 | 62 |
| unseen | combined | hash-random | 77 | 0 | 423 | 19 | 4 | 81 |
| unseen | combined | high-score | 90 | 0 | 410 | 8 | 2 | 92 |
| unseen | combined | low-score | 49 | 0 | 451 | 43 | 8 | 57 |
| unseen | combined | low-margin | 61 | 0 | 439 | 35 | 4 | 65 |
| unseen | dense | hash-random | 74 | 0 | 426 | 19 | 7 | 81 |
| unseen | dense | high-score | 85 | 0 | 415 | 11 | 4 | 89 |
| unseen | dense | low-score | 56 | 0 | 444 | 34 | 10 | 66 |
| unseen | dense | low-margin | 70 | 0 | 430 | 23 | 7 | 77 |

Simulated reviewer selects true entity if its reference is in top five, otherwise returns none of these (unresolved, not asserted absent). Zero wrong links under this simulation follows from the oracle choice, NOT proof of actual review accuracy. The explicit exact-ID oracle upper bound is likewise hypothetical. High-score requests outperform uncertainty-first requests here because high-score cases are likelier known/matchable: if the objective is verified throughput under a fixed review cap, uncertainty alone is the wrong allocation heuristic. This is not necessarily the right rule when errors are highly consequential or review goals differ.

## Resource boundary

Candidate 23.571s shell, peak 390,300 KiB. Per cohort 200,000 query/reference pairs; lexical feature arrays 19,200,000 B, encoder vectors 1,382,400 B. Unseen actual encoding 1.485s, lexical features 7.751s, joint scoring/ranking 0.031s. Full brute catalog search; compare indexed candidate generation before scaling. No real human minutes or watts.

Independent audit checked 5,200,000 feature/cosine values, 3,000 ranked decisions and all review outcomes; six deliberate corruption controls rejected. Candidate/audit/complete repeat 23.571/20.386/26.818s. Repeat exact summary=True, exact review receipts=True. Array checks in [aggregate receipt](summary.json); no raw source data committed.

Reproduce:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/open_set_entity_clarification.py SOURCE_ZIP MINILM_ASSETS LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/open_set_entity_clarification_audit.py SOURCE_ZIP LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/open_set_entity_clarification.py SOURCE_ZIP MINILM_ASSETS REPEAT_OUT
```

Architectural implication: retrieval, candidate rank, authoritative identity and clarification should be separate interfaces. Preserve an explicit unresolved state and do not let a high similarity score update durable memory.
