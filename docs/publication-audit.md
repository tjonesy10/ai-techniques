# Publication guardrail audit (PR 2)

Reviewed PR 2 at `ef8e9422d9fdcef73b02345e226de16f53111af6`. The purpose is to protect the credibility of a useful public evidence dashboard, not to reject its genuine experimental findings.

## Findings

- All 16 plotted numeric pairs match the original run ledgers (WikiSQL rounds seconds to three decimals). This independently checks transcription, **not inference or source labels**.
- Six of ten evidence-grade controls fail: explicit no independent verification, explicit no confidence interval, repeated identical seed IDs, explicit not-heldout split, threshold changed after seeing test, and deterministic repeat without stated uncertainty all receive excessive grades. The grade generator awards A with either a replication flag or an uncertainty substring, although the documented rule requires replication **and** uncertainty evidence. It awards A to X31 and X67, which have zero seed values and no interval; deterministic exact repeat is valuable but does not establish external generalization. X53 and X61 do have five seed repeats in separate audit runs; the original function does not actually inspect that evidence. X81 has eight seeds but no separately recorded replication. X83 has five seeds on a partially overlapping split, and its own row still gets A.
- Six of eight frontier controls fail; unlike workload groups can dominate, seconds can dominate joules, coverage can dominate accuracy, different cost boundaries and measured versus estimated costs can compare, and a numeric unknown cost can be marked on the frontier. Existing groups are manually curated, but adding future entries can silently corrupt the plot.
- The CLINC coverage chart omits 79 wrong accepted known cases in both arms and 72/77 accepted OOS cases; the richer route is slower and slightly worse at OOS rejection. Never equate accepted coverage with correct authorization.
- AG News mixes timings from primary and secondary passes; a fully matched secondary comparison still supports the conclusion: 6,813 correct at 0.738 s vs 1.440 s for rich, cheap 6,782 at 0.100 s. The cost scope is inference, not training or end-to-end task.
- X67 maze landmark memory improves expansion count (410,588 to 111,480 including setup), but random map is worse (13,636 to 23,375). Show both rather than extrapolate the favorable map.
- X79 bytes frontier is valid within its metric; the speed comparison is a different axis. Q8 has lower PPL and higher generation throughput than Q4 on this CPU, while Q4 is smaller in storage and RSS. No wall watt conclusion. X79 correctly discloses the original accumulating RSS defect and fresh-process remeasurement.

## Reproduction and limitations

`python tools/audit_publication_claims.py --repo /path/to/checkout-of-original-pr2-head`

See [raw audit](publication-audit.json). This is a direct evaluator/ledger audit, not a new model experiment. The fixtures are deliberately adverse; their expected classification follows the written grading and comparability policy. Do not use this as fresh held-out evidence. A later guardrail patch should make controls pass and regenerate the static outputs.

## Guardrail patch results

The replacement requires positive, structured or provisional legacy verification; exact held-out status/split; a linked successful audit and actual interval or distinct seeds for A; threshold deviations cap at C. Frontiers require homogeneous units, metrics, direction, cost kind and explicit boundary; unknown points are not on the frontier. AG News now uses one matching secondary timing pass, random-map counterexample is displayed separately, and every chart declares its scope. The two surviving grade-A rows (X53 and X61) now cite the actual linked multi-seed audit. X31/X67 are B (deterministic rechecks); X81/X83 are B (no successful separately linked replication). This does not downgrade the actual measured outcomes. Seven focused unit tests passed, including the 12 originally failing controls, additional negative controls and current frontier regeneration. Findings/frontier/site freshness checks passed. Full original repository test suite not rerun on this minimal pinned-file checkout. No inference performed or site deployed.
