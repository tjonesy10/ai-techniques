# X518: scoped messages do not beat simple polling at publication checkpoints

**Outcome: four of five frozen gates. No economic adoption.** [Frozen design](../../docs/scoped-swarm-event-protocol.md) at `03f9396ac1c94edfbe35ee8bd9d28c8b9c657706`. This is a deterministic, synthetic development replay motivated by the [Letta comparison](../../docs/software-factory-operating-model.md), not a replication or a real multi-agent productivity result.

24 independent seed histories with 24 workers each, six update ticks and three checkpoints. The routing graph omits six cross-group dependencies; notifications include lost, duplicate, stale and forged notices. Each task receives identical initial snapshots and uses the same final current-source and permission verifier, with one allowed correction. No model calls, tool side effects, real network or human review. Independent gold computes every receipt directly from authoritative per-tick state.

| Policy | Small bytes | Large bytes | Small stale retries | Large stale retries | Small CPU (s) | Large CPU (s) |
|---|---:|---:|---:|---:|---:|---:|
| Open board | 538,212 | 7,026,948 | 148 | 151 | .04890 | .07593 |
| Central batched relay | 87,179 | 1,178,971 | 182 | 190 | .01754 | .02618 |
| Scoped immediate | 118,523 | 1,460,717 | 182 | 190 | .01948 | .03142 |
| Scoped workflow + delta preflight | 143,118 | 1,340,052 | 0 | 0 | .02260 | .03058 |
| Full checkpoint polling | 100,224 | 1,243,008 | 0 | 0 | .01687 | .02488 |

First replay shown; [result.json](result.json) contains both orientations and full counts. Each arm accepts 792 eligible receipts in each stratum per replay, 15,840 accepted across all arms and repetitions, with zero erroneous or revoked releases. All 1,440 revoked attempts held; 63,360 changed receipt-field controls rejected. Exact accepted maps equal independent gold, and non-timing per-case counts repeat. No unobservable skipped work credited. Routing alone creates 182/190 stale retries per stratum, at least 162/176 attributable to omitted routing keys or the current lost notification. Board retries too: lost notifications mean even universal distribution is not authoritative.

Workflow removes all stale retries and reduces serialized board bytes by 73.4%/80.9% (small/large). Yet it sends 42.8%/7.8% MORE bytes than full polling; CPU 34.0%/22.9% higher first run and 34.2%/22.5% higher reversed run. It fetches fewer rows (809/811 vs 2,304 in each stratum) but the messages and reconciliation cost more. Coordinator relay is byte-cheapest, but requires corrections and misses dependencies, and the workers act only at checkpoints. All four correctness/routing gates pass; gate five fails both strata. Retain simple polling for checkpoint-only work.

## Interpretation and next action

A message board is not a source of truth. Separate communication from final authorization and current evidence. A change alert can accelerate work before the next checkpoint, but no such earlier-decision workload was tested; coordinating workers may be valuable in that regime. The next contrast should add **delta-only polling** (without notices), plus a task whose early action can actually unblock another worker. Measure missed/late useful decisions and actual critical-path time against polling at equal correctness and budget; avoid counting notification delivery as productive progress. In this fixture both small and large data are opaque ASCII payloads; no real source acquisition latency or actual model-token cost. Authority validation uses exact local tuple equality, stronger than message digest alone but assumes access to trusted local source state; a real remote validator has additional transport costs. The delta request includes revisions; local implementation compares full rows, not a distributed proof. Source fetch counts exclude local authority lookup (separate counter). No confidentiality or adversarial cryptographic guarantees. No wall-power measurement.

Reproduce: `python -m tools.x518_swarm_events runs/X518-dev-001/result.json`. Run outside a shared working tree if retaining the published timing result; measured timings will vary. Exact fixture and count identities should not.

Validation: all corpus, preregistration, resource, derived-artifact and Markdown-link checks passed; full pinned regression: 556 tests, 555 passed, one skipped.
