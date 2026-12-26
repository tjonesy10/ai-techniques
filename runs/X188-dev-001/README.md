# X188: online hypothesis-family expansion from exact predictive surprise

[Protocol](../../docs/adaptive-world-family-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). Fresh 64 five-bit authored workflows, 96 tasks each, eight hidden regimes (four additional signed/threshold/parity cases). Narrow family 327 hypotheses; expanded 561. Same noisy probes and actual authority gate as X186. Adaptive expands after two surprising exact observations within eight exact receipts, with 25% posterior mass assigned to new hypotheses, never contracts. No real actions, no natural-language parsing.

**5/6 gates, primary improvement fails.** Adaptive 96.73% overall, 64.42% as many active hypothesis evaluations as always-expanded, 42.02% of exact-all check count. In targeted regimes3–6, narrow 96.39%, expanded 97.98%, adaptive 96.74%, scheduled 98.18%. Adaptive's +0.36pp (11 more correct) does not meet +2pp. Scheduled comparison is important: fixed expansion at tick32 is privileged to the approximate drift schedule of the authored regimes and not evidence of robust scheduling.

| Policy | Correct / 6,144 | Exact checks | Missed | Mean active hypotheses | Expansions |
|---|---:|---:|---:|---:|---:|
| narrow | 5,933 (96.57%) | 2,651 | 211 | 327.0 | 0 |
| expanded | 5,982 (97.36%) | 2,481 | 162 | 561.0 | 0 |
| adaptive | 5,943 (96.73%) | 2,582 | 201 | 361.4 | 25 |
| scheduled | 5,989 (97.48%) | 2,508 | 155 | 483.0 | 64 |
| check-all | 6,144 (100.00%) | 6,144 | 0 | 0.0 | 0 |

Zero invalid releases for all because no unchecked effect is allowed. Adaptive expanded in 25/64 worlds, 19/32 of the expanded-family regimes: 0/8 stable, 0/8 OR, 2/8 recurring in-family, 2/8 majority, 7/8 signed AND, 5/8 negation, 5/8 subset threshold, 4/8 out-of-family parity. Neither model can represent parity. The exact-surprise trigger misses regimes where valid actions are incorrectly held and rarely verified, so evidence selection is coupled to the errors we want to detect. Always-expanded and scheduled beat adaptive both in accuracy and fewer exact checks, but evaluate more hypotheses. First 8 ticks after changes adaptive 91.74%, narrow 92.08%, expanded 91.63%, scheduled 92.30%. No evidence of faster recovery from this trigger. Check-all remains 100% and actually cheapest local computation if the authority is as cheap as here.

**Verification:** 30,720 decisions, 640 exact in-process state checkpoint roundtrips, six rejected corruptions and byte-identical repeat. Independent set-based grammar and distinct world generator/likelihood replay. Actual candidate 1.817s, repeat 1.717s, audit 1.166s, peak candidate RSS 68,060 KiB. Active hypothesis count is an operation proxy, not CPU cost or power; adaptive local policy time 0.160s vs expanded 0.201s and narrow 0.154s. No energy measurement. [Audit](audit.json) · [timing](first-timing.json) · [repeat](repeat-timing.json). Reproduce:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x188_run /tmp/x188.gz /tmp/x188-timing.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x188_audit /tmp/x188.gz /tmp/x188-audit.json
```

Recommendation: compare random/exploratory exact checks for often-held actions and model-aware discovery, but shift next to actual external text/structured task binding so the lab does not overfit narrow authored worlds. Confirm through independent held-out evaluations; do not infer general learning.
