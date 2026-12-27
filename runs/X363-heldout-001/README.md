# X363: Actual causal reasoning under verbal versus typed Boolean representation

[Protocol](../../docs/causal-small-model-representation-protocol.md) · [Frozen manifest](manifest.json) · [Report](report.json) · [Audit](audit.json)

CounterBench, five groups with two cases per group selected by source ID hash. Both models get the identical two-label answer and all original observations. Structured arm replaces source description with explicit Boolean equations, original observations, intervention and root priors (not the solution). Both A/B label orders executed; each case probability is the mean of two semantic probabilities. This is a restricted binary scoring interface, not generative causal QA. Reference labels: {'no': 5, 'yes': 5}.

| Backend | Arm | Correct/complete pairs | Brier | Label-order gap | Disagreements | Forward CPU s | CPU s/correct |
|---|---|---:|---:|---:|---:|---:|---:|
| dory1 | structured | 5/10 | 0.2819185286830024 | 0.18488275387855135 | 3 | 331.641 | 66.3281852 |
| dory1 | verbal | 5/10 | 0.24534733398605435 | 0.37484573064429194 | 7 | 280.226 | 56.04524299999999 |
| inkling3 | structured | 5/10 | 0.2357021465984137 | 0.6404531563693039 | 10 | 1797.652 | 359.5304042 |
| inkling3 | verbal | 5/10 | 0.2460815039317686 | 0.76489763502253 | 10 | 1579.214 | 315.842703 |

Complete matched cases only: dory1: 5/10 verbal and 5/10 structured; inkling3: 5/10 verbal and 5/10 structured. Symbolic determinate reference agreement: {'main': {'correct': 9, 'determinate': 9}, 'observation_only': {'correct': 10, 'determinate': 10}}. Ten source cases only (unknown training exposure), not broad causal inference.

| Backend | Actual forwards | First startup exit | Corrected exit | Corrected wall s | Corrected CPU s | Both wall s | Both CPU s | Peak RSS KiB (larger process) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 | 40/40 | 10 | 0 | 108.637 | 615.278 | 112.294 | 618.505 | 3,252,020 |
| inkling3 | 40/40 | 10 | 0 | 660.018 | 3381.989 | 665.124 | 3385.118 | 7,173,292 |

**Preflight:** Original runner hardcoded an expected 48 rows while this frozen experiment supplies 40. Both first startups exited 10, no model forwards or scores. Retained their receipts in [preflight-failure](preflight-failure/). Correction changed the runner's expected row count to 40 and forked it from earlier artifacts; no change to prompts, case selection, gates, or model. Protocol `1e9ede28cb9277ff14e7a8c0aa25fedb58d30cfa`, original implementation `790eb629f8c6fdf668b2eb92611cd41bdaa46abd`, manifest freeze `afe9df8c8525d0d5a098ea5a59558cd969c3042d`, corrected implementation `7dc276037668ecce5ac98813e139cb6ac90ad966`. Resumed once before any informative execution. Totals include both startups; score/audit CPU and transport not included in model process totals. No post-score reruns.

Audit independently reconstructed 80 forwards, 40 complete semantic pairs, 160 label logits, 10 dual symbolic checks, and rejected a corrupted row. Gates: {'dory1_accuracy': False, 'dory1_complete': True, 'dory1_efficiency': False, 'dory1_order_gap': True, 'inkling3_accuracy': False, 'inkling3_complete': True, 'inkling3_efficiency': False, 'inkling3_order_gap': True, 'audit_and_corruption': True}; complete run: True. If incomplete, partial pairs are retained and incomplete backend gates fail. No power, training, paid compute or external execution.
