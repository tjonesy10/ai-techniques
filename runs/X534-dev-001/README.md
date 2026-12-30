# X534 — Durable clarification memory during candidate expansion

**Result:** six integrity gates passed. Retaining revision-bound evidence eliminates all repeated questions, improves the final diagnostic outcomes, and passes the separate label-adoption threshold for human descriptions but not generated descriptions. No autonomous release.

## Reproduce

Protocol [X534](../../docs/regex-durable-clarification-protocol.md), frozen and published before scoring at `984f8e3abb84d5fb2a3cd719beb8574566497c67`. Reuse the X533 already-scored cohort, not a new holdout. Pinned MIT NL-RX source (data only, no upstream execution):

```sh
git clone https://github.com/nicholaslocascio/deep-regex.git /tmp/nlrx
git -C /tmp/nlrx checkout 096490db7f4b0394fbb46b914cb35a0aa1cba29c
timeout 600 python3 -m tools.x534_regex_durable_clarification /tmp/nlrx runs/X534-dev-001/result.json
python3 -m unittest discover -s tests -p test_clarification_ledger.py -v
```

The exact X533 pool digest and initial rank10 outcomes reproduce. Every episode expands to the same source-only pool of up to 20 canonical languages; both policies can ask six more questions. Cold starts over; warm starts with the same-intent transcript persisted in SQLite and read after reopen. Both policies choose candidate-only pair distinctions then boundary probes. Reference membership is an offline stand-in for user answers; no actual user, model forward, or weight edit.

## Results

| View | Policy | Correct unique | Wrong unique | Empty | Multiple | Questions after expansion | Repeated initial questions |
|---|---|---:|---:|---:|---:|---:|---:|
| Human | Initial rank10 | 46 | 12 | 14 | 0 | 410 initial | — |
| Human | Cold restart | 50 | 14 | 8 | 0 | 423 | 307 |
| Human | Same-revision warm | 50 | 8 | 14 | 0 | 370 | 0 |
| Generated | Initial rank10 | 57 | 8 | 7 | 0 | 422 initial | — |
| Generated | Cold restart | 56 | 10 | 5 | 1 | 424 | 331 |
| Generated | Same-revision warm | 57 | 7 | 8 | 0 | 388 | 0 |

Warm uses 758 after-expansion questions vs cold 847 (10.51% fewer overall); per view 12.53%/8.49%. Initial questions (832) are common sunk acquisition; counting both stages, 1,590 vs 1,679 total requests. Eliminated 638 duplicates, but substituted additional novel challenges, so question savings are much smaller than duplicate elimination. Warm improves correct unique 106→107 and wrong 24→15. The generated view misses the 10% per-view gate; neither arm is safe to publish a semantic interpretation solely from surviving uniqueness. The 37 full-pool omissions remain.

Per stream: 29,591 pair products (28,972 short Python comparisons), 2,596 reference products (2,378 short checks), 2,437 oracle labels (2,191 short checks), 59 independently witnessed wrong singleton results across stages and arms. No mismatches or replay/budget errors. All 144 scopes retained exact evidence after reopening. Reverse receipt digest `ce1fea5c46b73efee9fb5bb87b51ddf0633afe2d0a0c7f064ae89796ed792aa6` exactly matches.

## Durable worker

[Ledger](../../runtime/clarification_ledger.py): locally persisted evidence is bound to a request scope, intent revision, word and Boolean answer. An immutable prior revision is never promoted to current merely because its word still matches. The caller is authorized to advance the revision in this fixture; real authorization and key management remain outside the prototype. The HMAC does not protect against the fixture signer lying, an attacker with DB write/key access, incomplete data, or a mistaken intent revision chosen by an upstream caller.

24 synthetic scopes per stream, actual process exit after insertion before commit on revision 1, and after commit on revision 2: 96 exits total, all recovered. A rollback can be retried and committed evidence is idempotently replayed. In each stream 144 stale/tampered/conflicting receipts held, 24 stale CAS advances denied, 24 changed labels reject unscoped carryover while historical evidence remains readable under its named revision. No external actions, safety authorization, or production trust-root claim.

Wall 107.46s; parent CPU 102.22s + child 5.19s = 107.41s. Partition 40.30 CPU s; source candidate construction 42.67; first/reverse eval 9.87/9.20. First initial durable persistence 0.196 CPU s, cold selection 0.276, warm including new writes 0.333; SQLite main DB 200,704 bytes (reverse 212,992, crash cohort 20,480); no economy of CPU established. Human question reduction is promising, separate from machine resource savings and real human workload.

Next: keep scoped evidence as a local memory primitive, not an autonomous decision gate. Test a genuinely different candidate acquisition mechanism on fresh source cohorts (preserve 58 untouched), or integrate durable clarification into the typed work/skill runtime with explicit user revision and authority. Avoid more rank-diversity tuning. No power measurement.

[Machine-readable results](result.json).

Regression: all 599 unittest cases executed with pinned dependencies plus jsonschema 4.26.0 (598 passed, one skipped); both new targeted tests passed. 4,574 corpus records, 61 resources, preregistration/derived/links/diff checks passed.
