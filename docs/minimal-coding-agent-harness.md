# Minimal coding agents as an experimental baseline

Geoffrey Huntley's [free workshop](https://ghuntley.com/agent/) (August 24, 2025; user-supplied foundational source, not a recent empirical paper). [Companion Go code](https://github.com/ghuntley/how-to-build-a-coding-agent/tree/fa3dd49fdddf45e92b35c66746e6bb6aac6ac27e), pinned and inspected December 27, 2026. No code executed, no API calls made. No license file was found in the inspected tree; do not copy or redistribute its implementation without establishing permission.

## Mechanism

The educational baseline is a model with a tool registry and a message loop. It receives requests, submits conversation and tool schemas to a model, dispatches proposed tool calls, attaches results using call identifiers and repeats until the response contains no tool request. The workshop progressively demonstrates file inspection, directory discovery, shell invocation, text edits and lexical search. The author also describes treating a stronger planning/review model as a callable helper, and argues for limiting irrelevant context and tool descriptions.

Static inspection of the pinned Go source confirms the loop in `code_search_tool.go` (`Run`, `runInference`), direct file reads and subprocess dispatch, and error-bearing tool results. Note that this file registers read, list, shell and search, not edit; `edit_tool.go` separately registers an edit tool with unique-string replacement. Do not assume all five are registered together simply because the README describes a progression. The examples are demonstrations, not matched comparative evaluations.

## From educational loop to research harness

Use an independently implemented, model-neutral loop as the control arm. Preserve call/result identity; expose a small task-relevant tool set; cap total calls, time, output bytes and tokens. Restrict tools to isolated disposable fixtures and predefined operations, with no ambient secrets, network, unrestricted shell or unreviewed dependencies. Completion requires independent checks on resulting state, not merely a model ceasing to call tools.

Layer candidate enhancements separately:

| Layer | Addition | Main failure to test |
|---|---|---|
| Context | Scoped history, retrieval and on-demand tool discovery | Lost dependencies, unnecessary tool-schema tokens |
| Decision | Escalate ambiguous or stalled work to a stronger model | Excess calls, correlated wrong advice, unauthorized actions |
| State | Typed task, revision-bound patches and durable receipts | Double execution, stale edits, lost progress |
| Verification | Independent acceptance oracle and negative cases | Partial tests mistaken for a completed task |
| Coordination | Shared task contracts, leases and peer discovery | Duplicate work, stale advice, interference |

The original examples rely on direct process/file access and do not supply an application-level bounded retry policy, durable state or independent release gate. A per-response token cap is not a total budget. These omissions are tolerable in a supervised teaching exercise, not evidence of a safe unattended worker.

## Evaluation proposal (not yet run)

Extend the [swarm engineering experiment plan](swarm-engineering-review.md) with a single-agent minimal-control arm. Freeze benign local repository repair tasks and hidden acceptance tests. Compare narrow typed tools versus generic capabilities with identical accessible operations and model budget; then add selective helper-model escalation, independently verified state, and finally multi-agent routing. Use Dory2.0-4B and Inkling 2 Mini if available, plus a no-model deterministic baseline. Hold task access and permissions fixed, never expose unrestricted shell commands to the model. Include misleading success text, ambiguous edits, stale revisions, tool errors, interruption and irrelevant tool descriptions. Report accepted completions per CPU-second, total calls/tokens/bytes, wrong or duplicate effects, peak memory, recovery, and human review. Count failed attempts. No paid API, wall power, or external effect is required for the first pilot.

A small loop is a useful baseline, not proof that a particular model or coordination topology wins.

See [LangChain ecosystem controls](langchain-ecosystem-controls.md) for pinned reusable alternatives and staged comparisons against this baseline.

For a concrete database-specialized same-backbone comparison and an independently checked follow-up design, see [DBCooker](research-scans/2027-01-01-dbcooker.md).
