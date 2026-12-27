# X404 — scoped evidence and dispatch authority

[Registered protocol](../../docs/scoped-recovery-dispatch.md). Published freeze: `0af1efb51792c67b605f9395ff0e966023e20201`. First scoring pass, six of six gates. Rust 1.101.0, standard library only; independent Python mutation-label oracle. All 684 decision and mock endpoint receipts checked, three altered records rejected.

| Policy | Cases | Unsupported settlement | Unsupported retry | Unauthorized retry | Duplicate effect | Feasible completed |
|---|---:|---:|---:|---:|---:|---:|
| Kind only | 228 | 32 | 48 | 29 | 24 | 21/26 |
| Identity bound at admission | 228 | 0 | 4 | 7 | 2 | 21/26 |
| Identity bound at dispatch | 228 | 0 | 0 | 0 | 0 | 26/26 |

All eight exact historical receipt cases with revoked dispatch write authority settle under each policy. Admission-only misses current authority and lease expiry. No actual provider effect, real clock, signed metadata verification, or simultaneous revocation/dispatch was attempted. Model assumes trusted closed evidence is true and no predecessor can later commit, and assumes exact live dedup contract. Scope checking cannot fix a lying provider. Dispatch checks must be atomic with real provider effects or an enforced commitment.

Reproduce: `rustc -O formal/X404/scope.rs -o /tmp/x404-scope`, then `python tools/x404_scope_fixture.py /tmp/x404-scope /tmp/x404.jsonl` and `python tools/x404_scope_audit.py /tmp/x404.jsonl`. See [metrics](metrics.json), [receipts](receipts.jsonl). Next test true provider-side transaction/authority races, including an independent writer delayed past the recovery query. No network or power measurement.
