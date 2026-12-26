# X295: aborted before held-out scoring

Frozen commit `0a513d84fdc83ca859781dc52d2054a3d2bbe5cb`. [Protocol](../../docs/sgd-long-horizon-state.md).

Frozen eligibility required one service per dialogue. All 384 raw test dialogues across 013–015 contain two services; zero eligible dialogues/after-states. Implementation returned empty totals; audit then raised KeyError when attempting a gate on empty totals. No score, gate or model inference. Preserve empty report; successor must preflight source structure before fitting and require nonzero cases. Re-register on an unused source with eligible single-service streams, or explicitly separate per-service state sequences and scope (new experiment, not a silent change).

No paid compute, external effects or power.
