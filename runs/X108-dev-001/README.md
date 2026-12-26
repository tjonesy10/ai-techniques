# X108: actual next-token teacher distillation on student prefixes

**Registered gate failed.** A compatible 361.8M teacher had 0/72 exact ordered action pair plus terminal S, with 0/72 terminal stops. Teacher-on scored 0/72 versus teacher-off 0/72 and direct-on 2/72. This is a test of restricted token distillation from these particular checkpoints, not a claim that a weak teacher falsifies strong-teacher OPD. The teacher competence and label quality matter before student adaptation.

## Design

[Protocol](../../docs/tiny-token-distillation-experiment.md), [registration](preregistration.json), [templates](templates.json). Exact [135M student assets](../X106-dev-001/assets.json) and [360M teacher assets](assets.json). HuggingFaceTB SmolLM2-360M-Instruct, Apache-2.0, 361,821,120 actual params; student 134,515,008 params. Identical tokenizer SHA256 9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c, all nine leading-space code tokens identical. Standard local Llama implementations, no remote code. First two constrained positions A-H, third A-H/S. Exactly two requested transformations followed by S; 40 support composition groups × two templates (80), held-out 24 × three paraphrased templates (72). The gold sequence is required, not equivalent function. Both training and evaluation force A-H first two, so premature stop is structurally impossible. Third-token stop is evaluated strictly; no free-form generation or unbounded horizon, no actual external operation.

Same fixed 460,800 trainable parameter LoRA, 1,843,200 bytes, rank8, 2 epochs, 240 contexts per arm, 60 optimizer batches, one seed. Teacher-off and teacher-on use actual eight/nine next-token teacher soft targets and forward CE (equivalent to forward KL up to entropy), teacher-on contexts derived from sampled original student first/second outputs. Single frozen-student on-policy collection, not repeatedly updated online. Matched 240 teacher contexts per soft-target arm; duplicate first prompts independently scored. Direct-on uses exact next desired position even if student prefix wrong, not assumed recoverable action trajectory. No evaluation-label training.

## Results

| Arm | First correct | Second correct | Pair correct | S at third | Strict correct /72 | Teacher contexts | Fit s | Test score s | Attributed total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| student | 8 | 2 | 0 | 0 | 0 | 0 | 0.000 | 15.886 | 16.170 |
| teacher | 9 | 0 | 0 | 0 | 0 | 0 | 0.000 | 30.709 | 31.669 |
| direct-gold | 14 | 7 | 1 | 72 | 1 | 0 | 45.963 | 8.569 | 55.171 |
| direct-on | 16 | 15 | 2 | 72 | 2 | 0 | 59.393 | 14.496 | 85.083 |
| teacher-off | 4 | 4 | 0 | 0 | 0 | 240 | 103.059 | 16.039 | 147.351 |
| teacher-on | 2 | 4 | 0 | 0 | 0 | 240 | 79.828 | 15.657 | 132.760 |

Primary teacher-on difference vs off 0.00pp (target +10pp), vs direct-on -2.78pp (target +5pp), third stop 0.00% (target >=90%). Teacher's own test performance is a critical confound; teacher distributions on 80 support endings chose S at 11/80 gold prefixes and 1/80 on-student prefixes (descriptive). 149/240 student-prefix contexts differ from gold, measured—not inferred from distillation labels. Superior teacher quality is not established here. Direct labels can teach a terminal action but composition performance remains poor. No broad or long-term retention result.

## Verification and resources

Student sampling 10.441s, independent teacher scoring gold-prefix 26.695s (17,616 tokens) and on-prefix 25.268s (17,616 tokens), teacher load 0.960s. Entire candidate 464.753s internal; shell 469.410s including imports, peak 2,596,620 KiB. Attributed total adds model setup, training, evaluation and specifically attributed collection/teacher load/teacher prefix inference for that arm, excludes digest/repeat overhead and shared work not explicitly timed. All costs captured in full shell total; per strict outcome null when zero. Estimated amortized 100 and 10,000 requests in [summary](summary.json), not measured production workloads. No teacher pretraining, hardware energy, human review or dollar costs measured. Full candidate includes unsuccessful predictions.

[Independent audit](audit.json) checked 432 test sequences, 480 teacher context receipts, 16,080 values, student sampled prefixes and distinct composition groups, eight corruption controls, 0.101s. Frozen student/teacher tokenizer compatibility and final restricted vs vocabulary head parity (0.00e+00/0.00e+00). Frozen LoRA weight digests unchanged before and after; adapter digest changed. Same-model first-six diagnostic repeated (different batch shape may differ numerically), not a second independent trained model:
- direct-gold: stop/sequence labels equal on first-six repeat=True; max logit difference 7.63e-06, 0.765s.
- direct-on: stop/sequence labels equal on first-six repeat=True; max logit difference 1.05e-05, 1.319s.
- teacher-off: stop/sequence labels equal on first-six repeat=True; max logit difference 5.72e-06, 1.394s.
- teacher-on: stop/sequence labels equal on first-six repeat=True; max logit difference 9.54e-06, 1.359s.
See compressed [receipt](receipt.json.gz.b64), SHA256 `1339848b711466cf95e9deb964b82354c556de5364310274d81b85e8d66149d8`. No general proof of teacher student capability, no full-vocabulary or iterative OPD, no broader instruction-calling/stop guarantee.

Reproduce with X106 [runtime](../X106-dev-001/runtime-freeze.txt) and both pinned assets:
```sh
python runs/X106-dev-001/fetch_assets.py /tmp/x106-model
python runs/X108-dev-001/fetch_assets.py /tmp/x108-teacher
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python -m tools.tiny_token_distillation /tmp/x106-model /tmp/x108-teacher /tmp/x108-receipt.json
python tools/tiny_token_distillation_audit.py /tmp/x108-receipt.json /tmp/x108-audit.json
```

## Next

Before teacher-student work require verified teacher competence (including stopping) on a separate development set. Test a larger compatible competent teacher or exact symbolic action-label generator, but never mix up action correction and true token-logit distillation. Use a new held-out natural-language corpus and multiple seeds with fixed training recipe; avoid spending teacher compute when deterministic labels or cheaper text specialists work better. For X107, investigate discriminating observations rather than simply more candidate guesses. X100 rare-factor recovery is separately frozen.
