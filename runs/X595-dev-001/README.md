# X595: new CausalDS symbolic model input cohort

**Source-only qualification passes. No model predictions or reference labels yet.** Deterministic selection from the 60 unassigned X591 components, rather than the already exposed six X593/X594 scenes or the 20 reserved ones. The [protocol](../../docs/causalds-fresh-symbolic-cohort.md) was published as commit d715c49cd4f7e68ba1ed149d2ae72984cc7d8e5b before acquisition. The public shared exam was previously transported, and public tasks may have been in pretraining; no secret holdout or graph-family separation claim.

All 12 official exam items match all 11 fields of the pinned public per-scene task metadata, with 37 verified source receipts. Five symbolic input projections: four identification and one causal sketch. Seven numerical/parquet items excluded by the frozen rule, not by outcomes. Exact input hashes and source receipts in [manifest](manifest.json); no source prose published. Inputs contain only story, schema, prompt, response_schema and public inputs (available_vars or empty). Scoring key not projected; public story/schema contents are not certified free of inadvertent labels. No evaluator, private-reference, data table or nonselected per-scene payloads fetched. Shared exam contains unselected public prompts, decoded during transport but not separately projected.

| Scene | Task | Input bytes |
|---|---|---:|
| 000867 | identification | 8,231 |
| 000114 | identification | 7,043 |
| 000998 | identification | 11,443 |
| 000977 | identification | 7,961 |
| 000750 | causal sketch | 5,629 |

Six grouped mechanical gates and eight controlled manifest mutations passed independent audit, exact replay of manifest and audit; two targeted unit tests passed. Acquisition 98.100 wall seconds, 0.751 CPU seconds; replay plus audit 0.418 wall seconds, 0.418 CPU seconds. No GPU, power or cost estimates. Manifest SHA-256 ca96eb72bd20e911f11ff31e496ce9b218c49cf2cb0ca6c863b724064eed151c, audit 29d89fb05a7456df56b15f4e0584bdf7764071a2ddee2630ae4f3e803e172860.

**Backend:** current disposable machine contains neither pinned model checkpoint nor runtime; CMake and Ninja are missing. /tmp has approximately 4.6 GiB free before acquisition, not enough for the 7.76GB Inkling checkpoint. Dory's verified 2.76GB Q4_K_M remains the intended first backend, checkpoint SHA256 ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c and runtime c7a2009584dce855eb7dece379010e89f1ceb521 (previous X583 used this exact pair). The already-reviewed [rehydration plan](../../docs/shared-small-model-lab.md) identifies prerequisites; no dependency install in this source-only experiment. No new blocker requiring user action at this stage.

Next: preregister a controlled actual Dory one/two-loop comparison with exact public input hashes and cheap typed source interpretation. Verify model/runtime setup and use bounded structured responses appropriate to the official task schemas, not an unrelated four-choice score. Freeze actual predictions and abstentions before evaluator reference access. Assess conceptual identifiability and operational proxy adequacy separately; record complete acquisition, model setup/inference and verification costs. If inference cannot be made available, retain frozen inputs, do not score substitute model outputs as Dory.

## Reproduce

    mkdir -p /tmp/x595
    curl -fsSL 'https://api.github.com/repos/andleb/CausalDS/git/trees/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2?recursive=1' -o /tmp/x595/tree.json
    python -m tools.x595_fresh_symbolic /tmp/x595/tree.json /tmp/x595/raw /tmp/x595/manifest.json
    cmp /tmp/x595/manifest.json runs/X595-dev-001/manifest.json
    python -m tools.audit_x595 /tmp/x595/manifest.json /tmp/x595/tree.json /tmp/x595/raw /tmp/x595/audit.json
    cmp /tmp/x595/audit.json runs/X595-dev-001/audit.json
    python -m unittest discover -s tests -p test_x595_fresh_symbolic.py

CC0 upstream release with separate CauseNet CC BY 4.0 provenance from X591. No executable upstream code was run. Discard temporary raw data when no longer needed; only digest receipts are retained.
