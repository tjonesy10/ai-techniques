# X399: Formally specified incremental budget admission

[Frozen protocol](../../docs/formal-incremental-ledger-protocol.md), remotely published freeze 490f4d691faaf483a414d6823659a741551032cf before checking. Lean 4.37.1, commit 6be762c4573d467cf3159beda61a8e74cc269a36; downloaded official archive hash matched X376 (dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1). First-pass proof checks succeeded. [Positive log](positive.log) shows all five named theorems use only standard propext. [Negative log](negative.log) rejects the intentionally false cost-overwrite theorem by decide, not a parser/import error.

The Lean executable generated all 1,512 length-three traces, 4,536 transitions. Independent Python dictionary/sum oracle matched **all 4,536**, including 1,738 new admissions, 430 idempotent retries, 860 conflicting retries rejected and 1,508 cap rejections. Corrupted decision, total and receipt outputs all rejected. All protocol gates passed; no tuning/correction required. [Audit summary](audit.json). Raw traces are synthetic and reproducible rather than stored; their hash is in metrics.

Reproduce from disposable directory with pinned Lean archive, after verifying SHA:
```sh
cp /path/to/repo/formal/X399/*.lean .
timeout 60 /path/to/lean -o Ledger.olean Ledger.lean
LEAN_PATH="$PWD" timeout 60 /path/to/lean Negative.lean # expected exit 1
LEAN_PATH="$PWD" timeout 60 /path/to/lean --run Enumerate.lean > traces.txt
python /path/to/repo/tools/x399_ledger_audit.py traces.txt
```

## What can and cannot be claimed

Exact incremental cost/receipt conservation is established for the pure Lean transition under the consistent input assumption. Retry idempotence, conflicting-ID rejection and fresh cap rejection/exact transition are checked for arbitrary natural numbers. The exhaustive finite oracle separately validates executable behavior on the stated test domain. The definition does not enforce uniqueness or correct scope of arbitrary input receipts, durable journaling, concurrent admission, actual charges, remote effects or authorization. No Rust code is verified by these results; no wall power or inference performance measured. Next: implement a small std-only Rust port, compare exact serialized state and decisions against Lean and independently generated traces, test overflow and receipt-scope typing, then compose state transitions under concurrency and crash recovery. Do not market this as a verified Rust runtime.
