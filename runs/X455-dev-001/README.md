# X455: generic recurrent weight compiler, six gates passed

[Preregistered protocol](../../docs/wsp-sequence-compiler-protocol.md) and [frozen commit](https://github.com/tjonesy10/ai-techniques/commit/2b9a261aee0ce4f91ad928e7b2d133b3b3f9cd2f). The compiler takes a complete finite-state transition table, constructs fixed attention and ReLU MLP tensors, and executes them repeatedly against an immutable one-hot token bank. The forward pass has no transition-table lookup or per-input weight modification. The same program handles sequences of different lengths; reading EOS sets a persistent fixed point.

| Gate | Result |
|---|---|
| Frozen cases | 12 tables, 144 sequences, 432 dtype rollouts |
| Full exact traces | 144/144 at each of float64, float32, float16; all 16,704 controller rows independently reconstructed and SHA verified |
| Halting and margin | All terminal/excess loop states exact; smallest attention read margin 0.999213457; maximum controller error zero |
| Finite transitions | 774/774 one-step numerical checks, including EOS across all states and dtypes |
| Negative controls | 36/36 intentional state/cursor/query weight mutants rejected; 8/8 malformed inputs held |
| Repeat | Exact receipt bytes, SHA-256 `7758317c90e4063fe6224f4495b4373e22f92bf3f2341959ec986782d3acabd9` |

An independent post-run audit reconstructed the decoded trajectory and **full numeric tensor bytes** from each source table and sequence. All 432 digests match. Three altered copies of receipts (state, digest, duplicate) were rejected. The finite and malformed controls are recorded outcomes of the frozen harness, not independently persisted raw tensor trajectories.

## Resource boundary

28,224–36,160 allocated weight slots, 614–762 nonzero. Float64 dense 225,792–289,280 bytes, compressed NPZ 2,209–2,434 bytes; float16 dense 56,448–72,320, compressed 1,809–1,928. The NPZ is a compressed file, not an in-memory sparse execution format. This excludes token bank, controller, source table, Python runtime and temporaries. Complete process peak RSS 29,796 KiB; 2.441 wall and 2.439 CPU seconds. Compile 36 variants 0.00595 CPU s; full neural rollouts 1.62038 CPU s for 432 vs ordinary reference trace computation 0.03075 CPU s for 144. On a per-rollout basis averaged across the three precisions, neural execution ~17.6x slower (includes encoding and numerical trace; classical includes full one-hot trace reconstruction). Neither ratio is isolated arithmetic-kernel benchmarking. Repeat 2.571 wall, 2.567 CPU s, 29,640 KiB RSS. No model or teacher calls, training, paid compute, or power.

The compiler demonstrates **programmability**, not learned reasoning or speed superiority. Each transition table is input source at compilation, not inferred from examples. Capacity is fixed at 64, attention reads a padded positional bank, and the tests use exact typed inputs with known lengths and independent reference state. The depth limit and float16 margins were observed for these fixtures; no general proof of floating point or unbounded sequence length. Exact code remains the default. Next use a general-purpose content-addressing or symbolic state update program that compositionally enables a learned module, and test verified sparse edit/weight patch semantics. Do not repeat finite-state cases to manufacture positive results.

Reproduce:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x455_wsp_sequence /tmp/x455
cmp /tmp/x455/receipts.json runs/X455-dev-001/receipts.json
python -m tools.audit_x455_wsp_sequence runs/X455-dev-001/receipts.json
python -m unittest discover -s tests -p test_wsp_sequence.py
```

[Metrics](metrics.json) · [Receipts](receipts.json) · [Audit](audit.json).

Repository validation: corpus 3,879 records, preregistrations, 55 pinned dataset resources and internal links passed; full regression 464 tests, one skipped (463 passed), 6.703 s. No live quote or paid job submitted.
