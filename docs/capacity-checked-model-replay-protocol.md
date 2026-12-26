# X333: Capacity-checked replay of X331 observation cards

X331 completed Dory but Inkling returned corrupt output buffer with no logits. Tokenization-only diagnostic verified four of 24 frozen prompts exceed 512 tokens (first 526, maximum 573). Freeze a **new** implementation with 1024-token context for both backends and no input edits, no truncation, no changed constraints. Tokenize all 24 prompts before any forward with actual backend vocabulary; reject if any count is above 1024. Preflight and actual token counts must match exactly; archive only hashed IDs and counts. Model and runtime pins, CPU threads, candidate options, source hashes, lexical baseline, and same-logit native/restricted scoring otherwise match X331. The capacity-safe probe is separately versioned, not a silent edit of the frozen predecessor. Loading, tokenization, prefill and per-prompt allocation are included in process wall/CPU/RSS, case CPU excludes preflight (separately accounted in total).

Run both backends on the exact X331 manifest again, 48 forwards. Main evaluation is same paired card/full threshold and secondary selective policy as X331; prior Dory restricted results are known, so development retry, not a fresh held-out comparison. Report the number of identical tokens, native token digests and restricted choices for Dory between 512 and 1024, not required as a quality gate. New technical gates: each backend returns exactly 24 readouts, preflight matches all 48 forward counts, both process exit zero. If either fails, archive failure without fabricating missing readouts. Capacity checks are performed before inference, not after; compare known X331 overflow to new guarded capacity. No model training, cloud spending, power, or actual retail actions. Audit every choice and preflight count; corrupted copied row rejected.

```sh
python -m tools.x333_capacity_probe --source /tmp/tau2-retail --workspace /path/to/models --output /tmp/x333 --backend dory1
python -m tools.x333_capacity_probe --source /tmp/tau2-retail --workspace /path/to/models --output /tmp/x333 --backend inkling3
python -m tools.x333_capacity_probe --source /tmp/tau2-retail --output /tmp/x333 --score
python -m tools.x333_capacity_probe --source /tmp/tau2-retail --output /tmp/x333 --audit
```
