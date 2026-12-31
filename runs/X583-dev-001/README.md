# X583: actual Dory causal twin qualification

**All six integrity gates pass; both competence gates and deeper-effort gate fail.** 64 actual first-token four-choice readouts of the pinned Dory checkpoint across 16 fresh probability/name/query cases, both label orders, two depth settings. Exact independent analytic labels and frozen prompts were checked before inference. No CLadder reserve, training, weight edits, or unrestricted generation.

| Arm | Both-order correct /16 | Correct view 0 /1 | Required holds both /4 | False causal releases /8 views | Unstable /16 |
|---|---:|---:|---:|---:|---:|
| Exact typed mechanism/consensus |16|16 /16|4|0|0|
| Association shortcut |6|6 /6|0|8|0|
| Always HOLD |4|4 /4|4|0|0|
| Dory one loop |0|4 /4|0|4|16|
| Dory two loops |2|5 /6|2|2|11|

Two-loop both-order successes are exclusively observation-only HOLD cases; no determinate case passes both orders at either depth. One loop chose literal A 14/16 and 16/16 in the two orderings (30/32), then switched semantic answers on all 16; two loops picked A 1/16 and 8/16, C 6/16 and 8/16, D 9/16 and 0/16. Two loops had three stable wrong decisions, and 11 missed determinate views (one loop 12). Both-order acceptance criterion was >=14/16 with all four required holds, exceeding the shortcut. Neither even beats the simple always-HOLD baseline. More depth changes choices and reduces incorrect causal releases, but does not establish competence. The preregistered efficiency comparison is undefined for one loop (zero correct), and the deeper-effort gate fails rather than treating division by zero as an improvement.

| Resource | One loop | Two loops |
|---|---:|---:|
| CPU seconds (inclusive model load each batch) |959.657|1293.130|
| Wall seconds |167.139|223.462|
| Peak child RSS KiB |3,276,240|3,304,072|
| CPU per both-order correct |undefined|646.565|

Total 2252.786 CPU seconds under 2400-second cap. Two-loop CPU +34.75%. Setup: weight download/check 104.226 wall seconds, runtime checkout/build 107.930; dependency installation and probe linking not separately timed. Test dependency install overlapped initial first batch; wall timings are environment-dependent, not controlled throughput comparison. No whole-system power inference. Raw logit receipts independently recounted rather than independent model inference. Six corrupted output controls rejected (missing/duplicate, nonfinite score, prompt mismatch, gold flip, canonical prediction flip). Four model logs explicitly confirm overrides of 1 and 2. The [frozen cohort](cohort.json) has exactly 4 of each label and 32 distinct ordered prompts with 4 unique p/q pairs, disjoint from X582's ten. Mechanisms and templates are shared across experiments, so no held-out family, natural-language generalization, or causal competence claim.

## Reproduce

[Protocol](../../docs/dory-causal-twins-qualification.md) published 2617e9bc5ac4c6bcc722de5c0faa732fb6314e24; code and cohort published 37b706e8ba59dba3344691e2b48f1821fc65ee98 before inference. Audit code strengthened before inference to check the runtime loop override and total CPU cap (unchanged cohort, prompt, gold, and acceptance thresholds).

    python3 -m tools.x583_dory_causal prepare /tmp/x583-work
    cmp /tmp/x583-work/cohort.json runs/X583-dev-001/cohort.json
    python3 -m tools.audit_x583 /tmp/x583-work --cohort-only
    python3 -m tools.rehydrate_cpu_models --workspace /tmp/model583 --backend dory --threads 6
    runtime=/tmp/model583/dory/llama.cpp
    lib=$runtime/build/bin
    g++ -O2 -std=c++17 -I"$runtime/include" -I"$runtime/ggml/include" tools/model_probe_x368.cpp "$lib/libllama.so.1.1.0" "$lib/libggml.so.1.1.1" "$lib/libggml-base.so.1.1.1" -Wl,-rpath,"$lib" -pthread -o /tmp/x583-work/probe
    python3 -m tools.x583_dory_causal execute /tmp/x583-work --workspace /tmp/model583 --probe /tmp/x583-work/probe
    python3 -m tools.x583_dory_causal score /tmp/x583-work
    python3 -m tools.audit_x583 /tmp/x583-work
    python3 -m unittest discover -s tests -p test_x583_dory_causal.py

[Results](results.json) · [Raw audit](audit.json) · [Setup receipt](setup.json). To independently audit committed raw logs without model inference, run `python3 -m tools.audit_x583 runs/X583-dev-001` on a writable clone (the command overwrites the identical audit). CPU costs recorded in per-batch process receipts, first-token logits and prompt hashes linked to the exact input.

**Next:** stop repeating depth/option-order prompts within this family. The typed symbolic solver is exact and cheap once contracts are supplied, but the model does not reliably infer even these explicit causal decisions. Go toward durable causal evidence acquisition: require a source-bound structural mechanism or preserve a set of compatible worlds; choose an authorized intervention only when it separates relevant hypotheses; record and independently check outcome evidence, hold on nonidentification, and invalidate already-computed decisions on mechanism revision. Compare against passive observation, always-hold, direct exact state and bounded search. This tests useful long-running world-model work rather than more static quizzes. No autonomous intervention in the real world.

All seven validators passed (4,816 records, 63 pinned resources). Full offline suite 720 tests: 719 passed, one skipped, including focused cohort test. Initial test invocation preceded derived-index regeneration and failed the stale-index check; clean rerun passed after rebuilding.
