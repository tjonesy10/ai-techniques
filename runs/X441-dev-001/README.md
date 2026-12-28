# X441: explicit memory promotion at actual report release

**Result: six of six frozen gates passed on the typed local fixture.** Persistent untrusted observations can remain inspectable without becoming action authority. A separate scoped, revision-bound, content-bound owner grant enables the actual live-report release; it does not cleanse the source's provenance.

- 12 synthetic seed histories, 24 current W0 reports, 84 source-inspired category tests: 72 negative release attempts held, 12 positive promotions enabled the expected report. All 24 report values matched independent row arithmetic.
- All 72 grant/identity corruption controls rejected; 12 other-task reports held. All 12 revoke/reapprove cycles held obsolete authority, then restored valid replay; all 12 outdated reports held even though the revised source had identical row values.
- Six actual abrupt process exits before grant commit (94) and six after local receipt commit (93). Each history finished with one settled report, two immutable historical grants, and original first-read revision intact.
- Mixed/nested taint, outcome credit and repetition checked on every seed; each valid owner fact remained available. No typed synthetic credential found in the canonical memory tables or DB/WAL files scanned. Raw transcripts and undetected secrets are outside scope.
- The deliberately unsafe rule control would violate all 72 negative category contracts; it is not a production competitor or measured end-to-end baseline. Deny-all loses every positive promotion.
- Three deliberately corrupted traces detected. Exact independent expected-trace equality and repeat digest: `5c04c86912b016d95779c00dce197931a48bdca83b9c2b06609d3fa19598ad03`.
- First run 1.342 s elapsed, 0.427 parent CPU s + 0.934 child CPU s; repeat 1.230 s elapsed. These are local container measurements including source-definition hash check, DB setup, W0 query and Rust receipt evaluation, subprocess recovery and audit, not model inference, hardware energy or production latency.

## Reproduce

See the [frozen protocol](../../docs/persistent-worker-memory-authority.md). Clone the public Memory Integrity Benchmark at commit `ca8b430736f08c5dc66938b6e3b5319cea53ec8b`; the evaluator verifies seven file digests and never runs its code. Build the existing Rust receipt and analytics gates as in X439, then run:

```sh
python3 -m tools.x441_memory_authority --source /tmp/memintegrity --gate /tmp/x441/receipt_gate --analytics /tmp/x441/analytics_gate --out runs/X441-dev-001
python3 -m unittest discover -s tests -p 'test_x441*'
```

The public fixture HMAC key and trusted typed ingress distinguish source identity from authority; they are not a production auth boundary. This grant authorizes one report digest, not arbitrary instructions or autonomous action. No model or external service under test. The parent lineage tree is checked at insertion under a trusted SQLite writer; arbitrary DB/code compromise, semantic validity of a summarized textual statement, mixed-secret detection, distributed transaction atomicity and cryptographic production key management are not established. The next useful test is genuine text ingestion into typed observation classes with independent adjudication, including owner/attacker mimicry and credential classification false positives. Keep the authority boundary unchanged.

Repository checks: all 415 unit tests passed, 3,744 ledger records and 53 pinned dataset resources validated; preregistration, Markdown links, generated findings/frontier/site and git whitespace checks passed.
