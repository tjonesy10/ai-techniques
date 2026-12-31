# X577: Dory binary discourse qualification

Test restricted next-token A/B at one and two loops, on exactly the
16 frozen X576 ALLamended development rows and both order-only views.
Rebuild prompts from pinned source/dictionary, compare the complete
cohort and prompt hashes before use. No 42D inference or gold, no
training, no weight or prompt changes. Use the reviewed X573 probe,
same checkpoint/runtime, identical threads and context settings.
Freeze before inference. Four batches of 16, timeout 600 seconds
per batch; no retries after partial results. No external compute.

Canonicalize choices by option order. Both views must be correct for
one accepted item. Report view accuracy, literal A frequency,
stable wrong and unstable choices; compare first-sense 14/16 and
lexical 9/16 controls admitted in X576. Fixed competence gate:
at least 12/16 AND two above best control (16/16). Count CPU,
wall time, child peak RSS, model restoration and probe build; no watts.
No held-out assessment or weight edit even if qualification passes.

Integrity gates: pinned prompt cohort and source, exact model/runtime
identity, 64 finite unique predictions, independently recomputed
canonical outcomes, swapped-order identity and deliberate missing,
duplicate, invalid-score and changed-prompt/receipt rejection. If
competence fails, stop this task and investigate separate fresh
rare-sense qualification or explicit typed clarification, not tuning.
