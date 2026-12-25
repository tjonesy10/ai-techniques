# X86: adversarial replication of X31 RuleTaker grounded solver

Frozen before rerunning X31.

## Original claim

Ordinary 453/512 parseable, all 453 label matches, cheap solver completes all 453. Hard 512/512 source pairs determinate; cheap fully decides 354/512. Restricted hard text compiler matches labels on 512/512.

## Attacks

1. Re-fetch the pinned `allenai/language_fragments` files and rebuild the eight 128-row slices. Hashes must match `runs/X31-heldout-001/report.json`.
2. Check repeated IDs and whether any evaluation row appears in the excluded schema-inspection prefix.
3. Rerun the frozen evaluator and SymPy verifier.
4. Deterministic; repeat once.
5. Compare cheap complete decisions against the complete DPLL solver, including abstentions.

## Success threshold

`replicated` only if slice hashes and the headline parse/label/cheap-complete counts match the original README and report. A hash mismatch is `failed`. Count drift with the same qualitative conclusion is `partially`.
