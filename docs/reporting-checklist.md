# Reporting checklist

Use this checklist before recording a completed run. Missing items stay missing; do not fill them with estimates presented as measurements.

## Before the run

- [ ] Experiment ID, question IDs, hypothesis, baseline, primary metric and success threshold are frozen in `data/preregistrations.jsonl`.
- [ ] Development, calibration and held-out splits are named. Held-out labels are unused for fitting or threshold choice.
- [ ] Dataset, model and code revisions or SHA-256 digests are pinned.
- [ ] Resource budget is declared: time, attempts, memory, cash, human review. Wall power stays unknown unless X01 is reopened.
- [ ] Independent acceptance is specified, including deliberate invalid candidates.

## During the run

- [ ] Commands, environment, seeds and repetitions are recorded.
- [ ] Failures, timeouts, retries and abstentions are kept.
- [ ] Tuning cost is separated from evaluation cost.
- [ ] No threshold, prompt or exclusion is changed after seeing held-out outcomes.

## After the run

- [ ] `data/runs.jsonl` links the experiment, report path, hashes, metrics, uncertainty and verdict.
- [ ] Quality and cost are reported together. A cheaper method that loses quality is not a win unless the preregistered rule says so.
- [ ] Energy is `null` unless measured at the declared boundary. Chip telemetry, TDP and token counts are not wall joules.
- [ ] Evidence grade is generated, not hand-assigned to look stronger.
- [ ] Negative, partial and failed outcomes remain in the ledger.
- [ ] Findings, frontier and site artifacts are rebuilt from the ledgers.

## What this checklist does not do

A completed checklist is not independent scientific review, not a 20 W demonstration, and not authorization to deploy a model.
