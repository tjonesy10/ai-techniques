# X614 — Rust/Blood native receipt envelopes and shared durable worker

**Adoption gate failed on cost, passed on finite correctness.** Both native executables passed all 198 independently labeled single-envelope controls (180 malformed inputs fail closed, 18 valid inputs receive the expected gate status) and all 240 synthetic worker events per arm. Each had 24 actual subprocess exits at before/after-commit boundaries, subsequently recovered without extra or corrupted durable receipts. No real external effect or network delivery has been tested.

| Metric | Rust | Blood |
|---|---:|---:|
| Exact single-envelope cases | 198/198 | 198/198 |
| Exact durable event/status and SQL state | 240/240 | 240/240 |
| Crash exits recovered | 24/24 | 24/24 |
| Median entire 80-event worker cycle | 7.302 s | 8.139 s |
| Median child CPU per cycle | 7.206 s | 7.965 s |
| Median per-call gate wall time, excluding crashed events | 1.933 ms | 1.839 ms |

Three alternating repetitions, using fresh SQLite databases and isolated synthetic keys each time. Rust wall seconds: 7.302, 7.477, 6.276; Blood: 8.249, 6.944, 8.139. Blood's gate median was 4.8% faster, but whole-worker median 11.5% slower. Blood won one paired trial; no precise general speed ratio or significance claimed. Gate call time includes process startup; whole cycle includes Python subprocess startup and SQL I/O, not just the kernel. No power estimates.

Each fresh key starts with a known dispatch and authenticated synthetic observation, then crashes immediately before or after commit, restarts, replays, loses read permission, regains permission with new revision, receives conflicting effect ID, wrong payload, wrong key and missing observation, then final replay. The oracle checks the exact stored effect, payload and initial revision, count across all keys, outcome, release revision and actual crash exit code. This is an independent categorical oracle maintained by the same author, not external replication. The SQLite adapter reuses the existing [receipt schemas](../../runtime/verified/adapters/receipt_release_fixture.py); only the pure decision/parser changes, so crash recovery is **shared-adapter** durability, not a Blood-native disk or concurrency proof. The input parity scope is bounded single-envelope UTF-8, not arbitrary streaming, malformed multi-line data or unbounded memory. Nothing enters a production runtime.

[Protocol and evidence boundary](../../docs/blood-durable-receipt-protocol.md), frozen before measurement at 96f9dd559c124e5aac4408dfd0046198cb5ec91b. Rust built the existing `receipt_gate` binary unchanged; Blood compiled from the direct source port using 0.0.30 and Debian clang 19.1.7, as in [X613](../X613-dev-001/README.md). Rust used 1.101.0 with dev debug symbols disabled. No external dependencies, calls, paid jobs or installer scripts.

```sh
# With pinned compiler paths and a sanitized environment; from repository root:
(cd runtime/verified && CARGO_PROFILE_DEV_DEBUG=0 cargo build --offline --bin receipt_gate)
(cd experiments/x614-durable-receipt-language/blood && blood build --dev --offline -o receipt_language)
python3 experiments/x614-durable-receipt-language/run.py \
  --rust "$PWD/runtime/verified/target/debug/receipt_gate" \
  --blood "$PWD/experiments/x614-durable-receipt-language/blood/receipt_language" \
  --out /tmp/x614-results.json
```

Raw per-event evidence, timings, expected verdicts and pass bits: [receipt.json](receipt.json). The no-migration result agrees with X613's complete verification loop rather than unchanged type-check speed. The next independent question is whether matched coding agents can deliver more correct repairs per token and review minute in Blood. Use identical models, blinded instructions, random counterbalanced language order, held-out defects and external adjudication; no extrapolation from scripted mutations to agent productivity.

Repository checks: corpus/preregistration/resource/link validation and generated scoreboard/site checks passed. Full offline unit suite: 793 tests, one skipped, zero failures after adding missing ONNX runtime and tokenizer packages to an isolated temporary dependency directory (existing NumPy 2.3.5, SciPy 1.17.0 and scikit-learn 1.8.0; not a strict reproduction of every pinned Python dependency).
