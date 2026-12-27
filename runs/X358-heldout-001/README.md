# X358: Probability learning from sampled outcomes

[Frozen protocol](../../docs/sampled-label-probability-learning-protocol.md) · [Case manifest](case-manifest.json) · [Report](report.json) · [Audit](audit.json)

Five independent source-generated training cohorts, nested 32/128/512/2,048 labels; 512 common held cases, each observed full and with novelty/validity hidden. Fits receive only observed categorical codes and sampled outcome labels, not exact posteriors. Explicit marginalization assumes empirical conditional factorization; comparison includes naive Bayes, global/type fitted prevalence, and exact type prior/oracle controls. No real review decisions, model weight or power measurements. Results below are means over five fits on one common held cohort, not five independent test cohorts.

| Labels | Regime | Model | Posterior MSE | Expected Brier | KL | Sample accuracy | Mean regret |
|---:|---|---|---:|---:|---:|---:|---:|
| 32 | full | exact_type | 0.14228 | 0.17176 | 0.41524 | 0.787 | 0.32760 |
| 32 | full | global | 0.14679 | 0.17627 | 0.42710 | 0.787 | 0.32692 |
| 32 | full | main | 0.09563 | 0.12511 | 0.28763 | 0.834 | 0.19100 |
| 32 | full | marginal_main | 0.09563 | 0.12511 | 0.28763 | 0.834 | 0.19100 |
| 32 | full | marginal_pair | 0.10390 | 0.13338 | 0.33400 | 0.832 | 0.20386 |
| 32 | full | nb | 0.08679 | 0.11627 | 0.26801 | 0.841 | 0.17416 |
| 32 | full | oracle | 0.00000 | 0.02948 | 0.00000 | 0.975 | 0.00000 |
| 32 | full | pair | 0.10390 | 0.13338 | 0.33400 | 0.832 | 0.20386 |
| 32 | full | type | 0.15975 | 0.18923 | 0.46112 | 0.751 | 0.34646 |
| 32 | hidden | exact_type | 0.09968 | 0.17577 | 0.29240 | 0.787 | 0.23246 |
| 32 | hidden | global | 0.10455 | 0.18064 | 0.30555 | 0.787 | 0.23963 |
| 32 | hidden | main | 0.06245 | 0.13853 | 0.19353 | 0.814 | 0.12220 |
| 32 | hidden | marginal_main | 0.06883 | 0.14491 | 0.21358 | 0.811 | 0.13570 |
| 32 | hidden | marginal_pair | 0.07745 | 0.15353 | 0.26433 | 0.809 | 0.14803 |
| 32 | hidden | nb | 0.05891 | 0.13499 | 0.18698 | 0.814 | 0.11438 |
| 32 | hidden | oracle | 0.00000 | 0.07608 | 0.00000 | 0.902 | 0.00000 |
| 32 | hidden | pair | 0.07291 | 0.14900 | 0.23946 | 0.805 | 0.14311 |
| 32 | hidden | type | 0.11637 | 0.19245 | 0.33625 | 0.751 | 0.25208 |
| 128 | full | exact_type | 0.14228 | 0.17176 | 0.41524 | 0.787 | 0.32760 |
| 128 | full | global | 0.14336 | 0.17284 | 0.41830 | 0.787 | 0.31872 |
| 128 | full | main | 0.04531 | 0.07479 | 0.13240 | 0.905 | 0.09449 |
| 128 | full | marginal_main | 0.04531 | 0.07479 | 0.13240 | 0.905 | 0.09449 |
| 128 | full | marginal_pair | 0.05232 | 0.08180 | 0.14893 | 0.890 | 0.10628 |
| 128 | full | nb | 0.05305 | 0.08253 | 0.15306 | 0.888 | 0.10848 |
| 128 | full | oracle | 0.00000 | 0.02948 | 0.00000 | 0.975 | 0.00000 |
| 128 | full | pair | 0.05232 | 0.08180 | 0.14893 | 0.890 | 0.10628 |
| 128 | full | type | 0.14482 | 0.17430 | 0.42203 | 0.787 | 0.32334 |
| 128 | hidden | exact_type | 0.09968 | 0.17577 | 0.29240 | 0.787 | 0.23246 |
| 128 | hidden | global | 0.10120 | 0.17728 | 0.29676 | 0.787 | 0.23363 |
| 128 | hidden | main | 0.02085 | 0.09694 | 0.06796 | 0.867 | 0.03849 |
| 128 | hidden | marginal_main | 0.02288 | 0.09897 | 0.07066 | 0.863 | 0.04288 |
| 128 | hidden | marginal_pair | 0.02881 | 0.10489 | 0.08652 | 0.854 | 0.05659 |
| 128 | hidden | nb | 0.02545 | 0.10154 | 0.08051 | 0.863 | 0.04957 |
| 128 | hidden | oracle | 0.00000 | 0.07608 | 0.00000 | 0.902 | 0.00000 |
| 128 | hidden | pair | 0.03575 | 0.11184 | 0.11578 | 0.843 | 0.06768 |
| 128 | hidden | type | 0.10204 | 0.17813 | 0.29885 | 0.787 | 0.23600 |
| 512 | full | exact_type | 0.14228 | 0.17176 | 0.41524 | 0.787 | 0.32760 |
| 512 | full | global | 0.14239 | 0.17187 | 0.41548 | 0.787 | 0.31872 |
| 512 | full | main | 0.02780 | 0.05728 | 0.07708 | 0.921 | 0.05846 |
| 512 | full | marginal_main | 0.02780 | 0.05728 | 0.07708 | 0.921 | 0.05846 |
| 512 | full | marginal_pair | 0.03271 | 0.06219 | 0.09416 | 0.918 | 0.06556 |
| 512 | full | nb | 0.04852 | 0.07800 | 0.13819 | 0.892 | 0.09908 |
| 512 | full | oracle | 0.00000 | 0.02948 | 0.00000 | 0.975 | 0.00000 |
| 512 | full | pair | 0.03271 | 0.06219 | 0.09416 | 0.918 | 0.06556 |
| 512 | full | type | 0.14383 | 0.17331 | 0.41946 | 0.787 | 0.32334 |
| 512 | hidden | exact_type | 0.09968 | 0.17577 | 0.29240 | 0.787 | 0.23246 |
| 512 | hidden | global | 0.10013 | 0.17622 | 0.29359 | 0.787 | 0.23363 |
| 512 | hidden | main | 0.01003 | 0.08611 | 0.03157 | 0.873 | 0.01819 |
| 512 | hidden | marginal_main | 0.00995 | 0.08603 | 0.03071 | 0.876 | 0.01960 |
| 512 | hidden | marginal_pair | 0.01434 | 0.09042 | 0.04301 | 0.882 | 0.02718 |
| 512 | hidden | nb | 0.01846 | 0.09455 | 0.05939 | 0.870 | 0.03506 |
| 512 | hidden | oracle | 0.00000 | 0.07608 | 0.00000 | 0.902 | 0.00000 |
| 512 | hidden | pair | 0.02556 | 0.10165 | 0.09177 | 0.860 | 0.04699 |
| 512 | hidden | type | 0.10091 | 0.17700 | 0.29586 | 0.787 | 0.23600 |
| 2048 | full | exact_type | 0.14228 | 0.17176 | 0.41524 | 0.787 | 0.32760 |
| 2048 | full | global | 0.14205 | 0.17153 | 0.41462 | 0.787 | 0.31051 |
| 2048 | full | main | 0.02282 | 0.05230 | 0.06019 | 0.927 | 0.04867 |
| 2048 | full | marginal_main | 0.02282 | 0.05230 | 0.06019 | 0.927 | 0.04867 |
| 2048 | full | marginal_pair | 0.01547 | 0.04495 | 0.04701 | 0.945 | 0.03244 |
| 2048 | full | nb | 0.04291 | 0.07239 | 0.12532 | 0.905 | 0.08912 |
| 2048 | full | oracle | 0.00000 | 0.02948 | 0.00000 | 0.975 | 0.00000 |
| 2048 | full | pair | 0.01547 | 0.04495 | 0.04701 | 0.945 | 0.03244 |
| 2048 | full | type | 0.14217 | 0.17165 | 0.41492 | 0.787 | 0.31975 |
| 2048 | hidden | exact_type | 0.09968 | 0.17577 | 0.29240 | 0.787 | 0.23246 |
| 2048 | hidden | global | 0.09978 | 0.17586 | 0.29267 | 0.787 | 0.22762 |
| 2048 | hidden | main | 0.00595 | 0.08203 | 0.02071 | 0.881 | 0.01078 |
| 2048 | hidden | marginal_main | 0.00591 | 0.08199 | 0.02039 | 0.880 | 0.01160 |
| 2048 | hidden | marginal_pair | 0.00532 | 0.08140 | 0.01829 | 0.889 | 0.00981 |
| 2048 | hidden | nb | 0.01459 | 0.09067 | 0.05097 | 0.888 | 0.02862 |
| 2048 | hidden | oracle | 0.00000 | 0.07608 | 0.00000 | 0.902 | 0.00000 |
| 2048 | hidden | pair | 0.00855 | 0.08464 | 0.02881 | 0.880 | 0.01502 |
| 2048 | hidden | type | 0.09981 | 0.17590 | 0.29275 | 0.787 | 0.23237 |

