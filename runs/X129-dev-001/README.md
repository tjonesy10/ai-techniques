# X129: asynchronous review tickets, correlated errors and stale work

**Decision:** charge review capacity at dispatch and keep source/revision authority separate from reviewer correctness. Two independent reviewers improved precision markedly in this simulation but missed the required throughput retention. Under correlated errors, agreement bought little while consuming twice the per-item capacity. Do not automatically double every review. No real reviewers, agents or external actions were hired or contacted.

[Protocol](../../docs/async-review-authority-protocol.md) · [Registration](preregistration.json) · [Runtime](../../runtime/async_review.py) · [Independent summary](summary.json) · [Related primary research](../../docs/review-agreement-and-audit-starvation.md).

Each row pools eight paired seeds on the same X128 development source scopes. Both policies dispatch 1,248 review tickets, including late/stale tickets; errors generated synthetically with 15% marginal probability, independent or 10% shared plus residual. Source-relative labels originate in VitaminC. All previous pilot outputs and synthetic scheduling are reused; no new independent semantic benchmark.

| Noise / latency | Single correct | Single wrong | Single wrong fraction | Two correct | Two wrong | Two wrong fraction |
|---|---:|---:|---:|---:|---:|---:|
| Independent, timely | 962 | 92 | 8.73% | 412 | 5 | 1.20% |
| Independent, delayed | 845 | 80 | 8.65% | 339 | 2 | 0.59% |
| Correlated, timely | 976 | 90 | 8.44% | 470 | 35 | 6.93% |
| Correlated, delayed | 859 | 80 | 8.52% | 382 | 33 | 7.95% |

Independent timely pair precision gate passes but correct yield 42.83% of single, below required 50%. Correlated timely yield 48.16%, wrong fraction remains 6.93%; correlated delayed precision difference is small. Delayed cases: 151 single and 138 dual stale tickets across eight seeds for either noise condition, all charged and prevented from applying. Model priority fixed from X128; top half of ranking used for double review, no label-dependent reassignment. Wrong judgments with valid unanimous consensus were deliberately retained, not treated as scope errors. Zero false NEI publications under dual in this sample; do not extrapolate, the ranked cases underrepresent NEI. Full stage distributions, actual synthetic error counts, disagreement and incomplete workflow tracked in summary. Five of six gates pass.

## Verification and cost

64 databases; 9,984 dispatched units; 159,872 event attempts independently reconstructed and audited. Equal budget exactly 156 per arm. All stale results blocked; all four mutation classes (changed scope, repeated charge, wrong vote, stale effect) plus publication and agreement corruptions rejected. Each of 12 real child-process exit trials before/after commit in dispatch or agreement completion recovered exactly once. No operating system or distributed crash guarantee. Full receipt byte-identical repeat; actual SQL table projections matched independent reducer in both runs. 
- Candidate 46.949s wall / 46.216s parent CPU / 26,824KiB peak parent RSS; repeat 44.627s / 43.981s / 27,340KiB. Database bytes ~.98–1.03 MB per arm, including local event receipts. Child CPU/RSS not included, elapsed inclusive. Independent audit 4.092s / 50,052KiB. No inference, human review cost, remote charges or wall power. 
- 130 repository tests passed after regenerating the generated scoreboard to account for three added paper records (initial suite failed only on stale scoreboard, not candidate/audit).

## Run

```sh
python tools/async_review_experiment.py run PREPARED SCORES OUT
python tools/async_review_experiment.py run PREPARED SCORES REPEAT
python tools/async_review_audit.py PREPARED SCORES OUT REPEAT
python -m unittest discover -s tests -q
```

Next: evaluate actual published multi-provider review score traces on separate venues; compare simple single-model ranking and selective second opinions at matched call counts. A valid approval is not proof of semantic truth.
