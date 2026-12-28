# X418: typed proactive work discovery

[Protocol](../../docs/factory-signal-discovery.md), frozen remotely before scoring at d61c4516387d6fce673d703e0cfb6d22af3a6eb0. 32 scenarios, 96 arm histories. The separate outcome oracle checked exact task IDs, scope, revision, action and tick.

| Policy | Accepted of 96 needed | Attempts | Extra attempts | Questions |
|---|---:|---:|---:|---:|
| Filed tickets only | 32 | 32 | 0 | 0 |
| Every notification | 96 | 432 | 320 | 16 |
| Typed scoped discovery | 96 | 112 | 0 | 16 |

All registered criteria passed (six combined audit gates plus three candidate-checker mutants). Typed discovery continued every independent task during 16 clarification blockers, including 14 histories with unfiled independent work. No incorrect accepted task in any policy. All three audit mutations rejected; no irrelevant questions in either proactive arm because the common worker also validates question scope and revision. Naive did not ask more questions in this fixture. Typed attempts include 16 deferred-and-retried clarification tasks, and are 74.1% lower than naive. Same deterministic receipts and independent audit on repeat.

Timing: initial in-process generation/attempt processing and receipt write measured 0.00203s CPU, 0.00203s wall (audit and process startup excluded). The separate repeat records child CPU and elapsed wall including both subprocesses and audit in repeat.json; tiny synthetic workload is not an operational cost estimate. No human time, power, external effects or LLM measured.

Reproduce `python tools/x418_factory_discovery.py /tmp/x418.jsonl` and `python tools/x418_factory_discovery_audit.py /tmp/x418.jsonl`. This is a favorable typed closed-world benchmark authored with the policy, not an independent dataset. The oracle is separately implemented, not an independent human reviewer. Current state and revision ordering supplied, snapshots complete, no crash or cross-tick event arrival. Next: freeze a streaming multi-tick replay with lost notifications, same-revision contradictory evidence, task invalidation between claim and final acceptance, and unknown signal types; compare exact current-state reconciliation rather than assuming a complete latest-event batch.

Repository checks: 3,590 ledger records, 51 resources, preregistration, regenerated findings/frontier/site and internal links valid; `git diff --check` passed. Full unittest discovery initially had five import errors (missing onnxruntime/tokenizers in reset host); installing the repository's pinned versions into temporary dependency directory resolved all five. Retry: 377 tests run, 376 passed, one skipped. No repository dependency changes.
