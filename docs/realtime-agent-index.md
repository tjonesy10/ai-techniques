# Realtime agent interfaces: Skydive Index

Reviewed December 28, 2026 UTC from the maintainer-supplied [Skydive Index](https://realtimeagents.org/skydive-index/), its [catalog source, HEAD resolved](https://github.com/RealtimeAgents/awesome-skydive-agents/tree/6a3e74cd37ce4f64f6e87d19cfc4b60d7205d8d0) (CC0-1.0 list, not a license grant for every project), [Realtime-Bench 1.5](https://realtimeagents.org/leaderboard/?version=1.5) and [BUA Dive README](https://github.com/AliSharjeell/BUADive) (HEAD resolved to fca26c6c54c5edee82b6a425a6e28b1ae357288e). No binaries installed or external accounts connected; third-party code/license verification is pending.

The December 27 benchmark display reports the following results:

| Agent | Pass@1 | Pass^3 | Time per step |
|---|---:|---:|---:|
| Skydive | 46.7% | 33.3% | 2.16 s |
| Open Skydive | 15.6% | 6.7% | 2.13 s |
| Freefall | 11.1% | 6.7% | 2.12 s |

These are publisher-reported values, not reproduced results. Public tasks include simulated games and deadline-sensitive workflows; exact repetitions, hardware/model configuration and cost boundaries were not verified. Do not equate popularity with capability or similar step latency with equal success. This secondary multimodal track does not replace text/code experiments.

## Design implications for a verified text-first agent runtime

BUA Dive's source README describes a Rust dispatcher, compact structured UI observations, local state-change waits, persistent provider adapters, steering during a run, a session-local interrupt stack and background context compaction. It reports earlier UI extraction of 37–70 ms on a Windows development machine, but the live model tasks in the same table took seconds to tens of seconds. The README claims a compaction experiment with overlapping main turns; this is not independent evidence of reliable retention or safe cancellation.

Test the transferable ideas with synthetic text and typed tool events first: asynchronous observations, revision-stamped queued actions, interrupt/replan instead of stale execution, exact return to suspended context, no dispatch after cancellation, permission rechecks at decisive boundaries, bounded waits, and accepted results per elapsed second. Compare an ordinary sequential event loop with a reactive controller and a local deterministic observation monitor. Use only benign synthetic tasks, no desktop access, credentials, live transactions or sensitive control systems. A fast provider adapter should not become the authority for tool effects. Typed observations and exact event receipts remain authoritative even when a model conversation compacts.

Use the [runtime spec](verified-compound-ai-spec.md) and [workspace/context coherence](workspace-context-coherence.md) to define the enforcement layer; the catalog is a discovery source, not a replacement for validating each implementation. Realtime model and visual perception can be optional adapters later.
