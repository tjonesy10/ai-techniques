# PocketFlow: a minimal graph scheduler, not a trusted execution boundary

Source inspection on 2027-01-01. No upstream code executed, dependency installed, model called, or benchmark reproduced.

## Pinned sources

- Python: [repository revision](https://github.com/The-Pocket/PocketFlow/tree/f74d023f93607b8c3268133339a5e532a949898c), [core module](https://github.com/The-Pocket/PocketFlow/blob/f74d023f93607b8c3268133339a5e532a949898c/pocketflow/__init__.py), [MIT license](https://github.com/The-Pocket/PocketFlow/blob/f74d023f93607b8c3268133339a5e532a949898c/LICENSE). GitHub reports 100 lines, 88 LOC, 5.09 KB for the core module; only standard library imports observed.
- Rust: [repository revision](https://github.com/The-Pocket/PocketFlow-Rust/tree/c95ce5f7625b30cf2c61f64cd4eac8ec7898b9e2), [flow](https://github.com/The-Pocket/PocketFlow-Rust/blob/c95ce5f7625b30cf2c61f64cd4eac8ec7898b9e2/src/flow.rs), [node](https://github.com/The-Pocket/PocketFlow-Rust/blob/c95ce5f7625b30cf2c61f64cd4eac8ec7898b9e2/src/node.rs), [context](https://github.com/The-Pocket/PocketFlow-Rust/blob/c95ce5f7625b30cf2c61f64cd4eac8ec7898b9e2/src/context.rs), [manifest](https://github.com/The-Pocket/PocketFlow-Rust/blob/c95ce5f7625b30cf2c61f64cd4eac8ec7898b9e2/Cargo.toml). Manifest declares MIT, edition 2024, package 0.1.0; async/runtime and serialization dependencies, default optional OpenAI feature. Rust core is not the same dependency-free implementation.

## Code-level comparison

| Concern | Python core | Rust core |
|---|---|---|
| Execution | Preparation, work and post-processing; graph edge chosen from reported action | Async trait methods, typed state mapped to a string edge condition |
| Missing edge | Stops with a warning when successors exist | Tries default edge and otherwise stops; returns stored result or null |
| Retry | Retries execution on exceptions, not independently settled effects | No generic retry/reconciliation in inspected flow |
| Shared memory | Mutable shared object; shallow node copies; async gather shares object | Owned JSON-value context per run; mutable context in preparation and post-processing |
| Graph validation | Duplicate action overwrites with warning | Node names overwritten by map insertion, edges appended and first condition match used |
| Termination | Unbounded graph traversal unless node/application supplies limit | Unbounded traversal unless application supplies limit |
| Durable policy | No persistence, permissions, generation fencing or exactly-once receipt in core | No such mechanism in inspected core |

This does not mean applications built on PocketFlow cannot add these controls. The framework is deliberately a small composition layer. Source inspection suggests three particularly useful negative controls: unmatched action routed to implicit/default termination, a second attempt after a committed effect returns an error, and a graph cycle with no progress. Rust introduces type-level structure, but routing through strings plus arbitrary JSON and arbitrary node functions is not a proof of authorization, progress, or completeness. No upstream implementation failure has been experimentally demonstrated here.

## Relevance to the verified compound runtime

Keep the author-facing abstraction small: typed node input, pure or effect-proposing computation, typed outcome. Let the author define the graph, but have a deterministic executor own state transitions, budget reservations, permitted effects, durable receipts, and final acceptance. Unknown/ambiguous edge or missing terminal obligation must produce an explicit hold, not an apparently successful result. Do not infer that a completed node means a real effect occurred; reconcile at the endpoint. Cycles are useful only with bounded progress or an explicit suspended state.

The existing [X645 source revalidation](../../runs/X645-dev-001/README.md) is a good concrete workload, rather than another generic graph demo. After the atomic revision fence, compare direct implementation with equivalent minimal graph composition. Same exact claim, authority, completion obligations and crash/replay cases for both arms; test duplicated/conflicting edges, unmatched routes, stale evidence, ambiguous alias insertion, bounded cycles, and restart after lost acknowledgment. Track accepted correct outcomes, incorrect releases, holds, trace cost, wall/CPU time, code size and dependency burden. A minimal graph is worth adopting only if it reduces implementation and reasoning burden at equal independent correctness, not because a graph framework is fashionable. A small deterministic state machine remains the strongest baseline. No dependency adoption or implementation claim yet.
