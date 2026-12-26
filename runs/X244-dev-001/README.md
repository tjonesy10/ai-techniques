# X244: compact attested scope projections

**5/5 gates passed.** Preserve exact X243 certificate decisions while moving the full financial-data index out of the answering process. A 105,277-byte projection plus registry replaced 18,336,877 raw source bytes in the verifier (0.574%, about 174× smaller). Median answering-worker peak RSS fell from 172,648 to 17,292 KiB (90.0% lower).

This is **development reuse of X243**, not a new held-out quality score. The source builder retains all 191 rows matching the six required scopes across 32 requests, including an empty inventory for the one missing role. The independent SQLite census rebuilt all 121,652 source observations and verified every projected record, registry entry and trusted root. Eight artifact corruptions rejected (including jointly rehashed malicious projection/registry against unchanged trusted root); two additional candidate request substitution controls rejected. All 384 decisions match X243; 5 fresh paired workers × 100 passes × 384 decisions = 192,000 decisions per method, 384,000 total; 15,500 accepted and 176,500 held **per method**, repeated same cases, not independent accuracy samples. All repeated verdict vector digests identical.

| Matched worker median | Full source | Attested projection |
|---|---:|---:|
| Runtime data bytes (not code or receipt input) | 18,336,877 | 105,277 |
| Peak process RSS (KiB) | 172,648 | 17,292 |
| Setup wall, seconds (includes receipt input) | 0.746107 | 0.012790 |
| 38,400 decision scoring wall, seconds | 0.229566 | 0.191196 |
| Setup CPU, seconds | 0.743906 | 0.012789 |
| Scoring CPU, seconds | 0.229575 | 0.191256 |
| Full subprocess wall, seconds | 1.111106 | 0.244528 |

Warm scoring wall was ~16.7% lower; setup was ~58.3× faster. The one-time source builder was not eliminated: process peak RSS 168,028 KiB, ~1.039s internal build, ~1.128s full subprocess. Independent SQL audit and controls ~1.035s subprocess. Total builder + audit 2.162s. Using those complete subprocess costs but worker internal setup+scoring savings of 0.772s per 100-pass fresh worker, estimated serial break-even is ~2.80 workers (at least three comparable fresh workers, subject to timing variation); no generalized deployment or power claim. Source download excluded from both; a single worker or a constantly changing set of requests may not justify projection. Full individual timing samples preserved in [summary](summary.json).

## What the trust contract means

The verifier accepts a trusted registry digest out of band; the registry binds request IDs to envelope digests; each envelope contains all exact-scope source candidates. A proposal cannot publish a replacement digest and grant itself authority. The independent builder audit established completeness for the fixed snapshot and closed request list. A later snapshot, new query, changed role requirement or revoked authority needs a new authenticated root; this is not a signature scheme, remote endpoint authentication, live revocation protocol or proof of completeness for arbitrary text. Raw data/envelopes remain local; only aggregate sizes and digests are published. Exact independent replay needs X243 snapshot bytes.

[Protocol](../../docs/sec-attested-scope-projection-protocol.md) · [X243 source and decision census](../X243-heldout-001/README.md). Next: explicit root generation transition, retention and invalidation for changing snapshots, with deliberate conflict, missing facts, lost update and stale-root challenges. Keep source verification and publication transactional.
