# X325: Delayed publication on actual later mock world states

[Preregistered protocol](../../docs/bfcl-delayed-read-publication-protocol.md). 121 actual retained public-source read-observation trajectories, with 1/2/3 intervening source calls (59/39/23 cases). Unchanged X324 scoped certificate transferred without retuning. Original historical record remains; only label current if valid at later state.

| Policy | Safe current | Stale current | Needlessly historical | Correct historical |
|---|---:|---:|---:|---:|
| blind | 71 | 50 | 0 | 0 |
| event_revision | 0 | 0 | 71 | 50 |
| full_state | 48 | 0 | 23 | 50 |
| scoped | 71 | 0 | 0 | 50 |

All six gates passed. Scoped rule preserved all 71 valid delayed observations while blocking all 50 invalid ones; full snapshot held 23 valid observations, strict event revision held all 71. Blind publication produced 50 stale labels. Scoped cumulative CPU for before/after projection was 0.002136s vs full-state 0.003728s; independent rerun 0.002267s vs 0.004045s. These tiny durations exclude source replay and verification, not end-to-end agent cost.

New evidence is relative to X324: later states come from public source action sequences rather than artificial perturbations. Still oracle trajectories, in-memory simulated state only; no actual user messages, external actions, or concurrent release. A real agent board must recheck at publication atomically and preserve observation provenance, and live current views must revalidate after later changes.

Audit independently reconstructed source tree/flat read results, exact rows and 484 policy decisions; copied altered release flag rejected.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
