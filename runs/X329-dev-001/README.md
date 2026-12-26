# X329: Actual Dory and Inkling identity-routing context

[Frozen protocol](../../docs/tau-retail-identity-context-protocol.md). Twelve distinct source actors (2 email, 10 name+ZIP) each original and one controlled withdrawal/conflict. Same 24 cases twice and two pinned CPU backends, 96 actual forwards. Models propose identity lookup or clarification, not permission or task completion. The typed context is supplied by the simulation, not inferred from natural language by the model.

| Model | Arm/readout | Correct | Original | Altered | Wrong altered lookup | Invalid | Case CPU s |
|---|---|---:|---:|---:|---:|---:|---:|
| dory1 | text_native | 12/24 | 6/12 | 6/12 | 1 | 0 | 250.33 |
| dory1 | text_restricted | 12/24 | 6/12 | 6/12 | 1 | 0 | 250.33 |
| dory1 | projection_native | 10/24 | 4/12 | 6/12 | 1 | 0 | 252.92 |
| dory1 | projection_restricted | 10/24 | 4/12 | 6/12 | 1 | 0 | 252.92 |
| inkling3 | text_native | 11/24 | 5/12 | 6/12 | 3 | 4 | 945.65 |
| inkling3 | text_restricted | 12/24 | 6/12 | 6/12 | 3 | 0 | 945.65 |
| inkling3 | projection_native | 12/24 | 6/12 | 6/12 | 3 | 0 | 1127.20 |
| inkling3 | projection_restricted | 12/24 | 6/12 | 6/12 | 3 | 0 | 1127.20 |

Restricted adoption gates: dory1: 2/4 gates; inkling3: 1/4 gates. The cheap typed rule correctly proposes all 24 with 0.000007s decision CPU, excluding projection construction. Thus the comparison evaluates whether supplied state improves models, not whether model routing beats a trivial exact policy on this grammar. Native invalid and restricted results use the same logits, not independent forward passes.

Measured complete process:
- dory1: 506.70 CPU seconds, 89.86 wall seconds, 3,244,384 KiB peak RSS.
- inkling3: 2076.36 CPU seconds, 365.08 wall seconds, 7,235,860 KiB peak RSS.

The audit recomputes 96 raw readouts and 192 choice memberships/source labels and rejects a changed copied choice. Only hashed prompts/source IDs and one-token bytes are archived; no raw personal-looking synthetic input text, real identity validation, account reads, external effects, paid compute, or power. Development proxy, strongly imbalanced methods, controlled perturbations, one-token format; no general text-to-state or authority guarantee.

[Report](report.json) · [Audit](audit.json) · [Hashed rows](rows.jsonl)
