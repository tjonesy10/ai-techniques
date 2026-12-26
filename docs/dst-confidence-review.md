# Dialogue state tracking: confidence is not correctness

Primary source: Yi-Jyun Sun et al., [Confidence Estimation for LLM-Based
Dialogue State Tracking](https://arxiv.org/abs/2409.09629v2), 21 September
2024 revision. Reviewed §§3–5, Tables 1–4 and limitations/future work
through alphaXiv raw PDF. [Author-linked code](https://github.com/jennycs0830/Confidence_Score_DST)
identified by alphaXiv; not inspected or executed. This is older foundational
evidence for the existing admission bottleneck, not a recent frontier claim.

The paper combines generated slot/value token probabilities, teacher-forced
mean token log-probability, and verbal confidence via a validation-fitted
linear regression. Self-probing asks the same model to rate each proposed
pair, either in one turn-level call or separate slot-level calls. Open
models are Llama3-8B and Mistral-7B with 8-bit quantization, including
LoRA variants; MultiWOZ 2.2 test contains 999 dialogues and 7,368 turns.
Training targets for verbal confidence were model-assessed difficulty
mapped to numerical ranges, not observed calibrated correctness.
AUC evaluates discrimination; ECE evaluates binned calibration. Neither
establishes a specified precision at meaningful release coverage.

Table 3, Llama3-8B and GPT-4:

| Condition | JGA (%) | Softmax AUC / ECE | Combined AUC / ECE |
|---|---:|---:|---:|
| Base zero-shot, no probe | 14.7 | .624 / .164 | .655 / .032 |
| Tuned zero-shot, no probe | 44.6 | .722 / .164 | .725 / .018 |
| Tuned zero-shot, turn probe | 44.6 | .682 / .113 | .687 / .053 |
| Tuned few-shot, no probe | 35.8 | .749 / .168 | .752 / .016 |
| Tuned few-shot, slot probe | 35.8 | .763 / .167 | .766 / .018 |

GPT-4 JGA 36.1 zero-shot and 40.8 few-shot; best verbalized AUC
.542/.541 respectively (turn probe), ECE .303/.324. Tuned zero-shot
verbalized confidence alone has AUC .506 without probing. Self-probing
can improve some settings but can also degrade discrimination or ECE;
the strongest tuned zero-shot result needs no probe. The large drop in
ECE relative to plain softmax is **not** a large gain in ranking:
.722→.725 AUC. Table 4 supports this distinction with correlations.
The paper calls turn probing more efficient than separate slot probing
but provides no direct CPU/token/latency comparison of these variants.
No action success, calibrated precision/recall at an operational gate,
held-out SGD transfer or independent semantic verification demonstrated.

## Design implication for Dory and Inkling

X293 compares option-order agreement; X294 trains a cheap correctness
head on out-of-fold candidate proposals. Neither currently records the
model's restricted top-option margin. A prospective probe should retain
same-forward unrestricted and A–D logits, restricted entropy and
top-1/top-2 margin, without extra model calls. Compare both-order
agreement, one-forward raw margin, calibrated margin and an optional
second-forward verifier on **separately selected calibration and test
dialogues**. Fit thresholds on calibration only, require minimum release
coverage and fixed precision; separately count wrong non-supported
releases. Compare actual CPU and accepted outcomes, not AUC alone.
A high-confidence or self-agreed proposal is never authorization. This is
a proposed experiment, not evidence that score features work with our
quantized checkpoints. Do not retroactively tune against X293 outcomes.
