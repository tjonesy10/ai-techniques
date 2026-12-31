# X596: actual Dory structured causal proposals, frozen before grading

[Preregistered protocol](../../docs/causalds-dory-symbolic-proposals.md) committed as 94900c49d74c7377091d2c66571f07b87289d4a0; the exact [prompt receipts](inputs.json), [agent-authored typed baseline](typed.json), and runner committed as d0bb3b21a8067e0cfb87f35a00c68d3ff43557ba before generation. Public X595 five-scene development source separation only (not confidential, semantic-family or pretraining separation). No evaluator references accessed. All model and typed outputs are **proposals**, not accepted causal judgments.

Actual pinned Dory Q4_K_M restored with the previously reviewed workspace-local build route (checkpoint SHA256 ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c, runtime c7a2009584dce855eb7dece379010e89f1ceb521). Checkpoint setup 118.058 wall s; runtime setup 103.081 wall s; dependency install and input reacquisition are additional setup not included in these two numbers. Overrides 1 and 2 observed in both process logs. Greedy raw instruction without demonstrations; exact same inputs, 4096-token context, 256-token generation cap, six CPU threads. No retries. No new model or training.

| Depth | Completed receipt rows | Nonempty strict JSON | Explicit holds (including missing) | CPU seconds | Wall seconds | Peak child RSS KiB |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 5/5 | 2 | 3 | 1982.414 | 339.319 | 3434284 |
| 2 | 4/5 | 1 | 4 | 2464.800 | 420.132 | 3507912 |

Depth two exited 124 at the registered 420-second wall cap; scene 000750 missing, explicitly held. Depth-one two nonempty proposals are an empty adjustment-set list and an empty skeleton. Depth-two nonempty object has unrelated fields, not the requested schema. Strict JSON parse is not schema/semantic acceptance. Neither arm has demonstrated competence; no correct-outcome CPU or claim of depth benefit before independent grading. CPU total 4447.215 s within 4800 s limit. Prior setup raw logs not included; peak child RSS is process-level high-water, not full-system peak. No wall-power measurement.

[Raw depth one](raw-1.tsv), [raw depth two](raw-2.tsv), [first receipt](process-1.json), [second receipt](process-2.json), [frozen proposals](proposals.json), [independent mechanical audit](audit.json). Exact replay of proposal/audit artifacts from raw receipts and all eight corruption controls rejected; two parser tests also passed. This is not a repeat of inference. Five manually interpreted typed graphs (24 directed edges), separately frozen, with three operational holds and two conceptual-only responses; all-HOLD is another control. Neither typed proposal accuracy nor the cost of agent authoring is independently measured. No claim of automated text-to-graph inference.

Next preregister evaluator-only reference comparison for exactly these five, with independent shape/semantic acceptance and no prompt or output revisions. Grade conceptual response separately from observed proxy adequacy. Compare first four paired costs only as exploratory incomplete coverage, and report both whole-arm completion denominators. Preserve missing and malformed rows. Do not spend more inference simply to repair these outcomes; a new model prompt requires a new disjoint cohort.

## Reproduce

Reacquire X595's frozen public inputs using its [instructions](../X595-dev-001/README.md); copy raw input directory locally, then:

    python -m tools.x596_dory_proposals prepare /tmp/x596/out --raw /tmp/x595/raw
    python -m tools.x596_typed_baseline /tmp/x595/raw /tmp/x596/out
    cmp /tmp/x596/out/inputs.json runs/X596-dev-001/inputs.json
    cmp /tmp/x596/out/typed.json runs/X596-dev-001/typed.json
    python -m tools.rehydrate_cpu_models --workspace /tmp/model596 --backend dory --threads 6
    python -m tools.x596_dory_proposals execute /tmp/x596/out --workspace /tmp/model596
    python -m tools.x596_dory_proposals freeze /tmp/x596/out
    python -m tools.audit_x596 /tmp/x596/out
    python -m unittest discover -s tests -p test_x596_dory_proposals.py

For receipt-only audit: `python -m tools.audit_x596 runs/X596-dev-001`. The local raw-input audit also checks exact prompt bytes. No external evaluator accessed. 
