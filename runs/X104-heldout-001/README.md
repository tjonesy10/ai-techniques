# X104: Relational predictions using exact as-of SQL and TabICLv2

**Both preregistered adoption gates failed.** Richer driver-constructor interaction features did not improve the best identical model over one-hop history. The frozen tabular model's improvement over matched ExtraTrees on joint features was only 0.00057 AUC at 128 labeled examples (target +0.015). It was about 7.8× slower to fit and score. This is useful evidence for a cheap, temporally correct SQL representation first.

- Source: [RelBench rel-f1, pinned release](https://huggingface.co/datasets/stanford-star/relbench-v1/tree/74d89ccbd2bb52f9eb3e16345e1d0c0b7995e2ca/rel-f1), from Ergast (CC BY-NC-SA 3.0 per source catalog; RelBench transformations CDLA-Permissive-2.0). This is our authored corrected eligibility task, not an official benchmark leaderboard score. See [admission](../../docs/relational-data-admission.md).
- Hypothesis and gates frozen in [protocol](../../docs/relational-asof-experiment.md) and [preregistration](preregistration.json). Two structural source-contract issues stopped ingestion before scoring: zero-indexed keys, and qualifying day defined as race day minus one. See [pre-score amendment](pre-score-amendment.md); both failed setup costs are counted. No changes to split, label, features, model, score or gate.
- 9,815 source qualifying rows; 4,013 eligible driver-months (2,390 training, 1,623 future test pool); fixed 256 held-out rows, 3 nested support seeds of 128/256. Test prevalence 0.12891 (from static baseline AP); overlapping windows and repeated drivers limit independence. Exact source observation dates are publication conventions; not a live forecast. Foundation pretraining overlap unknown.

## Accuracy and cost

Mean AUC across three support seeds (same test rows); median fit + cold prediction seconds in parentheses. Historical is past-year top-three fraction or support prevalence for static.

| Representation | Historical | Logistic | ExtraTrees | HistGB | TabICLv2 |
|---|---:|---:|---:|---:|---:|
| 128 static | .50000 (.00004) | .60135 (.00386) | .60117 (.08699) | .54425 (.03753) | .60706 (.51785) |
| 128 one-hop | .82056 (<.00001) | .85397 (.00265) | .86373 (.09005) | .84574 (.03206) | .86647 (.59514) |
| 128 joint | .82056 (<.00001) | .85632 (.00265) | .86006 (.09549) | .82634 (.03939) | .86062 (.74123) |
| 256 static | .50000 (.00004) | .59863 (.00389) | .62801 (.09317) | .58903 (.04811) | .63360 (.59641) |
| 256 one-hop | .82056 (<.00001) | .86407 (.00303) | .88520 (.09923) | .86026 (.05478) | .89301 (.70751) |
| 256 joint | .82056 (<.00001) | .86022 (.00361) | .88257 (.11764) | .87034 (.05562) | .88921 (.76142) |

All averages, AP, Brier, accuracy, balanced accuracy, log loss, support bytes and timing are in [summary](summary.json); no row-level derived data distributed. At 256, one-hop ExtraTrees AP .63252 exceeded TabICLv2 AP .55633 despite lower AUC; select metric for deployment context, not just best AUC. At 128, one-hop logistic AUC .85397 with fit+cold .00265s (excluding shared feature extraction) is a compelling cheap baseline. No probability calibration or outcome guarantee.

- Joint gate: best joint TabICLv2 .86062 vs its unchanged one-hop .86647, delta −.00584, gate **failed**.
- TFM gate: joint .86062 vs ExtraTrees .86006; delta +.00057, gate **failed**. Resource subgate passes, candidate peak child 623,608 KiB, fit+cold .74123s.
- Shared source hash/checkpoint hash and SQL DB setup .5394s; all 4,013 SQL feature rows .1120s. Candidate 25.798s wall, audit 3.774s, repeat 25.236s, failed structural attempts 3.625s and 4.081s, total 62.514s; peak child 625,028 KiB on repeat. Data fetch latency is separate and not measured as inference. No energy, API price or USD inferred. Cost per accepted action not meaningful for unconstrained predictions.

## Verification

Independent Python raw traversal agreed on **4,013 row labels and 64,208 feature values**, exact as-of membership, every support/test selection, all 90 model contexts and 23,040 probability/metric checks. Seven deliberate corruptions rejected. Synthetic control confirmed same marginal top-three rates can hide different subject-constructor joint rates; adding a future observation changed only the intended label, not eligibility/history. Full unchanged rerun produced exactly identical gzip bytes and all probabilities. Receipt SHA256 is in the summary; raw data and receipts remain local, not in Git. Audit verifies source, model receipt metrics and repeat, not independent neural inference. No publication claim on the official RelBench tasks; no native relational foundation model run.

## Reproduce

Use the pinned [X103 model and runtime](../X103-heldout-001/README.md), plus pyarrow to read four small parquet tables. Data usage is research-only under original terms; download locally using this run's [asset manifest](assets.json) and `fetch_assets.py`. Use same repo and source versions, single local CPU thread, no download at inference. From the repository root, set `PYTHONPATH` to the verified TabICL source directory plus repository root. Define `MODEL` as directory containing the pinned TabICLv2 checkpoint, `DATA` as local fetched parquet directory, `OUT` as a private local directory (outside Git), `PY` as Python with pinned dependencies. 
```sh
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
"$PY" -m tools.relational_asof --assets "$DATA" --modelroot "$MODEL" --manifest runs/X104-heldout-001/assets.json --out "$OUT/receipt.gz" --timing "$OUT/timing.json"
"$PY" -m tools.relational_asof_audit --assets "$DATA" --receipt "$OUT/receipt.gz" --out "$OUT/audit.json"
"$PY" -m tools.relational_asof --assets "$DATA" --modelroot "$MODEL" --manifest runs/X104-heldout-001/assets.json --out "$OUT/repeat.gz" --timing "$OUT/repeat-timing.json"
```
Compare compressed hashes; `tools.relational_asof_summary` aggregates using local receipt, timing and separate per-process measurements from this run (including two failed setup attempts).

## Next decision

Use typed, cutoff-verified history first; compare native relational learning on a different data source where interaction structure truly matters. A relational predictor is a source of probabilistic proposals, not an authority for deterministic current facts. Evaluate actions through exact rules, calibrated uncertainty and audited state. Continue X105 world-model robustness; no native RT-J CPU claim yet.
