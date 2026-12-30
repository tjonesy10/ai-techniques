# X535 — Evidence-bound recurrent specialist receipts

All six integrity gates passed; the separate CPU economic gate failed. The integrated worker never confuses a compatible finite candidate with authoritative intent. A receipt becomes obsolete when any evidence, candidate bank generation or intent revision changes.

Protocol: [frozen preregistration](../../docs/regex-bank-receipt-protocol.md), published before measurements at `46cb8c1653da9e6a886e2dd66cc4656a7fc1575d`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python3 -m tools.x535_regex_bank_receipts runs/X535-dev-001/result.json
python3 -m unittest discover -s tests -p test_clarification_receipts.py -v
```

Authored synthetic candidate banks only: 24 scopes with four stages per order, not new external language tasks. The compatibility engine evaluates quotient FP32 recurrent weights and direct indexed DFA tables against exactly the same candidate strings and evidence. Python fullmatch supplies an independent bounded reference; deterministic receipt verifier recomputes all surviving candidates. Each receipt is persisted in SQLite WAL/FULL under a write transaction that checks the active intent, bank and complete ordered evidence snapshot. Reads check the same identities under one snapshot.

| Observation | Forward | Reverse |
|---|---:|---:|
| Stage receipts | 96 | 96 |
| Independent membership checks (including crash fixture) | 1,044 | 1,044 |
| Reference mismatches | 0 | 0 |
| Stale receipts held | 72 | 72 |
| Stale reads held | 72 | 72 |
| Fabricated receipts held | 576 | 576 |
| Old bank CAS held | 24 | 24 |
| Actual exits recovered | 24/24 | 24/24 |
| Survivor-only cache aliases | 24 | 24 |

Exact reverse digest `153962b1f37d8614dd47d479c93da1eeebd0b29e679348b136d6241aa318d4a7`. A redundant but legitimate new observation leaves the compatible candidate set unchanged in all 48 cases, yet invalidates prior receipts. Each stream had 12 real uncommitted rollback exits and 12 committed-but-unacknowledged exits, with exact recovery.

Total wall 0.755 s, parent CPU 0.611 s, child CPU 0.146 s; each database 94,208 bytes after close. Shared source/table preparation 0.106/0.135 CPU s; direct indexed execution 0.00388/0.01069 s; recurrence including quotient construction, weights, matrix audit and execution 0.02822/0.02761 s. Recurrent auxiliary banks total 93,060 bytes vs full indexed 284,868 (sum across stages and crash fixtures), but the measured recurrence uses full indexed tables for preparation and verification; not a peak RAM gain. The recurrent economic threshold fails in both streams. Python independent reference 0.00112/0.00202 seconds, six rejects plus accepted write/replay/read 0.0530/0.0588 seconds.

No real model changes or external effects. Fixture caller controls revision, bank and signed labels; no claim of adversarial storage integrity, authentic user intent, production authorization, completeness outside finite candidate bank or protection from a malicious signer. A snapshot result is current only at its transaction, not a promise it remains current after return. Next: use this identity pattern in an actual multi-stage evidence-bound task, compare against ordinary verified code rather than keep accumulating synthetic demos.

Repository verification: corpus 4,594 records, 61 pinned resources, preregistration, generated findings/frontier/site, internal links and diff checks valid. Full test suite with pinned requirements plus jsonschema 4.26.0: 601 discovered, 600 passed, one skipped. Targeted receipt tests: two passed. Measurement uses the preinstalled NumPy version reported in the run; test dependencies are isolated.
