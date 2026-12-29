# X459: observable behavior identification before weight compilation

[Protocol](../../docs/wsp-hidden-state-protocol.md), frozen main commit `92058924cefe9e94e72581489f737725183ab604` before execution. A resettable three-state binary Moore-machine hypothesis family and truthful last-bit queries, not a natural-language or real causal benchmark. The generator selects 24 distinct behaviors and independently samples 12 longer words each (6, 12, 24, 32 symbols), outside the query universe (0–5). No hidden state labels or table entries were provided to the learner; the reference evaluator retained them.

## Results

5,832 labeled tables collapse to 1,054 distinct observable behaviors. The independent product-state reachability audit confirms that all same-signature machines are truly behaviorally equivalent, not merely identical on the finite query set. Different latent labels are allowed.

| Policy | Queries | Symbols queried | Identified | Full correct | Wrong release | Hold | Unanimous prefix bits | Guess correct (no abstention) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| None | 0 | 0 | 0/24 | 0 | 0 | 288 | 0 | 0 |
| Passive eight | 192 | 789 | 0/24 | 0 | 0 | 288 | 89 | 58 |
| Active eight | 192 | 493 | 0/24 | 15 | 0 | 273 | 1,175 | 99 |
| Full active | 241 | 628 | 24/24 | 288 | 0 | 0 | 5,616 | 288 |

Eight return queries are insufficient to identify any sampled behavior; active probes improve coverage and query 37.5% fewer symbols at equal return count. Full active averages 10.04 queries, identifies all 24 and releases all 288 complete observable trajectories. This is a finite-family development result, not a guarantee from ten queries for arbitrary machines. Full 24-program neural compilation yields 864 exact controller traces (three dtypes, including EOS and two excess loops); output bits match the independent full trajectories. The independently verified latent states are those of each representative, not the teacher's arbitrary labels.

## Crucial negative controls

A four-state teacher counts three occurrences of action 1 before switching its output permanently to 1. An active learner restricted to three states **incorrectly certifies the all-zero behavior after 10 queries**. The shortest distinguishing witness is `111`: observed outputs 0001 vs predicted 0000. Checking all 63 query words leaves zero compatible three-state models. The wrong-oracle control likewise certifies an alternative distinguishable behavior (empty-word witness). Thus internal candidate uniqueness is not external validity. Require a separate family-adequacy / trusted evidence check before promoting the compiled skill; do not treat exact neural traces as evidence the learned assumptions hold.

## Cost and reproducibility

CPU only, NumPy 2.3.5, single BLAS thread. One run: 1.767 s CPU/wall, peak RSS 27,448 KiB. Bank construction 0.1830 CPU seconds once. Full active identification 0.00594 s over 24 instances (simulated zero-latency membership calls); direct representative execution 0.000630 s over 288 words. Compilation 0.00616 s and three-precision rollouts 0.81284 s, projection 0.02847 s; 2,837,520 aggregate dense bytes (72 artifacts). Neural recurrence alone is about 1,291x slower than one direct pass across the same words, or ~430x after dividing the three precision runs; measured cost includes full controller traces, not optimized fused inference. No neural efficiency claim. No wall power measurement, external services, training, or model calls.

Six frozen gates pass; 96 policy groups, 1,152 policy/test decisions and 864 controller digests independently audited. Two deliberate receipt corruptions rejected. Repeat fixtures and uncompressed receipts byte-identical, SHA256 `74b4c29bdbd1e2068492beea7479b643b94c50c6204a286e613f7d56b518eaa9`. Independent audit uses Python-only table enumeration, reachability and struct-packed traces, no model/compiler import. Compressed raw data retains every query, consistent candidate index list, consensus prefix, guess, verdict and actual numerical digest.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x459_wsp_hidden.py /tmp/x459
python3 tools/audit_x459_wsp_hidden.py /tmp/x459
python3 tools/audit_x459_wsp_hidden.py runs/X459-dev-001
python3 -m unittest discover -s tests -p test_wsp_hidden.py
```

Next: targeted falsification against expanded model families and deliberate source noise; distinguish hypothesis discrimination from validation. Preserve ambiguous results as hypotheses instead of writing them into weights. Compare with full exhaustive testing and charge longer probes.

Repository integrity: 3,924 ledger records, all preregistration/resource/link/derived-build validators pass; full unit suite 475 tests, 474 passed and one skipped. No third-party model executed.
