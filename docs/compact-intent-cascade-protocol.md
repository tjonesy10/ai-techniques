# X557: qualify selective neural recovery, not force a more expensive model

X556 found a competent frozen NLI model but cheap lexical intent classification
won. Test a lexical-first selective route on previously unscored SNIPS
validation records. The X556 loader already inspected membership; this is a
retrospective disjoint cohort, not secret or independently collected.
Reuse the exact X556 pins, training 140 and frozen classifier recipe;
exclude all X556 scored validation IDs. Select 50 per class from residual
eligible SNIPS validation by SHA256("X557|"+normalized text).
Include 50 explicitly unrelated external controls: CLINC150
[OOS evaluation repository](https://github.com/clinc/oos-eval/tree/828f8093932c8fe6ca7936c3d2e52903b1c523de)
(CC BY 3.0), data/data_full.json git blob
7a7b26c5f2dfbbf213f3e67d2dd0727e1af545aa and LICENSE
1a16e05564d2aaa880bbe9e506a0a0226d8742cc. Use test split labels
freeze_account, pin_change, bill_balance, report_fraud, order_checks
(10 each, same hash sorting; deduplicate across SNIPS and selected controls).
These are unrelated banking intents, not a representative open world.
Source and attribution retained; no tool actions.

Fit character TF-IDF 2–5 grams plus logistic C4, same 140 labels.
On training only, 7-fold stratified cross-validation (shuffle seed 557),
compute top-one minus top-two decision margin. Freeze threshold at
the 28th smallest of 140 OOF margins (20th percentile order statistic).
No labels used for route decision on new cohort. Compare:
1. lexical always proposes;
2. lexical selective holds below threshold;
3. cascade: lexical above threshold; otherwise run actual native NLI for
   all seven hypotheses, accept only if top score >=0 and top margin >=1,
   else hold;
4. full native NLI with same absolute and margin gates and ungated
   accuracy separately. Same pinned CPU model, batch32, four threads.
If threshold selects none, no cascade model forwards. All raw rows
and margins audited; low lexical margin is not proof of out-of-catalog,
and high confidence never authorizes an actual operation.

Report in-scope correct, wrong, held; OOS incorrect proposals and holds;
cascade correct recoveries versus selective lexical, corrections and
regressions versus always lexical, actual route count. Time complete
lexical training plus OOF + test, model digest and load, actual selective
and full forward separately; charge model setup to both neural arms,
not lexical. Separate source integrity overhead common, no made-up
energy or hardware claim. Measure combined peak RSS and real wall.
Two processes independently repeat; checker reconstructs source membership,
routing and metrics from raw scores; adversarial receipt fields mutated
to alternate dispositions. Six integrity gates: pin checks, 140/350/50
distinct disjoint examples, actual routed forwards exactly 7 per selected,
same decisions and scores within 1e-5 across replays, independent audit,
mutants detected. Adoption requires cascade >= always lexical correct,
at least 3 more correct than selective lexical, <= selective lexical's
OOS false proposals, <= selective lexical wrong in-scope plus 2, and
<=2x always lexical CPU/correct including setup. Stop each process 300s.
No weight surgery or more threshold tuning if adoption fails.
