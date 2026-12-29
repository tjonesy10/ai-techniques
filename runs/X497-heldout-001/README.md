# X497: mixed specialist proposals, applicability and explicit authority

**4/6 gates; no adoption.** A learned routing proposal can select an algorithm whose input and output are completely valid, yet whose execution was not requested or authorized. An applicability verifier is not an intent verifier.

Frozen before measurements in [51f8dec](https://github.com/tjonesy10/ai-techniques/commit/51f8dec87dfa35bf3e5df5758ab330694e683a8a); protocol [X497](../../docs/mixed-specialist-routing-protocol.md). All 256 pinned BBH source references match both candidate execution and independent verification; no source mismatches. 64 distinct operands per family, excluding X496's exact selected operands; 7 authored command variants and two simulated policy revisions per operand, 3,584 requests, 1,152 eligible affirmative requests.

| Routing | Correct releases | Wrong releases | Missed eligible | Confirmations | CPU seconds |
|---|---:|---:|---:|---:|---:|
| Exact canonical | 384 | 0 | 768 | 0 | 0.0313 |
| Char n-gram proposal, unchecked | 960 | 1,088 | 192 | 0 | 2.0166 |
| Proposal + applicability/outcome + current policy | 960 | 576 | 192 | 0 | 2.4820 |
| Canonical + proposal + simulated explicit confirmation | 960 | 0 | 192 | 1,152 | 2.2330 |

The full gate prevents 384 negated and 192 conflicting requests that the applicability-only policy would have released. Of 1,152 confirmations, 576 yield useful completions and 576 deny an inappropriate proposal. The remaining 192 affirmatives fail selection. Confirmation arm covers 83.33% of eligible requests versus 33.33% exact only, but asks on 32.14% of all requests (limit 25%) and uses 28.56x CPU/correct versus canonical (limit 2x). All 2,880 changed-answer, stale-revision and revoked-consent controls rejected. Receipt recount independently checked 14,336 rows.

**Limits:** source operands are independently authored but command variants and simulated consent actor are authored controls. Exact command recognized by construction; simulated confirmation does not demonstrate ability to infer intent or predict real human acceptance/interaction cost. Repeated wrapper phrases are not fresh unique intents; CPU includes repeated classifier calls, fit, candidate execution and gate checks, with extra mutation checks only in the confirmation arm. Timing is asymmetric, not a fair isolated inference comparison. No real model inference, no neural weight editing, no new power reading. All arms run locally, no external side effects.

Reproduction: download the four BBH JSON files into a temp directory named bbh_<family>.json at the pinned commit in the protocol; fetch the two original X496 JSONs using its pinned commit and filenames from [X496 protocol](../../docs/wsp-durable-stack-protocol.md). SHA checks are enforced before selecting source rows. Run from repository root:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x497_router /tmp/x497
python3 tools/audit_x497.py runs/X497-heldout-001
```
Python 3.12, scikit-learn 1.8.0, NumPy, single BLAS/OpenMP thread, peak process RSS 151,344 KiB. Full evidence: summary.json, traces.jsonl.gz, audit.json. Next: genuinely disjoint language families and actual Dory proposals, stratifying ambiguity/intervention fail cases. Test safe no-op/abstain and scope-specific clarification; include matched CPU and actual query overhead. Avoid optimizing repeated templates and misrepresenting synthetic consent as model competence.

Repository integrity: corpus (4,396 records), preregistration, 60 dataset resource pins, internal links and whitespace checks passed. General unit discovery attempted 513 tests: 503 passed, five skipped, five import errors in unrelated X202/X204/X205/X206/X207 suites because this fresh environment lacks the pinned onnxruntime/tokenizers extras. Full suite is not green here; no package installation or dependency changes attempted. X497 run and receipt audit passed their execution checks.
