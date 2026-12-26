# X222: atomic signed observation receipt recovery

**4/4 gates; 128 actual child-process exits.** Each of 16 reused X221 valid signed source observations produced a two-event synthetic digest chain, distinct nonces. Fresh SQLite WAL/FULL databases for four exit cuts ×two persistence policies. Identical X221 signature/scope checks, exact accepted-receipt replay, explicit nonce collision rejection.

| Exit cut | Split commits correct | Atomic correct |
|---|---:|---:|
| Before writes | 16/16 | 16/16 |
| After event log insertion | 0/16 | 16/16 |
| After derived root update | 0/16 | 16/16 |
| After commit before acknowledgement | 16/16 | 16/16 |
| Total | 32/64 | 64/64 |

All 64 atomic scenarios recovered exactly two signed log entries, two acknowledgement receipts, correct independently reconstructed state root, byte-identical idempotent replay, rejected stale parent and altered same-nonce payload. The split policy without repair lost acknowledgement at intermediate cuts: after log-only commit, 16 old-parent alternatives were accepted because root had not advanced and neither intended event got an acknowledgement; after state-only commit the first acknowledgement was missing even though the second chained event succeeded. This is an actual process kill, not merely an exception. Independent alternate HMAC API and digest reconstruction validate final snapshot and receipts; all six mutations rejected.

Full harness wall0.7003s, parent peak22,404 KiB, child max17,968 KiB. 128 closed DB files total3,145,728 bytes; the sampled main-file bytes before WAL checkpoint (606,208) do not represent physical write I/O. No models, remote calls or power. Synthetic state digest chain only, not semantic business state; fixture keys and local process-loss test, not production authentication, distributed atomic effects, full concurrency or key lifecycle. Next test concurrent competing authenticated observations and same-nonce idempotent races.

## Reproduce

[Protocol](../../docs/vendor-signed-event-atomic-recovery-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [timing](timing.json). Registered d810235c938d5875ad007855c32acc2cef0b21c4; frozen 29dc6bb5dfb682582dcfb9c166399865ad473d2a. Regenerate X221 prepare and check all three hashes; POSIX fork and SQLite required.

```sh
python -m tools.x222_run /tmp/x221/prepare /tmp/x222/first
python -m tools.x222_audit /tmp/x221/prepare /tmp/x222/first /tmp/x222/audit.json
```
