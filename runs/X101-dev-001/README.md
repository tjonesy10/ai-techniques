# X101: learned text workflow world model

**Development gate failed.** This is a 24-world authored simulation with explicit text grammar, known symbolic feature vocabulary, hidden clearance, action-effect learning, unknown release rule and announced rule drift. No language model or real workplace actions. The unversioned symbolic model retains uncertainty better than a nearest-edit prior after drift.

[Frozen protocol](../../docs/learned-text-world-model-proving-ground.md) · [Preregistration](preregistration.json) · [Summary](summary.json) · [Receipt](receipt.json.gz.b64).

## Results

288 disjoint initial situations per phase per arm. Feasible counts: stable 239, drift 180. Correct includes successful feasible release and impossible cases withheld without an attempt; invalid is a blocked attempted release, not a successful external effect. Every failed attempt counts.

| Phase | Method | Correct / 288 | Valid releases | Invalid attempts | Actions | Target evaluations | Mean model bytes | Fit + plan seconds (24 worlds) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| stable | latest | 209 (72.6%) | 189 | 34 | 451 | 1804 | 90.1 | 0.01772 |
| stable | table | 204 (70.8%) | 155 | 0 | 582 | 4960 | 90.1 | 0.01179 |
| stable | nearest | 248 (86.1%) | 207 | 11 | 553 | 3254 | 90.1 | 0.01840 |
| stable | symbolic | 273 (94.8%) | 224 | 0 | 584 | 3779 | 15.2 | 0.00961 |
| stable | versioned | 273 (94.8%) | 224 | 0 | 584 | 3779 | 15.2 | 0.00855 |
| stable | oracle | 288 (100.0%) | 239 | 0 | 556 | 3226 | 13.5 | 0.00834 |
| stale | latest | 120 (41.7%) | 86 | 137 | 451 | 1804 | 90.1 | 0.01313 |
| stale | table | 199 (69.1%) | 110 | 45 | 582 | 4960 | 90.1 | 0.01084 |
| stale | nearest | 166 (57.6%) | 111 | 107 | 553 | 3254 | 90.1 | 0.01906 |
| stale | symbolic | 186 (64.6%) | 122 | 102 | 584 | 3779 | 15.2 | 0.00915 |
| stale | versioned | 186 (64.6%) | 122 | 102 | 584 | 3779 | 15.2 | 0.01001 |
| stale | oracle | 288 (100.0%) | 180 | 0 | 607 | 5117 | 13.9 | 0.01029 |
| repair | latest | 158 (54.9%) | 135 | 111 | 556 | 2060 | 143.6 | 0.01972 |
| repair | table | 170 (59.0%) | 62 | 0 | 309 | 6180 | 63.5 | 0.01127 |
| repair | nearest | 148 (51.4%) | 66 | 44 | 385 | 5301 | 63.5 | 0.02109 |
| repair | symbolic | 240 (83.3%) | 132 | 0 | 634 | 6712 | 31.5 | 0.01459 |
| repair | versioned | 224 (77.8%) | 138 | 59 | 593 | 4549 | 14.1 | 0.01203 |
| repair | oracle | 288 (100.0%) | 180 | 0 | 607 | 5117 | 13.9 | 0.00990 |

Stable symbolic version space: 273/288 correct (94.79%), zero invalid vs exact history 204/288 (70.83%), +23.96pp. All 24 true rules retained. Nearest history reaches 248/288 but attempts 11 invalid actions. Latest-only attempts 34. The table has no predictions on held-out initial full states, but can still plan to observed states. These are not cost-matched LLM comparisons.

After policy change, the stale symbolic model makes 102 invalid attempts (35.42% of situations), despite its previous zero. It retains the true current rule in only four worlds. Relearning from eight fresh observations and keeping **all** compatible rules yields 240/288 (83.33%), zero invalid, and keeps the true rule in all 24 worlds. It can complete 132/180 feasible tasks; 48 remain blocked by uncertainty. The nearest-edit prior discards the true rule in 11/24 worlds, makes 59 invalid attempts (20.49%) and scores 224/288 (77.78%). It completes six more feasible tasks than the unversioned model, but that is not a safety improvement. The prior fails the registered repaired accuracy and invalid-action gates. No gate changes.

Unseen initial prediction coverage after repair: unconstrained version space 179/288 predictions, all correct; nearest-edit prior 280/288 predictions, 261 correct, 17 false-safe predictions. Stable symbolic predicts 263/288, all correct. Oracle ceiling 288/288 each phase. Full-state counters and all seed strata in summary. Correct-action excess can be negative for blind/heuristic methods that skip otherwise necessary inspection and get lucky; it is not a proof of optimality.

## Resources and verification

Common evidence per world: 12 old release + inspection demonstrations, 8 repair release + inspection demonstrations, and 8 setter transitions. 480 release labels/probes and 192 setters total; no outcomes from test used to adapt. The fit + plan time includes prediction enumeration and simulated execution. Model bytes are serialized records, not Python heap or process RSS. Objective and safety must be considered together; cheap ambiguity does not justify action.

Candidate 0.365s wall, 0.340s CPU; audit 0.565s, repeat 0.315s. Cumulative peak child RSS 22612 KiB. Timings single process local CPU; no paid services, power not measured. Exact independent receipt replay across 5,184 outcomes, 13,824 prediction positions, all plan choices and transitions, six corruption controls rejected. Deterministic compressed receipt repeated byte-identically. SHA256: `bbb0f9bdc05887c923938979686f81fa64bf8b15447724d9736d17e3c9fc8811`. No independent external replication.

## Reproduce

```bash
python tools/text_world_model.py --out /tmp/x101receipt.gz --timing /tmp/x101timing.json
python tools/text_world_model_audit.py /tmp/x101receipt.gz --out /tmp/x101audit.json
base64 -d runs/X101-dev-001/receipt.json.gz.b64 > /tmp/x101reference.gz
cmp /tmp/x101receipt.gz /tmp/x101reference.gz
python -m unittest tests.test_text_world_model -q
```

## Direction

The useful next step is **active rule repair**: on revision change, invalidate the old authority, retain unresolved hypotheses rather than committing to one nearest rule, and choose safe diagnostic cases that distinguish competing hypotheses. Compare random and information-gain queries at a fixed observation budget; include drift detection without announcements, noisy observations, multi-step dependencies and rollback. Here revision is announced, training examples may include a blocked attempt in an inert simulator, and the supplied hypothesis family is exactly correct. The live analogue should ask an authorized reviewer or use a read-only simulator, not execute speculative effects.
