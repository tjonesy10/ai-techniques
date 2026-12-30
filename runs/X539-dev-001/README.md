# X539: durable source-bound arithmetic receipts

[Protocol](../../docs/source-bound-calculation-dag.md) | [Machine result](result.json) | [Runtime](../../runtime/source_bound_dag.py) | [Driver](../../tools/x539_source_bound_dag.py)

All six integrity gates passed on the previously used ConvFinQA dev_turn archive. Screened 1,490 turns; selected 48 distinct source documents (16 each table-only, prose-only, mixed). Held 65 unresolved, 59 ambiguous, 475 literal-only and 79 unsupported syntax/operands/binding/cells/unbound; 184 duplicate documents and 580 cap exclusions. Reference programs and parent annotations feed the fixture issuer. No answer labels accessed. This is not held-out natural-language reasoning or evidence of exact operand semantics.

| Checks per replay | Outcome |
|---|---:|
| Independent source address/number checks | 200 exact |
| Current receipts across 2 versions | 96 exact, idempotent |
| Rehashed wrong receipt controls | 480 held |
| Same-number different observed address | 10 held (all compute exactly the same values) |
| Old receipts after source revision, same values | 48 held |
| Revoked then restored under new epoch | 48 held |
| Real child exits before/after commit | 48 + 48 recovered |

All current arithmetic values matched the independent Decimal reference. The 10 same-value substitutions demonstrate why arithmetic correctness alone cannot establish correct provenance; the argument is independent of the final numerical answer. The raw document, source coordinates, raw surface hash and version are compiled into stable per-revision cell identities. The adapter verifies their reconstruction under the same transaction as existing X523 receipt checks. Legacy value-only APIs must not be exposed in this scoped worker. The source revision and process interruptions are synthetic; the original table and prose are real external benchmark material.

Forward/reverse wall 4.19/3.03 s, parent CPU 3.12/2.30 s (excludes child CPU). Identical digest `b82564d183a6ef41b865b531c4b5fba3d5f51fc03dac552989a0480adbe9b596`. No economic adoption claim or wall power measurement. No model forward, real permission, semantic address annotation or finance-unit inference. The public fixture signature is not security against malicious database access; the typed source path does not authenticate the truth of the source itself.

Next: source-bound *literal* observations alongside arithmetic, then independently qualified external semantic addresses and retraction/correction, not more same-split tuning. Keep the unresolved turns held. Compare full raw rescans versus authenticated compact evidence manifests under realistic repeated document revision and include all ingest/reconstruction/verification costs.

Reproduce from [pinned archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), SHA256 `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:
```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 420 python3 -m tools.x539_source_bound_dag /tmp/convfinqa.zip /tmp/x539-result.json
python3 -m unittest tests.test_source_bound_dag -v
```

Publication: 613 tests (612 passed, one skipped), three targeted regressions; 4,610 corpus records, 61 pinned resources; all preregistration, derived artifact, link and whitespace checks passed. Preregistration published before running in commit `28dd21d5afca9e9f0243304981ffb2964efc779c`.
