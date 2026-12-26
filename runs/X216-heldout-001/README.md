# X216: lossless daily checkpoints across long business workflows

**4/4 preregistered gates.** The unchanged X215 text-first policy, sequential processing, daily checkpoint/reconstruction and full-prefix replay all produced byte-identical, independently verified receipts across two new 56-business-day schedules. All 455 closures correctly processed, 8,095 later closed-case cutoffs with no resolved report leakage. Exact 10,321 inbound event receipts (8,705 nonnull action intents, 1,616 silence), 99 proactive follow-ups, 13,487 complete report rows across 112 cutoffs, 1,744 attachment filename receipts. No wrong case or epoch, extras or missing report rows. No sends.

| Policy | Source row visits | Logical source bytes processed | Checkpoint bytes written + read | Worker wall | Peak RSS |
|---|---:|---:|---:|---:|---:|
| Uninterrupted sequential | 10,433 | 2,211,741 (same source once; logical) | 0 | 0.468s | 49,672 KiB |
| Daily checkpoint/reconstruct | 10,433 | 2,211,741 | 20,945,138 | 2.306s | 56,008 KiB |
| Daily full-prefix replay | 244,666 | 52,204,319 | 0 | 6.132s | 53,272 KiB |

Source bytes are canonical serialized logical processed bytes, not disk traffic. Checkpoint writes/reads actual byte counts, atomic file replace and fsync; latest snapshot only, full case state retained, reconstructed Python objects cleared each cutoff, checksum plus seed/day/prefix commitment. No crash test in this experiment (X213 addressed actual local process exits). Checkpoint second pass 2.410s. Checkpoint saves 95.76% source parsing bytes, **55.64% including checkpoint read/write bytes**, 62.39% wall vs replay; uninterrupted wins if no restart/persistence needed. Peak checkpoint 198,996 bytes; cumulative checkpoint traffic is much larger than source. No claim of distributed durability or physical delivery.

Coverage: 175 supplier,142 payment,138 risk closures; 887 paused report rows, 1,720 overdue rows, 284 stale payment rows, 2,870 open finding rows. Exact all 22,156 outstanding items. Typed timing-only X212 baseline found all99 due case-days; privileged first-item-only report projection 6,080/13,487 exact. Two repeated checkpoint runs and all policies' receipts byte-identical. 6 corrupted receipt controls and 6 corrupted checkpoint controls rejected. The audit comparison lists all event/family and stage strata; misses retained (empty). Two independently generated fresh source tapes from author pinned core code, all three public 14-day tapes replicated byte-identically. Preparation 4.318s, reference 0.842s, audit 2.842s; peak ref 62,768 KiB, audit 289,648 KiB. Preparation RSS not measured, capped. No power or monetary cost. This is still a controlled template language and authored simulator, not external operations.

## Reproduce

[Protocol](../../docs/vendor-long-horizon-checkpoint-protocol.md), [manifest](source-manifest.json), [audit](audit.json), [policy audit](policy-audit.json), [misses](misses.json). Registered e4db3e23871162261283beacf672b77bd6b6e507; frozen 2adfefffa4e39951f588b0fda15f75bf449a3dcd. Acquire X214 pinned data/source.

```sh
env -i PATH=/usr/bin:/bin "$(command -v python)" -I -S tools/x216_prepare.py /path/to/pinned-source /path/to/pinned-tapes runs/X216-heldout-001/source-manifest.json /tmp/x216/prepare
env -i PATH=/usr/bin:/bin "$(command -v python)" -I -S tools/x215_reference.py /tmp/x216/prepare runs/X216-heldout-001/source-manifest.json /tmp/x216/ref fresh
python -m tools.x215_run /tmp/x216/ref/visible.json /tmp/x216/sequential
python -m tools.x216_run /tmp/x216/ref/visible.json /tmp/x216/checkpoint checkpoint
python -m tools.x216_run /tmp/x216/ref/visible.json /tmp/x216/repeat checkpoint
python -m tools.x216_run /tmp/x216/ref/visible.json /tmp/x216/replay replay
python -m tools.x216_audit /tmp/x216/ref /tmp/x216/sequential /tmp/x216/checkpoint /tmp/x216/repeat /tmp/x216/replay /tmp/x216/audit.json
```

**Next:** incremental case-scoped checkpoint persistence to reduce the 20.95 MB read/write traffic; separate active state from immutable resolved tombstones; then test language drift and a model/verified clarification fallback.
