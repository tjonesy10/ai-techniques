# X557 — selective neural recovery improves coverage at a high cost

[Protocol](../../docs/compact-intent-cascade-protocol.md) frozen on main
at `3fbde6449f7d115095f2e48d6fdd3bef94a58e40` before scoring. Same
140 training utterances as X556, 350 disjoint formerly unscored CC0
SNIPS validation utterances and 50 deliberately unrelated banking
controls. SNIPS membership was inspected previously; no pristine or
pretraining-contamination-free claim. External controls from CLINC150
test subset, attribution: Larson et al., [An Evaluation Dataset for
Intent Classification and Out-of-Scope Prediction](https://aclanthology.org/D19-1131/),
EMNLP-IJCNLP 2019, [CC BY 3.0](https://github.com/clinc/oos-eval/blob/828f8093932c8fe6ca7936c3d2e52903b1c523de/LICENSE).
Only selected source texts/labels are included in the receipts; no
modification to these utterances. The controls are CLINC's in-catalog
banking intents, deliberately out of scope for our seven-class SNIPS
catalog, not CLINC's own OOS split or a representative open-world sample.

Each replay fits the original lexical classifier with seven-fold
out-of-fold training-only margin calibration (threshold 0.695412569);
routes 96 of 400 items, 47 in-catalog and 49 banking controls. The
native frozen DeBERTa NLI model actually scores all seven hypotheses
on each routed item (672 forwards) and separately all 400 items
(2,800 forwards). It accepts only absolute score >=0 and margin >=1.
No weight edit. Both replays yield identical decisions and scores.

| Arm | In-catalog correct | Wrong | Hold | Banking false proposals | Banking hold |
|---|---:|---:|---:|---:|---:|
| Lexical always | 337 | 13 | 0 | 50 | 0 |
| Lexical selective | 302 | 1 | 47 | 1 | 49 |
| Selective NLI cascade | 330 | 5 | 15 | 1 | 49 |
| Full NLI gated | 246 | 11 | 93 | 0 | 50 |
| Full NLI ungated | 296 | 54 | 0 | 50 | 0 |

The cascade recovers 28 valid proposals versus selective lexical;
compared with always lexical it corrects five mistakes but loses
12 correct decisions to holds or wrong alternatives. Cheap abstention
is useful: selective lexical holds 49/50 banking requests and makes
only one in-catalog wrong proposal at 302/350 correct. Neither high
confidence nor score agreement grants authority; one high-margin
banking proposal escaped the gate. The cascade does not fix it.

| Arm | CPU seconds per correct, replay A / B |
|---|---:|
| Always lexical | .002835 / .002801 |
| Selective lexical | .003163 / .003126 |
| Cascade | .096854 / .100800 |
| Full gated NLI | .518222 / .515068 |

Source intake is included in every arm; full lexical training and
OOF calibration included in both lexical arms (always lexical itself
does not require OOF, so this favors the cascade comparison).
Model digest and cold load plus actual corresponding forwards
included in both neural arms; no model load charged to lexical.
Cascade uses roughly 34–36x more CPU per correct than always lexical;
it is cheaper than the fully neural arm but fails three of five
adoption gates in both replays. Actual full experiment wall 42.897
and 42.938 s, CPU 159.608 and 159.610 s, combined peak RSS
618080 and 682640 KiB (not standalone arm RSS). Download, dependency
installation and audit excluded; no measured energy or production
cost. Six integrity gates pass: pins, cohort isolation, observed
forward count, exact replay, independent source/score arithmetic and
28,000 deliberately incorrect claimed-disposition mutations detected.
This audit checks recorded calculations, not semantic model truth.

## Reproduction and next action

Use pinned source/model files from X556 and this protocol, saving
CLINC data/data_full.json as clinc.json and LICENSE as clinc-license
in ASSET_ROOT. Install repository requirements, no remote model code.
Separate subprocesses:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x557_cascade.py ASSET_ROOT a.json
python3 tools/x557_cascade.py ASSET_ROOT b.json
python3 tools/audit_x557.py ASSET_ROOT a.json b.json
python3 -m unittest discover -s tests -p test_x557_cascade.py -v
```

Raw exact receipt SHA256 values accompany the gzip -n files.
Keep selective lexical as an advisory shortlist for bounded catalog
tasks, but reject this neural cascade for adoption; no further threshold
search on these rows or weight surgery. Next integrate a typed
catalog-membership/authority contract in a durable worker on a genuinely
different held-out workflow: measure cheap abstention, independent task
authorization and correct work, rather than optimize these intent scores.

Full suite: 659 tests, 658 passed and one skipped. Corpus,
resource pins, preregistration, generated findings/frontier/site,
Markdown links and whitespace checks passed before publication.
