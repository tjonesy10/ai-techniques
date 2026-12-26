# X213: durable proactive follow-up intent release

**4/4 preregistered gates.** Case-scoped transactional revalidation preserved all eligible simulated intent releases, including when an unrelated case changed, and blocked every invalid release.

| Policy | Eligible released / eligible | Invalid releases | Valid held |
|---|---:|---:|---:|
| Blind | 96/96 | 192 | 0 |
| Global revision | 48/96 | 0 | 48 |
| Case scoped | 96/96 | 0 | 0 |

The 16 due markers from X212 are reused, not a new held-out benchmark. Six controlled handoff conditions × three policies × three crash schedules give 864 trials and 2,592 attempts per run. Actual child process exits before or after SQLite commit occurred 576 times per run, followed by two retries. A single durable receipt and at most one local effect survived every schedule. Across two runs: 1,728 trials, 5,184 attempts, 1,152 intentional process exits. Independent direct truth-table/SQL audit, all 864 outcomes per run, six rejected corruptions and byte-exact canonical receipts.

Joint worker wall 2.137/2.047s, peak RSS 27,672/27,408 KiB. At the measurement point each SQLite database was 864,256 bytes; audit wall 0.0396s. Includes process creation and retry overhead, not a per-policy latency comparison. No model calls, actual emails, external effects, monetary cost or power measurements. Case-state mutations are synthetic, and the SQLite transaction does not prove distributed exactly-once execution.

## Reproduce

[Protocol](../../docs/vendor-proactive-release-protocol.md), [pinned inputs](source-manifest.json), [audit](audit.json), [timing](timing.json). Registered c178a6357772a37f1caa3e7583434b0a02cfcf95; implementation 20b2762af2c89262f6c4fe2da7402623fed07562. First regenerate X212 visible input and first receipt per [X212 report](../X212-dev-001/README.md).

```sh
python -m tools.x213_run /tmp/x212/prepare/visible.json /tmp/x212/first/receipts.json /tmp/x213/first
python -m tools.x213_run /tmp/x212/prepare/visible.json /tmp/x212/first/receipts.json /tmp/x213/repeat
python -m tools.x213_audit /tmp/x212/prepare/visible.json /tmp/x212/first/receipts.json /tmp/x213/first /tmp/x213/repeat /tmp/x213/audit.json
```

**Next:** broaden from typed follow-up timing to independently validated actual business-policy state and text observation extraction. Do not treat a locally committed intent as an externally delivered action.
