# X638 — formal concurrent reservation and authority model

[Protocol](../../docs/formal-effect-race-proving-ground.md) and six configurations frozen at `71fed8f844e832469ff532bef439620b5db112b0`. Official final-release TLC v1.8.0, manifest revision 7695719; SHA256 31fe0a81bb10c68f42b1a3fbfb9b3134122e866bfe6191869291b4d41a55191c checked before execution. OpenJDK 21.0.13.1. Two asynchronous workers may cache prior attempt status and permission snapshots. All six acceptance checks pass.

| Configuration | Generated states | Distinct states | Result |
|---|---:|---:|---|
| [Good, 2 attempts](good2.log) | 38,965 | 7,290 | All seven invariants pass; zero queued |
| [Good, 3 attempts](good3.log) | 72,671 | 13,535 | All seven invariants pass; zero queued |
| [No generation compare](nocas.log) | 161 | 88 | NoUnsafeRetry violated |
| [No endpoint fence](nofence.log) | 506 | 233 | NoLateCommit violated |
| [Stale cached write grant](stalegrant.log) | 143 | 80 | NoUnauthorizedDispatch violated |
| [No current read grant](noread.log) | 2,298 | 857 | NoUnauthorizedRelease violated |

Every mutant terminated with TLC exit 12 and an invariant counterexample. The no-generation-compare witness is even simpler than concurrent workers: one worker reuses its stale initial observation twice, creating two pending attempts. The current decision function of X637 cannot itself prevent this; atomic comparison and reservation must surround it. Preserved [receipt](receipt.json) and full checker logs. Whole six-command wall interval 12.13 s, no efficiency or CPU-cost comparison.

This is bounded model checking with trusted atomic transitions, monotone revocation, exact attempt-specific status and endpoint fencing. It is not a proof that Rust/SQLite implement these atomic steps, does not model distributed propagation, does not authenticate remote evidence, and makes no liveness or arbitrary-sized concurrency guarantee. Next connect the actual Rust gate to a durable generation reservation and commit-time/settlement checks in the fixture; compare against independent reference and force stale snapshots, same-ID races and interrupted workers.
