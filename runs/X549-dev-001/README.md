# X549: exact reference candidate selection, independent GAP annotations

[Preregistered protocol](../../docs/candidate-reference-binding.md); frozen before scoring at commit 3a461f3420ad20cd63a393981f00d43ec696a64c. [Machine-readable metrics](result.json).

Google GAP official development/test, pinned publisher commit 83135f26025cdd705c04f77e940d0c9201116b80. All 2,000 fit and 2,000 test rows passed source span audits; no exact URL/normalized-text overlap; 1,825 test pages, 1,773 exactly one correct reference and 227 neither. Candidate spans are supplied by the dataset, unlike the official end-to-end benchmark; no mention detection or official benchmark comparability claim. No pretrained model was run.

| Arm | Exact singleton correct / 2,000 | Pair F1 | Guard correct / wrong / hold | Inference CPU s (forward / reverse) |
|---|---:|---:|---:|---:|
| Closest | 888 | .471 | 0 / 0 / 2000 | .0027 / .0015 |
| Closest preceding | 843 | .447 | 0 / 0 / 2000 | .0016 / .0018 |
| Shared geometry | 1,157 | .613 | 0 / 0 / 2000 | .111 / .100 |
| Shared lexical | 1,301 | .690 | 162 / 19 / 1819 | .517 / .497 |

Lexical improves forced exact accuracy by 7.2 percentage points (URL-group paired bootstrap 95% interval +4.83 to +9.58 pp) but its pair Brier score worsens (.2341 to .2423). Even the fixed .9/.1 score guard produces 19 wrong of 181 singleton proposals. Forced-accuracy gender strata: geometry 603/1000 masculine, 554/1000 feminine; lexical 646/1000 and 655/1000; one benchmark only, no general fairness claim. Candidate reversal and replay reversal reproduce all mapped output and rounded score digests. Independent scalar sigmoid audit agrees with 8,000 inferred candidate scores per replay; exact UTF-8 source offsets checked by codepoint slicing and separate byte walk. All six integrity gates pass. Adoption 2/4: gain and interval pass; guard and cost fail (lexical CPU/correct 4.15x and 4.42x geometry).

Both trained heads have 32,776 bytes of FP64 coefficients/intercept, not the complete process. Fit CPU .106/.547 s, common source setup .220 s, full replay CPU .822/.813 s, peak RSS 197,828 KiB. CPU only, one BLAS/OpenMP thread, pinned repo requirements; no energy measurement. Timing excludes download, interpreter import, bootstrap audit from per-arm CPU. No raw examples or source text republished.

Reproduce:
```sh
git clone https://github.com/google-research-datasets/gap-coreference /tmp/x549-gap
git -C /tmp/x549-gap checkout 83135f26025cdd705c04f77e940d0c9201116b80
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x549_reference_binding /tmp/x549-gap /tmp/x549-result.json
python3 -m unittest tests.test_x549_reference_binding
```

Do not deploy or tune this lexical classifier further on GAP test. The result isolates candidate-selection competence from exact evidence retention: a cheap shared head is symmetric and improves forced ranking, but confidence is not authority. Next test an independently qualified actual small language model or targeted clarification on a distinct source with explicit candidate offsets; use the existing exact source receipt runtime only after reference binding is established.

Repository verification: 634 unit tests run (633 passed, one skipped); corpus 4,639 records, 61 Hugging Face resource pins, preregistration, derived findings/frontier/site, internal links and diff whitespace checks passed.
