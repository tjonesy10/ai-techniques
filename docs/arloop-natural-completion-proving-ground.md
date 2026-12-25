# X43: fresh base-model arithmetic completion diagnostic

X42 both models used constant digits at shallow depth and copied the
first operand at trained depth on an instruction-like prompt. Test
whether a simpler continuation format avoids these shortcuts on **new**
expressions. Twelve distinct authored cases, four single-operation,
four precedence, four nested. Gold always a single digit; no overlap
with X42 strings. Compare bare infix equation ending in "= " with
the same equation preceded by three fixed worked examples, no
explanation or answer cue. The demonstrations have no target expression.
No tuning after model outputs. Tokenization-only preflight verified digit
boundaries and independent AST gold before preregistration.

Reuse exact X42 scorer and pinned artifacts, uncached 1/2/3 passes,
4 CPU threads, BF16. Raw arm = bare; structured arm = fixed few-shot
format (not parenthesis intervention). 12 × 2 formats × 3 depths × 2
models = 144 calls. Counterbalance arms as X42. Separate exact baseline
12/12, majority-digit 2/12, global next token and digit-constrained
selection, complete per-case records. Accuracy and all forward time,
seconds/correct, cold load, RSS, prompt tokens; count all failed forwards
and do not calculate per-success ratio for zero successes. Both quality
and resources matter. Note different prompt lengths, not a matched FLOP
comparison between formats. No energy inference; no paid calls or actual
actions. Five deliberate receipt corruptions must be rejected.

Acceptance: 144 complete consistent receipts, all 5 corruptions
rejected, exact oracle 12/12; evaluate whether each arm beats majority
and copy baselines, whether added loops/examples improve paired outcomes
rather than add time. No claim of external generalization, no broad
paper replication. Stop 180 seconds per checkpoint. No further tweaks
to this family after results; move to other workloads and types.
