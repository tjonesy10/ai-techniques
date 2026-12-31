# X582: observational causal twins and counterfactual perturbations

**All six integrity gates pass.** An enumerated, explicitly specified causal mechanism and compatible-world consensus match all 288 independently computed labels. This is a generated development fixture, not learned natural-language reasoning or proof of broad causal competence.

| Evidence / query | Rows | Exact mechanism/consensus | Association shortcut | Always HOLD |
|---|---:|---:|---:|---:|
| Observations / association | 48 | 48 | 48 | 0 |
| Observations / intervention | 48 | 48 | 0 | 48 |
| Observations / counterfactual | 48 | 48 | 0 | 48 |
| Full mechanism / association | 48 | 48 | 48 | 0 |
| Full mechanism / intervention | 48 | 48 | 24 | 0 |
| Full mechanism / counterfactual | 48 | 48 | 12 | 0 |
| **Total** | **288** | **288** | **132** | **96** |

Both worlds have X=U with independent roots U,N and Y determined by either X XOR N or U XOR N. The observational table is the same exactly. Replacing the equation for X changes Y only in the first world. For an individual observed at X=0, abduction fixes the root values; setting X=1 reverses Y in the direct world and leaves Y unchanged in the confounded world. This differs from drawing a new individual's roots, so the individual effect can have the opposite sign to the population effect. Exact joint table permits association; no mechanism supplied means both causal worlds remain compatible and the requested causal signs are non-identified. The witness pair suffices to demonstrate non-identification; no assertion that these exhaust all possible worlds.

The independent checker uses closed-form probabilities and literal source-text parsing, rather than the generator's enumeration. All 144 name-swap pairs preserve exact labels and contrasts, including reversing rain and wet pavement in a stipulated fictional world; all 72 matched observational twin pairs have identical prompt text, with no mechanism identity leaked. 96 required HOLD, 192 determinate, no incorrect admitted releases within this typed fixture. Labels balanced by mechanism design (72 increase, 72 decrease, 48 same, 96 hold). Six corrupted records rejected, including a source-equation change and a changed table with recomputed hash. Generator repeat byte-identical.

**Dependence caveat:** 288 is a count of structured views, not independent cases. The 12 fixed seeds yield 10 distinct (p,q) settings and 186 unique prompt strings (72 planned identical twins plus additional collisions). No outcomes were excluded. Any next model test must freeze new p/q settings disjoint from these ten, counterbalance factual states and both response orders, deduplicate identical model inputs, group results by actual mechanism family, and report false causal releases separately. The fixture includes explicit variable assignments and equations, not unconstrained natural language. No model accuracy, adoption or compute-cost gain is claimed.

## Reproduce

[Protocol](../../docs/causal-twin-fixture.md) preregistered in a4fba6ede39adb32c3fa3fc5fa330f759f4f628c before fixture generation.

    python -m tools.x582_causal_twins --output /tmp/X582-fixture.json
    python -m tools.audit_x582_causal_twins --input /tmp/X582-fixture.json --output /tmp/X582-audit.json
    python -m unittest discover -s tests -p test_x582_causal_twins.py -v

[Independent audit](audit.json). Canonical receipt payload SHA256 f8d03166701b641f4112f01f1b7b9fff8477dff01470f80389354a83ebf69f65 (excludes final newline). Generator CPU 0.0561s; independent audit 0.0352s; repeat CPU 0.0705s, excluding interpreter startup. First checker invocation failed on a prefix-splitting bug (omitted the final cell from the compared prefix); corrected checker, unchanged generator, protocol, fixture and labels. No paid resources, energy measurement, public reserve access or model inference.

**Next:** X583 should freeze a new set of exact parameter pairs (not merely new seed IDs), then run Dory one/two loop on a small balanced subset with both answer orders and no label/identity passed to the model. Score misclassification versus hold separately on observation-only and full-mechanism inputs; use explicit typed reference and association shortcut. If competence fails, route to symbolic calculation only when a text-to-mechanism binding has independent evidence; do not use label agreement on familiar wording as proof of causal understanding. The long-term target is a durable worker retaining current mechanism evidence and asking for discriminating observations, not a larger set of static puzzles.

All seven validators passed (4,813 records, 63 pinned resources); full suite 719 tests: 718 passed and one skipped, including all three focused tests.
