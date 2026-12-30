# X550: actual looped Dory fails reference-binding admission

[Protocol](../../docs/dory-reference-qualification.md) frozen at 4816fb03ce169bff452832a4d9989b83a6e5cc1b before any model inference. [Metrics](result.json), [96 raw JSON output receipts](receipts.jsonl), [independent audit](audit.json).

Pinned GAP official validation, 24 source pages disjoint by URL and normalized text from official development and test (X549), three exact nonoverlapping source annotations per row. Twenty gold singletons, four neither. Two views differ only by swapped A/B tags around the same original source mentions. These are conditional mention-given proposals, not automatic mention discovery or official GAP scores.

| Arm | Original / swapped correct (out of 24 each) | Both correct groups | Wrong views | Stable wrong singleton groups |
|---|---:|---:|---:|---:|
| Closest | 13 / 13 | 13 | 22 | 11 |
| Closest preceding | 14 / 14 | 14 | 20 | 10 |
| Shared geometry | 17 / 17 | 17 | 14 | 7 |
| Shared lexical | 13 / 13 | 13 | 22 | 11 |
| Dory one recurrence | 10 / 10 | 0 | 28 | 0 |
| Dory two recurrences | 10 / 10 | 0 | 28 | 0 |

All 96 Dory grammar-constrained generations returned the **literal label A**, each a completed JSON object. Neither depth preserved any source coordinate in both views, nor correctly selected neither for the four empty-label references. Zero stable wrong singletons reflects zero stable singletons, not reliable abstention; the model never returned hold. More recurrence did not resolve positional bias; it raised CPU 33.5%. All six execution/data-integrity gates pass, but only 1/5 adoption conditions; competence and economic gates fail. Geometry is the best forced reference baseline on this small cohort (17/24 vs lexical 13/24), though it holds all 24 under the confidence guard; lexical yields two correct and zero wrong guarded proposals, not an authorization mechanism. This is a tightly bounded diagnostic of this checkpoint, raw prompt format and constrained decoder, not a claim about other prompting, unconstrained generation or general Dory capability. No prompt or depth tuning after observation.

## Actual model / resources

Community 4-bit GGUF SHA256 ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c (2,763,124,960 bytes), reviewed fork c7a2009584dce855eb7dece379010e89f1ceb521 and upstream 616c931e4b6ea7dc8d3f59e2e056d056ffcbd8af. Repeated reviewed CPU-only setup (77 compile commands, exact CMake archive, no network backends, explicit minimal environment). Logs confirm 1/2 override, 52/76 virtual layers, 24/36 MiB KV and 2,981/4,526 graph nodes. Six CPU threads, each depth saw 7,938 prompt tokens, generated 417/389 tokens.

| Depth | Total child CPU s | Wall s | Peak RSS KiB | Load CPU s |
|---|---:|---:|---:|---:|
| 1 | 1,038.785 | 179.981 | 3,337,580 | 1.774 |
| 2 | 1,387.182 | 238.323 | 3,339,768 | 1.023 |

Inference process includes model load, context setup, grammar and generation; separate pin-hashing, download and build are one-time provisioning, not included in these timed child processes. One sequential run at each depth, process file SHA and exact output receipts recorded. No correct both-order result, so CPU per accepted group undefined (do not divide by zero or interpret score cap as a real cost); geometry fit .1523 CPU s and proposal .00213 CPU s. No measured human review cost or energy. Independent audit re-parsed all 96 actual raw JSON choices and verified publisher coordinates, labels and both-view counts. Does not independently recompute neural activations.

## Reproduce

Use the exact verified, reviewed [Dory setup](../../docs/dory-runtime-review.md). Obtain GAP through the publisher revision as in [X549](../X549-dev-001/README.md); do not publish raw source passages.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x550_dory_reference prepare /tmp/x550-gap /tmp/x550-inputs
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x550_dory_reference run /tmp/x550-inputs /workspace/shared/x550/dory.gguf /tmp/dory-isolated/probe 1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x550_dory_reference run /tmp/x550-inputs /workspace/shared/x550/dory.gguf /tmp/dory-isolated/probe 2
# Check actual override/graph logs and pinned runtime metadata in result.json.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x550_dory_reference score /tmp/x550-gap /tmp/x550-inputs runs/X550-dev-001 /tmp/x550-inputs/runtime.json
python3 tools/audit_x550.py /tmp/x550-gap/gap-validation.tsv runs/X550-dev-001
```

Stop further depth/prompt sweeps on GAP. The persistent worker must distinguish an exact source address from an actual semantic reference. Next integrate an uncertainty/clarification boundary with independent candidate acquisition in a different real task; qualify new model backends before weight-space edits. Retain simple baseline, never grant a model authority because it returned valid JSON.

Repository verification: final full suite 636 tests (635 pass, one skipped); first concurrent run detected stale generated findings while the ledger was being updated, fixed by regeneration and full rerun. Corpus 4,642 records, 61 resource pins, preregistration, findings/frontier/site generation, internal links and diff checks all pass.
