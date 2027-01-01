# X640 — actual workflow admission and durable generation

Pinned Rust 1.101.0 on standard CPU CI ran the real typed evaluator and effect gate through the same local SQLite transaction boundary. All 45 frozen materialized cases matched the independent oracle: 15 admissions, 15 generation reservations, three synthetic effects and three releases. Thirty nonadmitted cases produced no reservation or effect; three corrupt job-cap and three corrupt pending-attempt controls held. Three late revision changes and six exhausted attempts aborted. Approval and fake completion traces exercised their intended states; conflicts did not run the evaluator.

The initial CI failure is preserved alongside the structural-step and completion-budget fixture correction. Neither acceptance nor outcome counts changed. Corrected [CI run](https://github.com/tjonesy10/ai-techniques/actions/runs/53167069312) passed all three stages, including 1,152 prior Rust decisions and 30 X639 materialized regression cases; the local Python regression rows matched exactly.

This is bounded synthetic evidence, not general refinement or distributed authorization. The evaluator binary, provisioning and shared SQLite domain are trusted. No real tool action, performance comparison, cryptographic authentication or power claim. Next bind authenticated terminal evidence to exact generation and current read authority before retry or release.

See [protocol](../../docs/workflow-generation-admission.md), [fixture correction](fixture-correction.md) and [receipt](receipt.json).
