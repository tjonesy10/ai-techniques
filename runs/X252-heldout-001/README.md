# X252: narrow clarification binding recovers the lexical year scope

PACIFIC validation reused from X251 but a new target: explicit four-digit year mentions in the author's rewritten question. [Registered protocol](../../docs/clarification-year-binding-protocol.md). 320 preceding clarification turns with a next turn; 130 match registered narrow temporal prompt templates. 120 have nonempty lexical target, 10 have no explicit year in the rewrite (unknown target, not evidence that the proposed year is wrong or unnecessary). Results condition on author-provided clarification and reply, not generated clarification or actual answer. The evaluation does not determine interval semantics, fiscal period or date scope.

| Policy | Exact (of 120) | Wrong set | Hold | Unknown route (of 10) |
|---|---:|---:|---:|---:|
| Prior ambiguous question only | 4 | 0 | 116 | 0 |
| Latest prior mention | 13 | 62 | 45 | 8 |
| All prior dialogue + reply | 61 | 59 | 0 | 8 |
| Actual reply only | 117 | 0 | 3 | 5 |
| Immediate prior question + actual reply | **120** | **0** | **0** | 5 |
| Narrow month/day recovery | 117 | 0 | 3 | 5 |
| Reply + month/day recovery + source guard | 116 | 0 | 4 | 5 |

Reply-only improves known exact accuracy by 86.67 percentage points over latest prior. Source guard achieved 100% precision on 116 known routed cases and 96.67% known coverage, retained zero wrong known sets, but unnecessarily held one correct set whose year was not explicitly in supplied source. Among 62 known prior/reply conflicting cases, latest prior incorrectly bound all62, direct reply correctly bound all62. The immediate question+reply union resolved three additional known cases and achieved 100% in the 120 known cases. All 57 multi-year known cases matched that union. The date fallback recovered no additional validation cases. These exact lexical sets do not establish actual time span or semantic completeness. Five unknown-target cases would still be routed by the best policies and are not silently counted as correct.

**5/5 gates** (minimum known census, reply-vs-history accuracy, guard precision/coverage, independent audit, repeat). Independent character-level year extraction and source reconstruction matched all130 receipts/910 policy decisions, rejected six changed receipts, byte-identical repeat. Candidate process CPU .0195s, peak RSS17,408 KiB; timing includes in-memory census and policy receipts but not source file acquisition/parsing/receipt disk write or audit/repeat. No power measurement.

The architectural lesson is to bind a clarification response to its specific pending question, rather than searching history for the most recent plausible value or injecting all prior dialogue. The training sample had one incorrect known union, so this restricted result is not a general release guarantee. Next evaluate actual numeric source selection using the narrow bound question/reply and an explicit source/row/column verifier; separate year scope from complete meaning.

Source: [PACIFIC](https://aclanthology.org/2022.emnlp-main.469/), pinned archive/hash in protocol. No source rows, per-item receipts or financial results redistributed.
