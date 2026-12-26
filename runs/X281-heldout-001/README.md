# X281: actual language-model reranking after stronger learned retrieval

Completed December 26 UTC; [frozen protocol](../../docs/small-model-learned-reranking.md),
[registration](preregistration.json), [audit](audit.json).
Published freeze `ab04bf06965dd7059b84ba9b14c2f9f43e281d44`.
New sample for the backends: 16 distinct source tables absent from
X278/X280 samples, eight each zero-condition and one grounded equality.
Old WikiSQL test dataset was previously examined by this lab. Candidate
generation uses the checksum-pinned 861,076-byte specialist, no gold injection.

## Outcome

Candidate recall **15/16**, versus X278's 11/16 on a different sample
(not a paired estimate). Source scan 15,878 rows, 5,351 outside scope, 710
excluded prior table rows, 9,817 eligible. Model reranking fails to beat
the cheap specialist.

| Method | Exact decisions /32 | Correct releases /32 | Wrong releases /32 | Both-order correct releases /16 |
|---|---:|---:|---:|---:|
| Learned top1 | 26 | 26 | 6 | 13 |
| Lexical | 24 | 24 | 8 | 12 |
| Dory restricted (raw identical) | 21 | 20 | 8 | 7 |
| Inkling restricted | 19 | 17 | 5 | 5 |
| Inkling raw | 2 | 2 | 0 | 1 |

Inkling raw emitted 30 invalid tokens, not legitimate abstentions. Dory
restricted had three false semantic query matches with equal execution result.
The learned baseline was correct in both orders on 13/16 requests, Dory7/16
and Inkling5/16. Both-order exact including correct rejection: learned13,
Dory7, Inkling6. All model adoption gates failed. Inkling restricted had
two correct rejection presentations, eight unnecessary rejections; Dory
one correct and three unnecessary. Uniform four-option expectation 8/32.

Fixed agreement-only release (both reversed choices agree on non-null
exact query): learned13 correct/3 wrong of16 released; Dory7/1 of8;
Inkling5/0 of5. Agreement can trade coverage for precision; zero errors on
five releases does not establish safety or superiority. Two passes cost
more, and unsupported requests must still be checked separately.

## Resource accounting

| Model | Case CPU s | Case wall s | Process CPU s | Process wall s | Peak RSS KiB | Prompt tokens | Case CPU s/correct restricted release |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dory1 | 261.25 | 44.45 | 264.24 | 47.47 | 3,263,076 | 3,670 | 13.06 |
| Inkling3 | 1,124.94 | 194.69 | 1,127.89 | 198.19 | 7,592,492 | 3,844 | 66.17 |

Candidate ranking CPU 0.01411 s including proposed sets considered in
selection; full preprocessing/setup 6.91667 CPU s. Model receipts include
load, exclude preparation, compilation and audit. Original X279/X280
training cost and storage retained. No power measurement. Learned top1
remains imperfect and is not an automatic semantic authority.

## Verification

64 actual forwards, independent source table exclusions, two prompt
permutations per case, learned candidate generation reconstructed from
frozen model, 96 candidate and 32 gold parameterized SQL results, five
logical/hash controls. Source prompt text not committed. Reconstruct
prompts by calling the frozen prepare function using the source pin and
local model; then copy the original committed receipts and manifest into
the reconstructed output directory and run audit:

```bash
python - <<'PY'
from pathlib import Path
from tools.x281_learned_rerank import prepare, read_model
out=Path('/tmp/x281-rebuild');out.mkdir(exist_ok=True)
prepare(Path('/tmp/wikisql-pinned/test.parquet'),read_model(Path('/tmp/x280/model.pkl')),out)
PY
cp runs/X281-heldout-001/{manifest.json,dory1.tsv,inkling3.tsv,dory1.receipt.json,inkling3.receipt.json} /tmp/x281-rebuild/
python -m tools.x281_learned_rerank_audit --source /tmp/wikisql-pinned/test.parquet --model /tmp/x280/model.pkl --output /tmp/x281-rebuild
```

Small sample, no independent model replication, not a general intelligence
claim. Next: retain the smaller specialist and require independent semantic
acceptance in table tasks; move actual Dory/Inkling backends to different
external text/tool domains, or targeted uncertainty escalation rather than
reranking every candidate on this narrow benchmark.
