# X430 — external field-card skill transfer

**Four of six gates pass; do not promote the skill for unattended extraction.** Actual Dory2.0-4B Q4 one-loop: a short skill prompt improves complete exact cards from 5/14 to 8/14, and correct fields from 25/66 to 40/66. However, two previously exact cards regress. The cheap labeled-line parser alone gets 41/66 fields right but only one complete card. Checking that each value appears in the source accepts all 14 deliberately wrong field substitutions. Requiring a fully matching independent labeled parse blocks all 14 but recognizes only one complete correct skill output.

## Frozen comparison

[Protocol](../../docs/project90-field-card-experiment.md), [registration](preregistration.json), published freeze `75377b648c9c1f9df26985e6c631127acead3a41`. Fourteen Project 90 public heldout examples with developer-authored references, revision `00d585b968ecb808ca0649441b8f72c9495d84b2`. This is external development transfer, not a secret evaluation or independent source-level truth certification. Both prompts see the same schema and text, same cap and one attempt. Source instructions summarized in the skill prompt; no examples or reference values included. Generator never reads expected field values. Independent exact grader and labeled parser do not use model judgments. Read-only source acquisition; no upstream code run. Actual model loaded with pinned runtime and validated checkpoint SHA; 28/28 forwards completed.

| Measure | Bare | Skill | Labeled parser |
|---|---:|---:|---:|
| Complete exact cards | 5/14 | 8/14 | 1/14 |
| Correct fields in strictly parseable objects | 25/66 | 40/66 | 41/66 |
| Well-typed complete | 6 | 9 | 1 |
| Source-grounded complete / wrong | 6 / 1 | 8 / 0 | 1 / 0 |
| Strong match complete / wrong | 0 / 0 | 1 / 0 | 1 / 0 |
| Input / output tokens | 1,969 / 777 | 3,691 / 767 | 0 / 0 |
| Per-arm CPU s | 559.004 | 682.801 | not separately measured |
| CPU s / exact complete | 111.801 | 85.350 | not separately measured |

Paired gains five, regressions two; exact net +3. Skill CPU per exact card fell 23.7%, excluding shared setup, while total per-arm CPU rose 22.1%. One load 2.02 CPU/wall seconds. Complete inference subprocess wall 210.63 s, cumulative child CPU (including probe compilation) 1,246.11 s, peak child RSS 3,324,960 KiB. Checkpoint download/runtime build/setup are not included in those measures. Independent entire audit including parser, grading and corruption checks used 0.00686 CPU seconds; no separate claimed parser timing. No energy estimates or paid compute. Inkling weights could not fit this reset host's 4.9GB scratch. No cross-model or larger-model conclusion.

Controls: 14/14 wrong same-type source substitutions rejected by strict publisher-reference comparison; weak grounding accepted 14/14 and strong parser match accepted 0/14. Fourteen duplicate-key controls and fourteen null wrong-type controls rejected. Same captured outputs independently rescored with exactly identical classifications/counts (excluding audit CPU; not a second inference run). Four dedicated synthetic audit unit tests pass. Gates skill gain, CPU, corruption and strong safety pass; nonregression and strong coverage fail.

Exploratory post-run review: several otherwise plausible cards included prose, markdown or unquoted keys. Two shipping outputs removed meaningful spaces in tracking identifiers. Do not score permissive repairs retroactively as successes. A constrained JSON decoder may improve syntactic success; it cannot resolve the wrong-source-field problem. Test typed grammar plus field-specific span/evidence proposals on a new disjoint source with actual corrections, missing/conflicting labels and numeric distractors; compare parser-first routing, same-model constrained plain and skill prompts at matched schema/tool access. Require full independently verified field provenance before release. The partial parser is a candidate producer, not a certification authority.

## Reproduce

Download the pinned [fixture](https://raw.githubusercontent.com/Students-of-Local/project-90/00d585b968ecb808ca0649441b8f72c9495d84b2/skills/json-card-extract/evals/heldout.jsonl) and check SHA256 `bd1369897c0ddf4098da979db01153b3745caff08f748ad547844f9a58de313b`. Obtain the verified model/runtime as described in [CPU smoke test](../../docs/dory2-cpu-smoke.md) under MODEL_ROOT/dory. Run:

```sh
python3 -m tools.x430_card_probe heldout.jsonl MODEL_ROOT /tmp/x430/run
python3 -m tools.x430_card_audit heldout.jsonl /tmp/x430/run
python3 -m unittest discover -s tests -p test_x430_card_audit.py
```

Captured candidate outputs are in [model.tsv](model.tsv) (UTF-8 hex); [audit.json](audit.json) contains per-case flags and separate cost counters. Source is public synthetic data. No user or employer data. Run started 2026-12-28T08:06:36Z and finished 08:10:11Z.

Publication checks: 3,663 validated records, preregistration/resource/link checks and diff check passed. Full unit suite: 382 passed with temporary pinned ONNX Runtime, ONNX, tokenizers and PyArrow dependencies restored. Initial freeze-only suite failed the expected stale generated scoreboard check; regeneration resolved it.
