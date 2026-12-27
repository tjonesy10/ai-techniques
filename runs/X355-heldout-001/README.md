# X355: Coherent typed logic can preserve incorrect beliefs

[Frozen protocol](../../docs/typed-relation-compilation-protocol.md) · [Source](source-manifest.json) · [Report](report.json) · [Audit](audit.json)

40 fit and 40 held JevBench cases across four synthetic workflow domains; 199 original binary questions and 172 transformed outputs over 124 eligible tests, with 36 tests excluded for unknown gold. This is a small lexical nearest-neighbor scorer, not new LLM inference. Each typed operation reuses the same base probability.

| Relation | Independent correct | Typed correct | Independent Brier | Typed Brier | Independent coherent tests | Typed coherent tests |
|---|---:|---:|---:|---:|---:|---:|
| total | 94/172 | 98/172 | 0.2730 | 0.2532 | 34/124 | 124/124 |
| negation_wrapper | 17/33 | 18/33 | 0.2888 | 0.2461 | 2/33 | 33/33 |
| natural_negation | 24/35 | 11/35 | 0.2198 | 0.3085 | 0/35 | 35/35 |
| noul_as_choice | 18/32 | 18/32 | 0.2640 | 0.2640 | 32/32 | 32/32 |
| compound_negation | 35/72 | 51/72 | 0.2956 | 0.2248 | 0/24 | 24/24 |

All five preregistered gates passed. Yet the base classifier scored just 88/199 versus 87/199 for domain prior, with worse Brier (.2804 vs .2573). Although typed composition made every tested relation coherent by construction, 74 of 172 outputs were coherently wrong. Natural negation actually regressed from 24/35 to 11/35: forcing a known complement can preserve incorrect base belief. Compound negation improved 35/72 to 51/72. Its product rule assumes independent events; Fréchet bounds do not establish calibrated joint probabilities. Neither label nor natural rewrite received independent human adjudication; the author-declared relation supplies derived truth.

Shared base scoring required 11,024 similarity evaluations. Independent variants added 9,046; typed variants added zero, reducing total comparisons by 45.1%. Actual shared base CPU 0.337s; repeated interpretation 0.287s; typed arithmetic 0.000336s (excludes common source parsing). Re-running independently reconstructed 199 base and 172 derived rows with alternate set-intersection counts and explicit Boolean truth checks; corrupt row rejected. No new power measurement or production outcome claim.
