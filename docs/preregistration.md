# Preregistration

This lab borrows a lightweight clinical-trial pattern: freeze the hypothesis, primary metric, baseline, held-out split and success threshold **before** observing the result. A plan written after the numbers are known is not a preregistration.

Records live in [`data/preregistrations.jsonl`](../data/preregistrations.jsonl). Validate with:

```sh
python3 tools/validate_prereg.py
```

## Required fields

| Field | Meaning |
|---|---|
| `id` | Stable ID, `PRE-<experiment>` |
| `experiment_id` | Linked experiment |
| `registered_at` | UTC timestamp of the freeze |
| `registration_kind` | `contemporaneous` or `retrospective` |
| `hypothesis` | What would change a decision |
| `primary_metric` | One primary metric, with direction |
| `baseline` | Named comparator |
| `heldout_split` | Development, public held-out, or synthetic fixture |
| `success_threshold` | Numeric or explicit pass rule frozen in advance |
| `analysis_plan` | How the metric is computed and what is excluded |
| `protocol_path` | Protocol document |
| `frozen_hash` | SHA-256 of the canonical preregistration payload |

`contemporaneous` means the freeze happened before the linked run started. `retrospective` means the original experiment froze a protocol in git, but this ledger row was written later from that freeze. Retrospective rows document history; they are not a substitute for a new contemporaneous freeze.

## Rules

1. New experiments after X82 must have a contemporaneous preregistration before any held-out or efficiency measurement. X78 and X79 were frozen contemporaneously in this lab even though their IDs are earlier.
   **One migration exception:** X88 was frozen in git before the parallel structured-ledger change landed. Its retrospective row records the original protocol, implementation freeze, and result commit, with exact protocol hash and actual later ledger-entry time. The validator recognizes only that pinned historical freeze; no blanket exception for subsequent experiments. Exact execution timestamps were not recorded, so the run records commit-time bounds rather than invented timestamps.
2. Results must not predate their preregistration. The validator flags a run whose `started_at` is earlier than `registered_at` for a contemporaneous row.
3. Success thresholds must not change after results. If a later run uses a different threshold, the run must record an explicit deviation and the finding cannot be graded above C.
4. Held-out labels stay unused for model or threshold selection.
5. Negative and null results stay in the ledger.

## Evidence grades

| Grade | Meaning |
|---|---|
| A | Recorded independent outcome check on held-out data, a linked successful replication, and a structured numeric interval or at least three distinct seeds in the original or linked audit |
| B | Held-out, independently recounted, single split |
| C | Development run with independent verification |
| D | Single development run or weak verification |
| F | Failed replication |

Grades are generated from ledger fields by `tools/evidence.py`. They summarize recorded process, not a claim of general capability. Same-data deterministic replay is valuable reproducibility evidence but does not itself justify grade A. For new runs, set `verification_status` to `independent_outcome_check` only after reviewing actual independent outcome receipts, or explicitly `not_verified`/`partial`; legacy free-text interpretations are provisional. Provide numeric `confidence_interval` (`low`, `high`, `level` in (0,1), `metric`) rather than a prose mention. Duplicate seed IDs do not count as repetition. A documented post-test threshold deviation caps grade at C.

See also the [reporting checklist](reporting-checklist.md) and [experiment protocol](experiment-protocol.md).
