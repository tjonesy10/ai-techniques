# X573: Actual Dory competence on disjoint fine-grained sense pairs

[Preregistered protocol](../../docs/grainwic-dory-qualification.md), frozen
before source-label access in commit b2947d121da95b9abe5f9920c37dc075295ac51c.
Publisher card confirms exact strings True (same sense) and False
(different); 17 same and 15 different in this fixed qualification cohort.
Neither assessment labels nor gold definitions were used. No inference
on the 32 assessment pairs, no model edits and no tuning.

| Arm | Both views correct /32 | Original / reversed correct | Stable wrong | Unstable |
|---|---:|---:|---:|---:|
| Always same |17|17 /17|15|0|
| Always different |15|15 /15|17|0|
| Lexical Jaccard >=0.15 |16|16 /16|16|0|
| Dory one loop |8|18 /16|6|18|
| Dory two loops |9|19 /15|7|16|

All 128 actual restricted next-token A/B readouts completed; the
independent arithmetic/identity recount agreed exactly and rejected
four duplicate/missing/nonfinite/stale identity mutations. Six
conformance gates passed; neither depth passed competence (24/32 and
four above best baseline). Joint swapping confounds sentence-order
with option-order effects, so the instability cannot isolate their
causes. These are narrow prompt-conditioned logit decisions, not full
generation or evidence of broad model incapacity.

One loop 514.562 CPU s, 90.253 wall s, 3,259,056 KiB child peak RSS
(includes loading each batch); two loops 673.111 CPU s, 117.615 wall s,
3,259,988 KiB cumulative child peak RSS. CPU per both-correct
64.32 vs 74.79 s: +16.3%. Both depths worse than cheap constants;
no quality-matched efficiency claim. Restore pinned model downloaded
and validated 2,763,124,960 bytes in 155.363 wall s; runtime checkout
and build 72.342 wall s (dependency installation, probe compilation and
repeated hash CPU not included in this setup number). No measured watts.
Peak RSS is cumulative child high-water, not whole-system RAM.

## Reproduce

Get pinned fine source exactly as documented in X572, no source code
execution. From repo root, use the existing reviewed Dory restoration:

```sh
python3 -m tools.rehydrate_cpu_models --workspace /tmp/model573 --backend dory --threads 6
runtime=/tmp/model573/dory/llama.cpp
lib=$runtime/build/bin
g++ -O2 -std=c++17 -I"$runtime/include" -I"$runtime/ggml/include" tools/model_probe_x368.cpp -L"$lib" -Wl,-rpath,"$lib" -lllama -lggml -lggml-base -pthread -o /tmp/grainwic573/probe
python3 -m tools.x573_dory_wic prepare /tmp/grainwic573/fine.jsonl /tmp/grainwic573
python3 -m tools.x573_dory_wic execute /tmp/grainwic573 /tmp/model573 /tmp/grainwic573/probe
python3 -m tools.x573_dory_wic score /tmp/grainwic573/fine.jsonl /tmp/grainwic573 /tmp/grainwic573/results.json
python3 -m tools.audit_x573 /tmp/grainwic573/fine.jsonl /tmp/grainwic573/results.json /tmp/grainwic573/audit.json
python3 -m unittest tests.test_x573_dory_wic -v
```

Raw score outputs, process digest/metrics and independent audit in this
directory. No source text or gold definitions redistributed. Independent
audit is separate deterministic code, not an independent human or
inference replay. The exact group isolation was independently established
in X572 and does not establish pretraining contamination absence.

**Decision:** stop adapting this model/readout on these examples.
Do not score the reserved assessment cohort. Next test a different
competence-qualified representation (e.g. independently fetched complete
sense inventory and source-bound semantic disambiguation) under a new
frozen protocol, or route unresolved inputs to the typed clarification
boundary. Do not use gold definitions as an input or claim weight-space
improvement from this failure.
