# X118: specialized extractive reader of longitudinal text

**Registered gates:** Old oracle 7/18 (both prior free generators 0/18); fresh oracle/retrieved 9/8 of20; gated retrieved 0 correct / 0 wrong / 20 abstain. Gates {'old_oracle': False, 'fresh_oracle': False, 'fresh_retrieved': True, 'fresh_gate': False}.

[Preregistered protocol](../../docs/extractive-memory-specialist-experiment.md); [registration](preregistration.json). Actual [DistilBERT QA model](https://huggingface.co/distilbert/distilbert-base-cased-distilled-squad/blob/564e9b582944a57a3e586bbb98fd6f0a4118db7f/README.md), Apache-2.0 and [pinned assets](assets.json). Reused 18 X114 cases only for comparison/calibration; fresh disjoint 20 selected by frozen SHA order from same public source. Favorable short extractive subset, conservative exact-string comparison, not official LongMemEval semantic scoring. No raw QA content in this repository.

| Split | Context | Correct | Wrong | Empty | Gold span present | Crude lexical correct | Gated correct | Gated wrong | Gated abstain |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| old (18) | oracle | 7 | 11 | 0 | 17 | 0 | 0 | 0 | 18 |
| old (18) | retrieved | 6 | 12 | 0 | 15 | 0 | 0 | 0 | 18 |
| old (18) | latest | 5 | 13 | 0 | 8 | 0 | 0 | 0 | 18 |
| old (18) | distractor | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 18 |
| fresh (20) | oracle | 9 | 11 | 0 | 20 | 0 | 0 | 0 | 20 |
| fresh (20) | retrieved | 8 | 12 | 0 | 18 | 0 | 0 | 0 | 20 |
| fresh (20) | latest | 4 | 16 | 0 | 10 | 0 | 0 | 0 | 20 |
| fresh (20) | distractor | 1 | 18 | 1 | 3 | 0 | 0 | 0 | 20 |

Calibrated gap threshold on reused retrieved cases: None. A null threshold denotes failed calibration and all abstentions, not an accuracy success. Full calibration grid: [{'threshold': 0.0, 'correct': 6, 'wrong': 12, 'eligible': False}, {'threshold': 0.5, 'correct': 3, 'wrong': 9, 'eligible': False}, {'threshold': 1.0, 'correct': 3, 'wrong': 8, 'eligible': False}, {'threshold': 2.0, 'correct': 2, 'wrong': 3, 'eligible': False}, {'threshold': 4.0, 'correct': 0, 'wrong': 0, 'eligible': False}, {'threshold': 8.0, 'correct': 0, 'wrong': 0, 'eligible': False}]. The SQuAD1 model is not trained as a no-answer detector. A score or span present in evidence does not establish that answer is current or semantically appropriate. The distractor arm strips annotated answer-session chunks after packing; the remaining text may still contain the answer or equivalent evidence.

## Breakdown

| Split | Context | Update correct | Temporal correct |
|---|---|---:|---:|
| old | oracle | 6/10 | 1/8 |
| old | retrieved | 6/10 | 0/8 |
| old | latest | 5/10 | 0/8 |
| old | distractor | 0/10 | 0/8 |
| fresh | oracle | 7/10 | 2/10 |
| fresh | retrieved | 7/10 | 1/10 |
| fresh | latest | 4/10 | 0/10 |
| fresh | distractor | 1/10 | 0/10 |

## Cost and repeat

Actual 65,192,450 parameters, checkpoint 260,782,156 B; candidate 62.870s shell, peak 3,120,976 KiB, source load 10.046s, QA setup 0.213s, shared context packing 3.285s, forward totals 39.991s, actual non-pad tokens 105,421. Unequal cohort and batching boundaries preclude claiming a direct end-to-end speed ratio to X114. CPU only, no watts.

Independent auditor reconstructed all 152 decisions, 621,443 scores, context/token/offset provenance, calibration, and six deliberate corruptions; 9.781s. Separate actual-model repeat on first two of each cohort: {'rows': 16, 'chunks': 96, 'proposals_match': True, 'max_abs_logit_delta': 0.0, 'within_1e-5': True, 'shell_s': 15.098, 'receipt_sha': 'c6892a35fe51cf493f4d8fddba05bb7b2d3aa30d82c0fef2b264ad31866bb8e2'}. [Aggregate receipt](summary.json).

Reproduce with Python 3.12, torch 2.8 CPU, Transformers 4.56 and pinned assets:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/extractive_memory_specialist.py SOURCE MODEL135 QA LOCAL_OUT
python tools/extractive_memory_specialist_audit.py SOURCE MODEL135 QA LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/extractive_memory_specialist.py SOURCE MODEL135 QA REPEAT_OUT --repeat
```

Regardless of the exact-span outcome, keep semantic identity and current-state truth verification distinct. An extractive specialist is a proposal generator, not an authority.
