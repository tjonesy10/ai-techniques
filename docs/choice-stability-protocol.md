# X342: Answer stability under a substantive permutation and an abstention choice

[Second Guess review](uncertainty-stability-and-deferral.md) motivates a controlled test of whether an extra refusal choice buys anything beyond simple reordering. Neither stability nor calibrated confidence is independent evidence of truth.

Use SHA-pinned OpenBookQA 500 public main-test labels and additional-test text as in [X272](openbook-evidence-models.md). Reconstruct and exclude all 24+12+8+36 selected IDs from X272–275, and normalized question duplicates. New salted order, first 16 eligible cases with four distinct options, no preexisting UNKNOWN option and question+answers <=500 UTF-8 bytes. Do not read reference answers during prompt selection. All cases answerable per source; cannot assess correct abstention on genuinely unanswerable tasks. Same public dataset, lab-new subset, unknown pretraining exposure. No source text redistributed; IDs, original option-letter mapping and hashes only.

Three independent prompts for every question: base (salt-shuffled substantive order), perm (cyclic nonzero shift of base order), aug (same perm ordering plus an inserted "Cannot be determined" choice, salted insertion position). All use identical prompt instruction, question and substantive text; position and number of options vary. Compare by original semantic choice ID rather than response letter. Native greedy and max-logit restricted A-D or A-E readout from same actual forward; unknown distinct from invalid. The new capacity-checked probe records all five max label logits (E not allowed in four-choice readout) and full-vocab normalizer. 48 forwards per backend, Dory 1-loop and Inkling 3-loop pinned local CPU, six threads, 1024 token capacity; every input preflight before inference. Native token parse exact single letter after whitespace trim. No free-form answer claim.

Report standalone base, permutation, augmentation and three two-call policies: base+perm, base+aug, perm+aug. A stable policy releases only the same non-HOLD semantic answer in both readouts, otherwise HOLD (including invalid pair). Count correct, wrong, hold, invalid, accepted precision, discarded original correct, composite wrong released + correctly answered original held or invalid; for perm+aug use perm as original. Report CPU & tokens for every call in each policy and CPU per correct. Inference CPU includes scan, independent context and prefill; full process includes load and preflight. Do not treat shared measured forwards across alternative policies as free. No energy claim.

Six preregistered gates per backend for restricted base+aug: keep >=80% original correct, >=4/16 correct, at least two fewer wrong releases, composite risk count at least two below base, strictly lower composite than base+perm, case CPU <=2.5× base. Test all gates without tuning, include native and all controls. Accepted precision alone can reward excessive holds. Audit independent official label mapping, exact prompt hashes, 96 actual readouts and 480 logits; deliberately corrupt one copied receipt row and confirm rejection. No certification of real actions or paid compute.

```bash
python -m tools.x342_choice_stability --source /tmp/x342-source --output /tmp/x342 --prepare-only
python -m tools.x342_choice_stability --source /tmp/x342-source --output /tmp/x342 --workspace /path/to/models --backend dory1
# repeat with inkling3, then:
python -m tools.x342_choice_stability --source /tmp/x342-source --output /tmp/x342 --score
python -m tools.x342_choice_stability --source /tmp/x342-source --output /tmp/x342 --audit
```
