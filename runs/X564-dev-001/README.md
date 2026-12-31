# X564: matched native LastKV associative recall

**Result: all six integrity gates pass; no architecture adoption.**
The native shared-donor and full-history models, and the independent
local-window control, all remain near uniform guessing (6.25%). This
is a full-baseline competence failure, not evidence that LastKV cannot
learn or that the architectures have equivalent memory quality.

[Frozen protocol](../../docs/lastkv-training-protocol.md), published at
`acd4786fcc27dc9db5280f30909fdd8210f83e24` before execution. Same pinned
native implementation as [X563](../X563-dev-001/README.md), no released
checkpoint, training data or remote inference. CPU PyTorch 2.8.0+cpu,
NumPy 2.2.6, one thread. Explicit local mask with all four layers local;
full-mask check against native full KV and independent token-major local
oracle, both within preregistered tolerance. Each of three seeds has
identical initialization and 2,048 generated training sequences across
arms. Separate fresh inputs have no identical rows in training, query
slot balanced; answer token withheld at evaluation. Two independent
processes per arm, reverse length order. No tuning or excluded seeds.

| Model | 32 far | 32 near | 64 far | 64 near | All | CPU s forward / reverse | peak RSS KiB forward / reverse |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native shared | 11/192 | 12/192 | 13/192 | 13/192 | 49/768 | 22.392 / 22.199 | 310256 / 309976 |
| Native full | 11/192 | 15/192 | 11/192 | 14/192 | 51/768 | 18.489 / 20.397 | 306504 / 306796 |
| Local 8 | 12/192 | 10/192 | 11/192 | 14/192 | 47/768 | 11.034 / 10.531 | 301588 / 301380 |

All results and exact output digests repeat. Native shared 6.38%, full
6.64%, local 6.12%; exact dictionary lookup 768/768 by independent input
parser, not a model. Uniform over 16 values expects 48/768. Mean NLL near
2.8 across all strata (uniform 16 = ln(16) = 2.7726); loss reduction from
roughly 4.8–4.9 does not establish key-conditioned retrieval. All individual
seed counts and training loss/gradient records are retained. CPU seconds
per correct including training and model checks: shared .457/.453, full
.363/.400, local .235/.224. Shell user/sys and elapsed costs in stderr,
including Python startup. These are matched tokens and steps, not FLOPs;
local arm's layer-major implementation is faster but has distinct compute
and storage. CPU cost at chance performance is not deployment evidence.

Six integrity gates passed on 4,608 heldout receipts across arms/replays,
2,304 updates, same initialization/input digests, independent target parser,
oracle parity, exact state/output replays and finite losses/gradients.
Four new auditor tests include invalid targets, duplicate keys, and
invalid distractor. Independent parser reconstructs the target, not the
neural logits; numerical digests are reproducibility rather than a proof
of training correctness.

Adoption: full competence false (far 11/192 at both lengths, required
50%/25%); matched quality true but uninformative at chance; shared 64-far
gain only 2/192 versus local, fails 10-point goal; economic gate false.
X563 measured shared native cache at length65, not full allocation;
X564's peak RSS does not demonstrate RAM saving. No energy measurement.

Initial six launch attempts failed before model execution because
`/usr/bin/time` was absent. Preserved launch stderr; retried unchanged
frozen code using shell `time`. No scored observations before retry.

Reproduce from the pinned source and reviewed CPU dependency setup:
```bash
for order in forward reverse; do
  for arm in shared full local; do
    PYTHONPATH=/tmp/x564-torch:/tmp/x564-pinned OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
      timeout 180s python3 tools/x564_lastkv_train.py /tmp/lastkv-review "$arm" "$order" \
      | gzip -n > "runs/X564-dev-001/$arm-$order.json.gz"
  done
done
python3 tools/audit_x564.py runs/X564-dev-001
python3 -m unittest discover -s tests -p test_x564_lastkv_audit.py -v
```
Use the X563 source pin and review, not arbitrary install of upstream
dependencies. The native harness is frozen; audit checks independently
reconstruct data and target choices. Preserve chance-level results.
Next: do not extend training on this scored cohort; qualify an already
competent small text checkpoint or a separately preregistered training
task with a demonstrated full-history learning baseline before comparing
cache sharing. Prefer existing exact symbolic memory for known keyed facts.
