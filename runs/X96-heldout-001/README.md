# X96: external normalized-group SMS sparse distillation

**Registered gate failed.** Registered gate failed: clean balanced accuracy distilled 95.52% vs direct 95.17% (+0.35pp, <1pp required), smoothing 94.46%, teacher 95.91%. Exactly one additional correct test message, zero paired losses; digit-masked decisions tie direct. Distill and direct same 16,392-byte weights and ~7.30 vs 7.13ms full-batch clean feature+inference; teacher 327,688 bytes and ~77.15ms. Distill confidence gate improves accepted accuracy (99.64 vs 99.44%) but lowers coverage (70.36 vs 75.11%) and worsens Brier (.02675 vs .02439); not matched coverage. Teacher+cache adds .546s before small fit, no meaningful demonstrated improvement. Prefer direct small specialist for this single task unless the teacher’s lower ham false positives or higher high-confidence coverage justify its cost. X77 broader pinned-LM comparison remains open.

Source: Almeida, T. & Hidalgo, J. (2011), [SMS Spam Collection](https://doi.org/10.24432/C5CC84), UCI Machine Learning Repository, listed CC BY 4.0. Source member and archive hashes, exact partition and model specification in [frozen protocol](../../docs/sparse-text-distillation-proving-ground.md). The 5,574 source messages were grouped into 5,100 normalized text groups, split 4,393 training rows / 1,181 test rows (3,787/606 and 1,040/141 ham/spam respectively), 4,035/1,065 groups, zero conflicting labels and zero group overlap. No raw message content redistributed.

| Arm | Clean balanced accuracy | Masked balanced accuracy | Clean ham FPR | Confidence coverage (.9) | Clean Brier | Weights (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| majority | 50.00% | 50.00% | 0.00% | 100.00% | 0.11939 | n/a |
| teacher | 95.91% | 94.84% | 0.38% | 88.40% | 0.01284 | 327688 |
| hard | 95.17% | 94.81% | 1.15% | 75.11% | 0.02439 | 16392 |
| smooth | 94.46% | 93.75% | 1.15% | 52.07% | 0.03144 | 16392 |
| distill | 95.52% | 94.81% | 1.15% | 70.36% | 0.02675 | 16392 |

The student missed 11 spam messages versus direct's 12, with 12 ham false positives either way. Teacher missed 11 and had four ham false positives. At the predefined confidence gate, teacher accepted 88.40%, distill 70.36%, direct 75.11%. Accepted accuracy is conditional on coverage, not a replacement for balanced accuracy. On the digit-masked copy, the two student policies tie on every decision according to paired wins/losses (0/0). Digit masking may alter meaning; not independent external replication.

## Cost and verification

Median warm clean test batch (1,181 rows), hashing included: teacher 77.15ms, direct 7.13ms, distilled 7.30ms. Fit time teacher .237s, rich features .308s, target cache .0007s, small features .026s, direct .027s, distill .029s. Parameter bytes measured from NumPy float64 arrays: 327,688 vs 16,392 (~20x). Timings exclude deployment, no energy. Candidate 3.351s, independent audit 4.285s, repeat 3.630s; cumulative peak child RSS 189,112 KiB. Direct is similarly cheap and uses less training work; the tiny quality difference is not the preregistered improvement.

Independent sparse dot-product audit reconstructed group hash partition and checked 9,448 probabilities, class and gate metrics, class weights and gradient max <1e-7 across all fits; five corruptions rejected. Candidate receipt repeat byte-identical SHA256 `64a3f73d28a1d6979b359ba7cd4387c11f929cebad1ee67dd75fcbc864c64180`. Shared sklearn hashing; no independent refit of optimizer.

## Reproduce

Registration `541270a1c33ef3d9b149f17db44314d35a83f991`, frozen implementation `c601b94da09470fde55327506b58a740a75c13b8` preceded test. Download source as described in protocol, then:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/sparse_text_distill.py /tmp/sms-source.zip /tmp/x96-receipt.json /tmp/x96-timing.json
python tools/sparse_text_distill_audit.py /tmp/sms-source.zip /tmp/x96-receipt.json
cat runs/X96-heldout-001/receipt.part*.gz.b64 | base64 -d | gzip -d > /tmp/x96-original.json
cmp /tmp/x96-original.json /tmp/x96-receipt.json
```

## Scope and next step

One historical public SMS collection, custom normalized group split rather than publisher test; no verified near-duplicate or source separation. Digit masking diagnostic uses the same messages and may alter meaning. One deterministic fit per arm, no uncertainty interval or second corpus. Teacher richer sparse features, not LLM or DistilBERT; T=1 mixed labels, no generative teacher. Fixed thresholds and class-balanced fit. CPU timings include feature hashing but not deployment overhead/human review; parameter payload excludes runtime and feature workspace. Source SMS text not redistributed; receipt only model parameters, row indices, labels and output scores. No energy or actual spam deployment. Next compare pinned pretrained student/teacher or second external language task without tuning this test. Do not treat this sparse-linear result as closing the full X77 model comparison.
