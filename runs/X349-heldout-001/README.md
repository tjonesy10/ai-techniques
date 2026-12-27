# X349: Domain-local calibration vs history on paired FAQ questions

[Frozen protocol](../../docs/domain-local-span-calibration.md). 672 questions from 336 disjoint passages, 32 fit/32 certificate/48 held source pairs per domain (cooking, movies, travel). 1,344 actual INT8 reader forwards, fixed source hashes. Original DoQA author archive returned HTTP 503; pinned NVIDIA ChatRAG-Bench derived data used with original CC BY-SA 4.0 terms, no raw passage/answer redistribution. Candidate pools {'cooking': 258, 'movies': 248, 'travel': 202}. Current question only versus role-prefixed prior dialogue + current question, same passage. Both arms share the X347 reader, full source span and null-logit computation. Unknown training exposure.

| Input | Policy | Correct /144 | Wrong released | Impossible released | Held /288 | Exact precision |
|---|---|---:|---:|---:|---:|---:|
| current | always | 12 | 276 | 144 | 0 | 4.2% |
| current | native | 8 | 108 | 48 | 172 | 6.9% |
| current | squad | 8 | 140 | 62 | 140 | 5.4% |
| current | cooking | 0 | 0 | 0 | 288 | n/a |
| current | local | 0 | 0 | 0 | 288 | n/a |
| current | certified | 0 | 0 | 0 | 288 | n/a |
| history | always | 6 | 282 | 144 | 0 | 2.1% |
| history | native | 0 | 20 | 8 | 268 | 0.0% |
| history | squad | 0 | 39 | 14 | 249 | 0.0% |
| history | cooking | 0 | 0 | 0 | 288 | n/a |
| history | local | 0 | 0 | 0 | 288 | n/a |
| history | certified | 0 | 0 | 0 | 288 | n/a |

Independent fit-then-certificate group risk check, Bonferroni .05/6:
| Domain | Input | Certification clean/released groups | Exact lower bound | Threshold accepted | Held always exact | Held answerable F1 | Always exact seen in earlier assistant message | Always exact not seen |
|---|---|---:|---:|---|---:|---:|---:|---:|
| cooking | current | 0/0 | 0.000 | False | 7/48 | 0.358 | 3 | 4 |
| cooking | history | 0/0 | 0.000 | False | 2/48 | 0.264 | 1 | 1 |
| movies | current | 0/0 | 0.000 | False | 2/48 | 0.366 | 0 | 2 |
| movies | history | 0/0 | 0.000 | False | 1/48 | 0.208 | 1 | 0 |
| travel | current | 0/0 | 0.000 | False | 3/48 | 0.297 | 0 | 3 |
| travel | history | 0/0 | 0.000 | False | 3/48 | 0.289 | 1 | 2 |

The interval refers to wrong-free **released source groups**, not individual answer precision; no guarantee under shift or when independence/exchangeability assumptions do not apply. Zero released is undefined precision. Frozen gates 2/7: history_exact_gain: fail; history_no_domain_regression: fail; local_gain: pass; local_precision: fail; certificate_precision: fail; certificate_coverage: fail; certificate_impossible: pass. No post-hoc changes. Gold annotations are not independent human adjudication.

| Arm | Actual inference CPU s | Actual case-stage CPU s |
|---|---:|---:|
| current | 52.01 | 118.70 |
| history | 80.50 | 169.77 |

Load CPU 0.505s, load wall 0.482s; all-case wall 189.020s; peak process RSS 263,020 KiB, checkpoint 82,141,214 bytes. X348 Inkling was concurrently running on the same host; per-case CPU recorded but wall and peak are not clean dedicated-host timing, and no cross-process RAM arithmetic. Two reader CPU threads; arms alternated within each case. All failed forwards are counted. Transferred threshold does not prove general reliable release. Audit reconstructed 547,248 lossless logits, all 1,344 source-offset decisions and six certificate fits; corrupted copied row rejected.

[Report](report.json) · [Receipt index (concatenate ordered shards)](receipt-index.json) · [Audit](audit.json)
