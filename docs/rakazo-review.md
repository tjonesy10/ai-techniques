# Rakazo: self-hosted personal assistant comparison

Reviewed 2026-12-28; [Apache-2.0 repository pinned at 79fdc3b](https://github.com/elie222/rakazo/tree/79fdc3b9a301afd4f54583875df49a3735bad18c). Primary documentation read, not installed, code-audited or benchmarked.

[Rakazo README](https://github.com/elie222/rakazo/blob/79fdc3b9a301afd4f54583875df49a3735bad18c/README.md) describes a user-facing assistant with independently configured bots, scheduled/event-triggered work, a shared chat surface, selectable models, persistent memory and attached computers. It spans web, desktop and phone clients. Its documented stack uses TypeScript, React, Hono/oRPC, PostgreSQL/Prisma, Graphile Worker and several sandbox/connector providers. It is a strong feature/operating-model comparator to a software factory's human interface; not the same layer as an execution core or inference library.

## Trust boundaries worth comparing

- [Approvals](https://github.com/elie222/rakazo/blob/79fdc3b9a301afd4f54583875df49a3735bad18c/docs/approvals.md) describes hierarchical allow/block/ask policy, an optional model reviewer, separate unattended policy, expiring approvals, and special edge cases for saved rules and spending. Argument-bearing connector reads can disclose data, so they also face approval. A stale approval or a model review is not a formal authorization guarantee.
- [Sandbox options](https://github.com/elie222/rakazo/blob/79fdc3b9a301afd4f54583875df49a3735bad18c/docs/self-host-sandbox-providers.md) include local and managed environments; isolation depends on actual provider/configuration. Self-hosting service state does not mean model inference or connected services remain local.
- [Security policy](https://github.com/elie222/rakazo/blob/79fdc3b9a301afd4f54583875df49a3735bad18c/SECURITY.md) explicitly documents remaining public-network egress, redirection, embedded external instructions and model-review gaps. It also describes dependency/image scans, which are not proof of application security. These are documented boundaries, not findings of a new security audit.

## Lab decision

Keep Rakazo as a practical product reference or future optional host/adapter; do not reproduce its entire feature surface. The differentiator for [verified compound AI](verified-compound-ai-spec.md) is independently enforced typed request/receipt authority, durable restart/reconciliation semantics, checked semantic contracts, and measurable accepted outcomes at bounded cost. The core can later be embedded in multiple assistant frameworks. OpenFactory is a complementary project-workflow baseline, not an alternative to a personal assistant.

Before any integration, use isolated mock connectors without personal information, compare app-level review with exact capability checks on identical benign synthetic tasks and deliberate stale/wrong-scope operations, verify that every outbound-capable path enters the same policy boundary, test restart and revocation, count unauthorized attempts and effects separately, and measure confirmation burden. No claim of security or readiness for real account access; no new service, installation or credentials are needed for this review.
