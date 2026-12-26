# X168 — concurrent verified research-worker groups

**All registered correctness/recovery gates passed.** Actual separate OS processes perform controlled text-query proposals and source-aware publication on one durable SQLite research board. Four-proposer/four-reviewer and one-proposer/one-reviewer policies process exactly the same 144 actual-ledger controlled questions, simulated source revision, and deliberate process exits. Proposer and reviewer role groups overlap in recovery. There are no LLM calls, external effects or simulated model agents.

Each of four runs (two policies and fresh repeats) produced:

- 144/144 correct terminal outcomes: 64 current checked publications, 40 ambiguous-reference holds, eight unknown-reference holds, 16 incomparable holds, 16 unsupported operations held.
- 34 stale prepared answers rejected and requeued after source changes.
- 179 proposer claims, 179 reviewer claims and 716 ownership transition events. Exactly one proposer and one reviewer killed at their specified local boundaries, then reclaimed after observed process exit. Reviewer publication survived the crash-before-stage-acknowledgement and retry was idempotent.
- No stale numeric publication, duplicate committed publication or stranded owner. Final semantic receipts identical across all executions despite different event ordering.

| Worker width (each role) | First wall s | Repeat wall s | Processes launched incl replacements | First DB+WAL/SHM bytes | Repeat bytes |
|---|---:|---:|---:|---:|---:|
| 1 | 2.211 | 2.414 | 5 | 843,776 | 843,776 |
| 4 | 2.385 | 2.198 | 14 | 839,680 | 843,776 |

Parent peak RSS ~18 MiB, max reaped child RSS ~16 MiB; not simultaneous aggregate memory. Parallel was slower first, faster on repeat; no reliable speedup on this small tightly serialized workload. The result is **persistent coordination correctness, not parallel efficiency**. A single shared SQL transaction boundary dominates cheap query work; more workers are not intrinsically better.

Independent audit reconstructs the source revisions, all 576 semantic terminal outcomes, 256 current receipts and 2,864 ownership transitions, and verifies 8 real process exits over the four replays. Six deliberate event/receipt corruptions rejected. All source edits are explicitly simulated, not changes to real ledger. Shared source changes occur at a controlled barrier before review; arbitrary simultaneous source-writer contention is not tested. No multimodal work, model inference, distributed exactly-once guarantee, dollar or power claim.

## Reproduce

```sh
python tools/x168_run.py --make-plan
python tools/x168_run.py --width 1
python tools/x168_run.py --width 4
python tools/x168_run.py --width 1 --repeat
python tools/x168_run.py --width 4 --repeat
python tools/x168_audit.py
python -m unittest discover -s tests -q
```

[Registered protocol](../../docs/concurrent-research-worker-groups-protocol.md), [source manifest](source-manifest.json), [audit](audit.json), [reusable queue](../../tools/research_worker_queue.py). Next use distinct real request families and independently authored formulations, add actual source-writer interleavings and per-task budget/priority before testing costly proposal engines.