Gates: main_512_vs_type_both=True; marginal_hidden_512=False; marginal_regret_512=True; pair_2048=False; audit_and_corruption=True. Main model beats fitted type prior in all five seeds in both regimes at 512 labels. Marginal main beats directly masked main in only 2/5 seeds; pairwise direct at 2,048 labels loses in hidden regime. Higher complexity is not automatically better.

| Labels | Mean fit CPU all fitted models (s) | Mean prediction CPU all arms, 1,024 memos (s) | Serialized parameter bundle incl. fit timings (bytes) |
|---:|---:|---:|---:|
| 32 | 0.0139 | 0.0286 | 12931 |
| 128 | 0.0151 | 0.0182 | 13362 |
| 512 | 0.0316 | 0.0188 | 13304 |
| 2048 | 0.0868 | 0.0307 | 13396 |

Measured entire scoring run CPU 2.922s, wall 2.953s, peak process RSS 218,164 KiB; excludes source preparation/pinning and independent audit. One underlying 512-case held set, context mapping is perfect typed input, not a language parsing evaluation. Explicit conditional variables were selected in advance by the experimenter, not discovered automatically. Independent scalar audit rebuilt all count tables and every prediction from coefficients, independently checked source posteriors, replayed metrics and refit one fixed seed/budget. Maximum abs prediction discrepancy 1.39e-15; corrupted probability rejected.
