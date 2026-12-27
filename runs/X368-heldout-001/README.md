# X368: Actual cold-instance eager versus lazy model routing

[Protocol](../../docs/livecodebench-cold-routing-protocol.md) · [Frozen selection](manifest.json) · [Independent audit and report](report.json) · [Receipt hashes](receipts.json)

Two six-case forced-choice mixes selected by emission rather than correctness; 20 held contests, 25 distractor-only, 206 eligible cases / 73 emitting. One mix all interpreter-admitted; one mix 2 admitted and 4 nonemitting; natural source admission 160/479. Same source as X367, not a new independent source. Both label orders, two pinned CPU-only models. Inkling native default three-loop configuration (CLI loop override zero); Dory one loop. Models are quantized community checkpoints. No source code, raw prompts, output strings or native tokens are redistributed.

| Mix/arm | Correct | Accepted | Model loads | Actual forwards | Total CPU s | Wall s | Peak process RSS GiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| admitted-eager-dory1 | 5/6 | 6/6 | 1 | 12 | 223.756 | 40.897 | 3.129 |
| admitted-eager-inkling3 | 6/6 | 6/6 | 1 | 12 | 1483.422 | 299.868 | 6.603 |
| admitted-interpreter-none | 6/6 | 6/6 | 0 | 0 | 0.684 | 0.689 | 0.123 |
| admitted-lazy-dory1 | 6/6 | 6/6 | 0 | 0 | 0.652 | 0.643 | 0.123 |
| admitted-lazy-inkling3 | 6/6 | 6/6 | 0 | 0 | 0.783 | 0.769 | 0.123 |
| mixed-eager-dory1 | 4/6 | 6/6 | 1 | 12 | 275.896 | 49.834 | 3.141 |
| mixed-eager-inkling3 | 3/6 | 6/6 | 1 | 12 | 1466.763 | 287.112 | 6.543 |
| mixed-interpreter-none | 2/6 | 2/6 | 0 | 0 | 0.423 | 0.422 | 0.123 |
| mixed-lazy-dory1 | 4/6 | 6/6 | 1 | 8 | 170.468 | 32.551 | 2.890 |
| mixed-lazy-inkling3 | 5/6 | 6/6 | 1 | 8 | 913.004 | 184.616 | 6.610 |

## Paired pooled comparison (equal engineered traffic)
| Backend | Eager correct | Lazy correct | Eager CPU s | Lazy CPU s | CPU reduction | Eager CPU/correct s | Lazy CPU/correct s | Incremental hybrid CPU/correct vs interpreter | Gates passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 | 9/12 | 10/12 | 499.652 | 171.120 | 65.8% | 55.517 | 17.112 | 85.006 | 6/6 |
| inkling3 | 9/12 | 11/12 | 2950.185 | 913.787 | 69.0% | 327.798 | 83.072 | 304.226 | 6/6 |
- dory1: {'audited': True, 'complete': True, 'cpu': True, 'no_load': True, 'quality': True, 'zero_wrong': True}.
- inkling3: {'audited': True, 'complete': True, 'cpu': True, 'no_load': True, 'quality': True, 'zero_wrong': True}.

Independent auditor reconstructed source selection, routes and both swapped label probabilities from sanitized logits, not a second model forward. {'corruption_rejected': 10, 'forwards': 64, 'routes': 60}. No corrupted route correctness record accepted. Exact typed interpretation and model forced-choice selection are distinct; native unconstrained output correctness is not measured.
Each arm cold process/model instance, **not cold OS page cache**. Actual total child CPU includes source read, admission and interpreter (when applicable), process startup, forward and wait, not compiler/build/checksum steps or wrapper startup; prep receipts separately. RSS is peak process RSS, not sum of concurrent parent/child or system pressure. Wall time is observed, not isolated system latency: small orchestration and publication work occurred concurrently, no other neural forwards. No power measurement, training or paid compute. CPU per correct includes failed predictions, and incremental cost denominator is extra correct over interpreter-only. These tiny, deliberately imbalanced cohorts cannot establish population-level generalization.
- dory1 separately measured compilation/checksum receipt: 8.922 CPU s, 9.008 wall s.
- inkling3 separately measured compilation/checksum receipt: 27.699 CPU s, 29.267 wall s.
