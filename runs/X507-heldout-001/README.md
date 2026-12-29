# X507: publisher-disjoint typed calculator decision head

**Outcome: 2/6 frozen gates, no adoption.** A 32,776-byte fitted candidate head won ten additional top-ranked programs over the operation-only classifier, but its confidence did not transfer to the two unseen source groups. Treat this as bounded supervised program selection, not a pretrained weight edit, general reasoning, or verification of intended arithmetic.

## Reproduction

Source and eligibility: [frozen protocol](../../docs/typed-calculation-ranking-protocol.md); source-manifest SHA-bound to ASDiv publisher XML at commit 55790e5270bb91ccfa5053194b25732534696b50, SHA256 ef8904068482919ac48c8eeaaf6df344b8a308ba66d048c2d4d87eab82dc4929. Source noncommercial; no source wording or fitted parameters republished. Download locally:

```sh
curl -fLsS https://raw.githubusercontent.com/chaochun/nlu-asdiv-dataset/55790e5270bb91ccfa5053194b25732534696b50/dataset/ASDiv.xml -o /tmp/asdiv.xml
# Install requirements.txt in a local research environment.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x507_rank.py prepare /tmp/asdiv.xml
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x507_rank.py run /tmp/asdiv.xml
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x507_rank.py repeat /tmp/asdiv.xml
python tools/x507_verify.py /tmp/asdiv.xml
```

Frozen on remote main at 2e1d112ed5f53d504060ae8a25f91d156b3cb307 before fit/heldout scoring. 613 exact masked-template groups: 304 fit, 39 tune, 83 calibration, 187 test. Excluded X506 source IDs and templates. Heldout publisher metadata: CommonCoreSheets 118, MathPlayground 69; no heldout publisher in fit/tune/cal. No claim of paraphrase or underlying author independence. Actual word/word-pair feature implementation uses binary presence rather than raw repeated counts; both learned arms use same hashed global features. Candidate head uses additional slot/role features. Both inventory encodings map to canonical source numeral slots before execution; this is structural display-order invariance, **not** two independent language-model inferences.

## Results

| Arm | Exact programs / 187 | Wrong executable | Inference CPU s | CPU s / exact |
|---|---:|---:|---:|---:|
| X506 lexical rules | 86 | 91 | .001476 | .00001717 |
| Operation-only classifier | 106 | 81 | .006535 | .00006165 |
| Full typed candidate head | 116 | 71 | .053640 | .00046242 |

Numeric and exact program counts coincided in this cohort. +5.35pp versus operation classifier; paired 2,000-resample percentile 95% interval −3.21 to +13.38pp, not statistically persuasive. Candidate head 7.50x classifier CPU/correct. Tune accuracy C=.1/1/10: 25/28/27 of 39, select C=1. Fit/tune .127119 CPU s, calibration .018227 s, baseline fit .023051 s; source parse .090374 s; common receipt construction .006678 s, primary measured process region .343357 s, peak RSS 196,464 KiB. Primary region excludes Python imports, source download, repeat and independent audit; separate whole process timings below. Full repeated process including imports, refitting and scoring measured 1.804 CPU s / 1.812 wall s; independent audit .119 CPU s / .120 wall s (cumulative child-process high water 196,864 KiB). Primary outcome timestamp precedes these extra repeat/audit checks. No power measurement.

Source strata: CommonCoreSheets 77/118 vs 69/118; MathPlayground 39/69 vs 37/69. Distractors are the binding bottleneck: with two distinct numbers 111/165 exact (baseline 104), three numbers 5/17 (baseline 2), four numbers 0/5 (baseline 0). No five-number test case. 

## Calibration and clarification

90% nominal split-cal threshold .823396, no publisher-shift guarantee. 103 singleton sets: 77 exact, 26 wrong (25.24% error among singletons). 74 size-two and 10 size-three sets; 66 contain the gold and could succeed with a simulated correct publisher-program selection. 143/187 (76.47%) exact-or-oracle-choice, but 26 wrong automatic predictions violates safety. Hypothetical top-three choice contains gold 171/187 (91.44%); not answers produced by AI or real human confirmations. All 22 selected missing-inventory controls correctly identified by mechanically comparing all source numeral mentions with inventory, not real missing-world-fact detection. Four-numeral groups: all five wrong singleton, particularly harmful under shift. No deployment release policy.

## Independent audit and frozen gates

187 receipts independently source-recounted; 561 typed forward/reverse mappings checked, 748 invalid ID/source/program/exact mutations rejected. Repeat all 187 receipts exact. The verifier checks calculation and source labels, not correctness of benchmark prose. Training parameters not exported. 
1. Source and partition admission, receipt audit: pass.
2. >=5pp gain and CI lower bound >0: fail (gain met, interval crosses zero).
3. >=80% exact paired programs: fail (62.03%).
4. Zero wrong singleton, >=30% singleton coverage: fail (26 wrong).
5. >=70% exact/choice, zero missing predictions, zero wrong singleton: fail (26 wrong).
6. <=10x classifier inference CPU/correct: pass (7.50x).

Full pinned-dependency regression: 530 tests run, 529 passed, one optional Torch test skipped; corpus (4,423 records), preregistration, 61 pinned resources, internal links and whitespace validated.

**Next:** stop refining confidence based on this scored set. Compare a genuinely explicit operator/operand binding contract with a separate fresh source of narrated calculations (including enough distractor and reversed-order cases). For ambiguous texts, collect authoritative selection/provenance and test retention/recovery of unresolved candidate sets. No confidence-based automatic execution. Integrate the decision head only as a suggestion generator in the persistent worker after separate source-bound verification. 
