# X278: blind WikiSQL candidate evaluation, actual Dory and Inkling

Completed Dec 26 UTC. [Frozen protocol](../../docs/small-model-wikisql-candidates.md),
[registration](preregistration.json), [audit](audit.json).
Freeze published `b9f2c70be3475d64eb10b0a9f47079e700c6c154`.
Pinned external WikiSQL official test set, previously examined by this lab
(X61–63); new sample for these model backends, not a claim of an unseen
laboratory dataset or exclusion from model pretraining. No training or
power measurement.

## Result

Source scan 15,878 rows, 5,351 outside supported scope; 10,527 eligible,
none excluded by length. Frozen hash sample picks distinct tables (8 no
condition, 8 equality); candidate set generated without using gold.
Candidate recall **11/16**, capping released exact queries. Model decisions
shown in both orderings, with NONE_MATCHES for omitted correct query.

| Policy | Exact decisions /32 | Correct releases /32 | Wrong releases /32 | Correct reject /10 | Both orders correct releases /16 |
|---|---:|---:|---:|---:|---:|
| Lexical baseline | 18 | 18 | 14 | 0 | 9 |
| Dory restricted (raw identical) | 14 | 12 | 17 | 2 | 4 |
| Inkling restricted | 14 | 8 | 13 | 6 | 1 |
| Inkling raw | 0 | 0 | 0 | 0 | 0 |

Uniform four-option control expectation is 8/32 exact decisions; both models
restricted exceed that, neither beats the lexical baseline.
Inkling raw emits a non-answer (two newlines in every case), not a genuine
abstention. Both-order exact decisions were rule9/16, Dory4/16, Inkling3/16
restricted; model exact-output agreement across reversed ordering was
Dory6/16 and Inkling3/16 versus rule16/16. Inkling raw invalid consistency
has no semantic meaning. Dory had one execution result match despite wrong
logical query. There were Dory1 and Inkling5 unnecessary restricted rejections.

Neither model passes the prespecified gate (at least two additional
both-order correct releases, no increase in wrong releases, at least 12/16
both-order exact decisions). This small sample suggests improving
candidate retrieval and deterministic field grounding before using an
expensive frozen model to pick the result. An explicit abstention option did
not reliably identify missing candidates. No autonomous query release.

## Resources

| Model | Per-case CPU s | Per-case wall s | Whole process CPU s | Whole process wall s | Peak RSS KiB | Prompt tokens | CPU s/correct restricted release |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dory1 | 300.31 | 51.34 | 302.63 | 53.25 | 3,269,804 | 4,166 | 25.03 |
| Inkling3 | 1,335.33 | 234.61 | 1,337.94 | 237.65 | 7,705,152 | 4,338 | 166.92 |

Candidate generation total measured CPU 0.003597 s for 16 sets (small timer
noise, not end-to-end); full scan/selection setup 7.0005 CPU s. Process
receipts include load but not compilation, retrieval, preprocessing or
audit. The model-comparison cost does not represent whole-system wall power.

## Audit and reproduction

64 actual model forwards. Independently reconstructed all 16 row indices,
all 32 prompt hashes, candidate sets and source counts; 96 candidate and
32 gold typed queries checked against parameterized SQLite. Frozen audit
ran five logical/hash controls, including invalid out-of-range column.
An [additional post-run control suite](extra-controls.json) tests a changed
column/aggregate/condition in a candidate receipt, invalid text SUM and
altered prompt hash; all five rejected. This strengthens the required
invalid-aggregate check without changing prompts, scoring or gates.
Raw full source prompts are not committed. Recreate them from the pinned
public parquet and frozen probe with:

```bash
python - <<'PY'
from pathlib import Path
from tools.x278_wikisql_probe import prepare
dest=Path('/tmp/x278-rebuild')
dest.mkdir(exist_ok=True)
prepare(Path('/tmp/wikisql-pinned/test.parquet'), dest)
PY
cp runs/X278-heldout-001/{manifest.json,dory1.tsv,inkling3.tsv,dory1.receipt.json,inkling3.receipt.json} /tmp/x278-rebuild/
python -m tools.x278_wikisql_audit --source /tmp/wikisql-pinned/test.parquet --output /tmp/x278-rebuild
python -m tools.x278_control_audit --source /tmp/wikisql-pinned/test.parquet --output /tmp/x278-rebuild
```

The original model outputs are not a standalone benchmark for general
query generation; limited candidate set, small sample, quantized models,
one raw token and text terminal formatting. First improve deterministic
candidate pooling with held-out selection and compare retrieval recall
without increasing the choice burden, or use independently grounded slots.
