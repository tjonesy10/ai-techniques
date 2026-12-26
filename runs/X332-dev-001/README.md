# X332: Frozen research run closure audit

[Frozen protocol](../../docs/frozen-run-closure-protocol.md). 20 selected actual historical runs, read-only artifact binding; no old experimental code executed.

| Check | Bound |
|---|---:|
| Frozen implementation | 20/20 |
| Current implementation | 20/20 |
| Historical and current preregistration | 19/20 |
| Receipt hashes | 20/20 |
| Complete 3-part closure | 19/20 |

All nine registered gates pass. Shape-only validation accepted all 60 one-nibble corruptions; actual digest comparisons rejected all 60, including 59 with a valid original binding. CPU 0.0444s in parent only, wall 0.1417s including Git subprocesses. Repeat audit reproduced all 20 bindings and 60 mutations; corrupt copied flag rejected.

**Actual discrepancy:** RUN-X313-retrospective-001, historical commit 19180ea061494c64a6eb16303cf4a270c1a360a8, preregistration kind was retrospective (payload hash 8ce7f9cf37402f0351603bea36b5a70fb2cb1cecd75568cbd6972cc7fae37bdb). Current ledger/file says contemporaneous (bc3d6b900812b0bd8ee5031c9938f2ded6c5bfcdf582863d474791e7313ccc2e). Diff of the historical/current JSON confirmed only kind and digest differ. The preregistration was frozen before the reference-parser replay but after the original X312 model readouts, so preserve the distinction between new inference and retrospective re-scoring. The current validator generally requires contemporaneous registrations for X83+; this creates an incentive to obscure an important category of legitimate retrospective work. Do not rewrite the X313 claim or X332 historical sample silently. Next: explicit append-only correction record binding both hashes and validated retrospective re-score provenance, with distinct promotion rules.

This is artifact binding, not cryptographic signature, complete dependency closure, replication, or verification of scientific conclusions. A shallow clone missing historical Git objects must fetch the cited revisions before evaluation.

[Report](report.json) · [Audit](audit.json) · [Per-run bindings](rows.jsonl)
