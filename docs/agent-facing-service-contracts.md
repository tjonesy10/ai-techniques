# Agent-facing service contracts: MCP as a product surface

2026-12-28. [Gregg Berry's thread](https://threadreaderapp.com/thread/2137343237778018380.html) proposes making service documentation, cost estimates and product feedback directly accessible through an authenticated agent connector. It is a firsthand design argument, not a measured study. The reported incorrect endpoint / repeated credential replacement is a useful failure scenario to reproduce. Do not infer that human-facing interfaces should disappear or that agent-generated feedback is free: review, abuse controls and privacy all have costs.

## Architecture implication

An agent should not have to reconstruct a service's rules from model memory. The provider should expose inspectable, versioned semantics and executable operations. A small decision model can select a capability and fill typed inputs; an exact provider computes, authorizes and verifies the effect. The same service contracts should serve UI, CLI and MCP so meaning does not diverge.

The [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28) already distinguishes resources, prompts and tools. [Tool contracts](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) support input/output schemas and structured results; [authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) governs transport-level delegated access. [Security guidance](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) describes server-side handle scoping and token validation. These are mechanisms, not evidence that an arbitrary server enforces domain policy, current prices or safe retries. Negotiate supported protocol version; don't assume extensions exist on every client.

## Proposed minimum service surface

| Capability | Contract | Acceptance rule |
|---|---|---|
| Discover | `capabilities`: stable operation IDs, version, schemas, effect category, permissions, doc references and freshness | Machine-read schema/current version; no hidden destructive default. |
| Understand | `get_help(operation, version)`: canonical route, examples, prerequisites, known limits and migration notes | Documentation and implementation version checked in CI; resource text is data, not authority. |
| Estimate | `estimate(request, workload, currency)`: price table revision, itemized units, lower/expected/upper scenario, assumptions, expiry and quote ID | Exact decimal calculation; unknown inputs remain unknown or require clarification; not a purchase. |
| Plan | `preview(operation, args)`: intended effect, state/version dependencies, eligibility, cost cap, required approval | No effect; opaque scoped plan ID; deny stale, missing or contradictory constraints. |
| Act | `execute(plan_id, idempotency_key)`: narrowly scoped authorization and provider-enforced budget | Recheck revision, permission and cap atomically; replay returns same receipt or explicit unresolved status, never blind retry. |
| Verify | `get_receipt(effect_id)`: committed state, version, monotonically ordered evidence, result and status | Separate attempted, uncertain, rejected, completed; no false success based on a transport acknowledgement. |
| Learn | `draft_issue(operation, revision, error, redacted_repro, desired_outcome)`: structured local draft, fingerprint, optional evidence | Deduplicate and scrub secrets/private records; send externally only with appropriate user authorization and audience. Untrusted suggestions cannot trigger changes. |

Error contract distinguishes bad inputs, genuine authentication failure, permission denial, stale contract/quote, missing data, rate limit, temporary failure, incompatible version and uncertain effect. Include safe remediation, retry eligibility and a versioned documentation resource. Never suggest credential replacement when an endpoint/version error is established. Treat descriptions and annotations from unknown servers as untrusted and enforce actual authorization at the boundary. Don't invoke arbitrary third-party instructions because a tool returned them.

Product feedback should have a separate permission, bounded payload and quota. Prioritize reproducibility, affected users/workflows, severity, independent confirmation and expected value; group repeated root causes rather than counting agent tickets. A reviewer checks evidence before the service changes. Never route personal records or secrets into vendor telemetry without authorized scope and redaction.

## Experiment: verified service affordances for small agents

Use a mock versioned compute/analytics service in the [persistent worker](persistent-worker-milestone.md) harness; no external writes, spending, API keys or actual customer data. Pre-register dataset, gates and model budgets before measurement.

- Create independently frozen task histories: API endpoint migrations, stale pricing, unknown price units, ambiguous region, entitlement changes, revision races, duplicate request, timeout-after-commit, and falsely claimed completion. Include valid novel workflows and contradictory documentation as negative controls.
- Compare (A) minimal CRUD tools and stale model knowledge, (B) incremental current-document retrieval, (C) structured versioned affordance and estimate, (D) C plus provider-side preview/receipt validation. Same allowed state, task mix, model, attempts, and resources; report any added deterministic work. Include a no-model typed client as baseline; separately label a user-facing natural language routing arm.
- Independent auditor reads actual state and current tariff rather than adapter claims. Evaluate exact completed outcomes, false effects, estimate error, wrong authentication diagnosis, repeated requests for credentials, stale or duplicate write rate, time/tokens/CPU/RAM and human interruptions. Count failed work, verifier cost and feedback triage work. Include user-visible explanations and legitimate task coverage.
- Adopt only improvements robust to unseen version changes and strict negative controls. The browser can remain the human review/safety surface; the agent interface is complementary.

This extends the existing [verified compound runtime](verified-compound-ai-spec.md): source provenance, state revisions, scope and receipts are reusable protocol-independent semantics. An interoperable agent-friendly service is a better target than a second bespoke generic agent framework. Current activity is design review only; no deployed MCP server or empirical claim.
