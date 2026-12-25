# X52: audited capability registry replay

Registered before this run: [b8afd84078e663a52cef9323a6444be0bbfdff84](https://github.com/tjonesy10/ai-techniques/commit/b8afd84078e663a52cef9323a6444be0bbfdff84). Prior X51 artifacts pinned at 713126af78c39a174d2ffec29f74237c16432924. Development replay of already observed data, not a new holdout. Five orderings × three phases × 90 eligible source-gated candidates × two domain-identity conditions × five policies = 13,500 receipts. Each policy/condition has 1,350 correlated proposals. The source validation cases repeat in the return phase.

## Results

| Domain identity | Policy | Correct unchecked | Wrong unchecked | Reviewed (assumed corrected if wrong) | Held |
|---|---|---:|---:|---:|---:|
| Named | Frozen | 1070 | 280 | 0 | 0 |
| Named | Periodic | 852 | 228 | 270 | 0 |
| Named | Global registry | 645 | 51 | 270 | 384 |
| Named | Scoped registry | 706 | 22 | 270 | 352 |
| Named | Full audit | 0 | 0 | 1350 | 0 |
| Aliased | Global or scoped | 645 | 51 | 270 | 384 |

At the same 20% review budget, named scoped registry admitted 22 wrong unchecked proposals vs 228 periodic-only (90.35% fewer) but held 352; vs global, 29 fewer wrong and 61 more correct unchecked. Target unchecked: 3 correct/5 wrong; one transient reopening demonstrates that eight audits cannot guarantee safety. Returning source automatically issued 352 correct/8 wrong vs global 260/4; global held 96 return candidates, scoped zero. When identity aliases both domains, scoped collapses exactly to global. No audit sees a non-audited label; the presumed perfect reviewer is not measured. Audited output counts assume immediate exact correction, not demonstrated review throughput. Wrong unchecked proposals still occur: never use this gate as action authorization.

Replay and serialization restore match all 13,500 receipts. Independent history reconstruction checks ordering, candidate identity, audit schedule, decisions and state; all six corrupt controls rejected. Three callback/state unit tests passed. CPU replay plus serialization plus receipt encoding 0.132s on this run; no model inference or real reviewer cost included. Energy, wall power, dollars unknown. No process exit, persistence or concurrency test here, only in-memory serialization.

## Reproduce

Decode the previous X51 archive via evaluator support for .b64. From repository root:

```sh
python3 benchmarks/capability_registry/evaluate.py runs/X51-heldout-001/dev_receipts.jsonl runs/X51-heldout-001/test_receipts.jsonl.gz.b64 /tmp/x52-replay
python3 benchmarks/capability_registry/verify.py runs/X51-heldout-001/dev_receipts.jsonl runs/X51-heldout-001/test_receipts.jsonl.gz.b64 /tmp/x52-replay/receipts.jsonl.gz.b64
python3 -m unittest discover -s benchmarks/capability_registry -v
```

Next: test a conservative uncertainty bound and audit allocation on independently sourced domains; versioned durable capability entries with actual evaluator estimates and delayed feedback. Treat trust as scoped proposal eligibility, never as a substitute for independent evidence or authorization.
