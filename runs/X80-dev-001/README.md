# X80: off-policy evaluation for classifier routing

Retrospective contextual-bandit experiment. X55's fully observed classifier outcomes serve as a finite-population oracle; simulated logging hides unchosen rewards from estimators. No new training/test split, classifier change, or authorization. X77–X79 reserved in the open lab documentation PR.

## Results

RMSE in percentage points of label agreement over 32 independent action-logging draws conditional on the same 9,812 source rows. Oracle margin-25 61.272%, margin-50 64.737%. Costs are fixed target rich calls (2,453 or 4,906); no runtime/cost savings inferred.

| Logging | Target | Mean ESS | Zero support rows | DM | IPS | SNIPS | DR | False IPS | False DR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| opposed | margin-25 | 646 | 0 | 1.001 | 2.522 | 1.543 | 1.500 | 33.263 | 0.808 |
| opposed | margin-50 | 495 | 0 | 0.222 | 2.827 | 1.726 | 1.736 | 57.688 | 0.190 |
| uniform | margin-25 | 4899 | 0 | 1.001 | 0.825 | 0.515 | 0.506 | 0.825 | 0.506 |
| uniform | margin-50 | 4890 | 0 | 0.222 | 0.915 | 0.509 | 0.498 | 0.915 | 0.498 |
| zero | margin-25 | 2500 | 7312 | 1.001 | abstain | abstain | abstain | abstain | abstain |
| zero | margin-50 | 47 | 9765 | 0.222 | abstain | abstain | abstain | abstain | abstain |

DR reduces RMSE versus IPS in both positive-support regimes; self-normalized IPS is similarly strong. But DM alone is best for margin-50 on this particular fixed table: 0.222 pp versus DR 0.498 pp under uniform and 1.736 pp under opposed logging. The reward estimator benefits from a separate fully labeled development set; the outcome does not prove that direct modeling generalizes. For margin-25 under uniform, DR 0.506 pp beats DM 1.001 pp. No universal winner.

An opposed logging policy has only ~495 effective samples for margin-50 despite 9,812 logged decisions. Incorrectly asserting that all logging propensities were .5 drives mean IPS to 7.05% versus actual 64.74%; direct-model residual correction happens to remain near the oracle in this case. Conditional expected incorrect-propensity IPS is 7.024% and DR 64.642%, analytically checked from the finite table. This near success of DR depends on reward modeling, not a guarantee when both nuisance models are wrong.

If logging has zero probability for the target action, no nonparametric point estimate is identified. Margin-25 has 7,312 unsupported contexts; interval [12.179%, 86.700%]. Margin-50 has 9,765 unsupported contexts; interval [0.306%, 99.827%]. The gate suppresses IPS/SNIPS/DR including false-propensity controls, and labels DM model-only. Both wide intervals contain the known outcome. ESS alone would hide this failure, so preserve the zero-support count as a separate field.

## Reproduce

Restore already committed X55 archives using its [restore script](../../benchmarks/snli_evidence/restore_receipts.py), then use:
```sh
python benchmarks/snli_evidence/restore_receipts.py runs/X55-heldout-001 /tmp/x80-x55
python tools/contextual_bandit_ope.py fit /tmp/x80-x55/dev.b64 /tmp/x80-model.json
cmp /tmp/x80-model.json runs/X80-dev-001/frozen-model.json
python tools/contextual_bandit_ope.py eval /tmp/x80-model.json /tmp/x80-x55/test.b64 /tmp/x80-rows.json
python tools/contextual_bandit_ope_audit.py /tmp/x80-x55/dev.b64 /tmp/x80-x55/test.b64 /tmp/x80-model.json /tmp/x80-rows.json /tmp/x80-report.json
cmp /tmp/x80-report.json runs/X80-dev-001/report.json
python -c 'import base64,gzip,sys;sys.stdout.buffer.write(gzip.decompress(base64.b64decode(open("runs/X80-dev-001/rows.json.gz.b64").read())))' > /tmp/x80-restored.json
cmp /tmp/x80-rows.json /tmp/x80-restored.json
```
96 logs, 941,952 observed decisions, 192 policy estimates, 1,883,904 target row evaluations, seven corrupt controls. Independent source hash and policy rank checks, independent log generation, exact conditional expectation of IPS and DR given the table, support intervals and estimate parity. Candidate repeated byte-identically. Rows SHA-256 20d422daf9b0fe4d780fdb58542d75a76f5f55dc153831e4436756168921fee0. Candidate 1.846s, audit 3.100s, cumulative child peak 24,192 KiB. No power.

Source: [Dudík et al., 2011](https://arxiv.org/abs/1103.4601v2), §2–4, §5.1.2/Table 2; author-reported DR RMSE lower across nine UCI cases. Our case is a separate illustration, not reproduction. [Registered protocol](../../docs/contextual-bandit-ope-proving-ground.md) at dd9336187553e07d7ca1cf7dc91f7117578aec52; dev model and code freeze 1316a4084ff3b1efada7f87f6d2b2d6288bcabc5.

Next: compare prospective exploration/feedback collection budgets on a fresh source and test a reward model fit from partial logs rather than fully labeled supervision. Evaluate real cost separately. Never treat low simulated policy error as external action authority.
