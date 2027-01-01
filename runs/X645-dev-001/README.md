# X645 — current source-universe intent revalidation

[Protocol](../../docs/claim-intent-revalidation.md) | [Receipt](receipt.json) | [Freeze](https://github.com/tjonesy10/ai-techniques/commit/b554c70772e08f1f7bd1b5c31540e42fab557ca1)

| Policy | Correct / 54 | False releases | False holds | Median CPU ms across 54 policy calls |
|---|---:|---:|---:|---:|
| Selected-row compiler | 36 | 18 | 0 | 8.03 |
| Whole snapshot + question | 48 | 0 | 6 | 176.68 |
| Current strict resolution + original question & claim | 54 | 0 | 0 | 17.09 |

Six exact previously measured pairs, 545 actual source rows, nine simulated replay modes, five repeats with identical verdicts. All six gates passed and four malformed replay controls held. The selected-row compiler incorrectly accepts an additional same-family alias even when the added record has the same numeric value, and cannot detect changed question operation or direction. Whole-snapshot binding rejects harmless unrelated aliases. Re-resolution holds all six ambiguity collisions and preserves all 18 allowed cases, including unrelated additions and reordered input. It is about 2.1× the median CPU of checking the selected-row compiler alone, but cheaper than serializing the whole mapping each time. These timings exclude fixture preparation, not an end-to-end speed claim; wall for all five complete repeats was ~2.85 s. Scope is controlled grammar with handcrafted synthetic corruptions, no neural inference, no actual effect or release, no general user-intent guarantee.

Reproduce: `timeout 120s python3 -m tools.x645_claim_intent` at the frozen source revision. Next: bind resolution and read authority to the same current source generation at materialized publication; use an atomic local revision fence rather than trusting a recheck that can race with the publication.

Offline validation: corpus (5,084 rows), 65 pinned resources, preregistration cross-check, internal links, and all derived output checks passed. Targeted existing query tests 10/10 and claim tests 11/11 passed. Full unittest discovery ran 867 entries, with six skips and five import errors in X202/X204–X207 due to missing pinned optional local model packages (onnxruntime/tokenizers); those modules were not verified in this environment. No dependency installation or inference was needed for X645.
