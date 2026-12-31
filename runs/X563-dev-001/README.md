# X563 — native LastKV CPU boundary qualification

[Preregistered protocol](../../docs/lastkv-native-cpu-protocol.md).
Frozen remote commit `a776173109ee0f3882a7f15c1fd585b852046b15` before
any sampled evaluation. Actual original text code from
[LastKV pinned revision](https://github.com/Zefan-Cai/LastKV/tree/16481546c8b85acbe2e6f663ad0b69990330e0e4)
(MIT). No large checkpoint, GPU, remote model code or unreviewed third-party
entrypoint. Inspected native CPU path, configuration, projection, packed
forward, rotary, cache and loss paths. Explicit package namespace placeholders
skip eager unrelated multimodal model and operator initializer imports;
native implementation files are unmodified. See upstream hashes and exact
CPU dependency versions in installation log. This is not an execution of
the upstream CLI as distributed, or a supply-chain security audit.

## Results

All six frozen gates pass. Three seeds, 164,432 actual model parameters,
two AdamW updates each on random token sequences. All 12 training-loss
observations across two processes finite; 39 parameter tensors with
nonzero gradients each update. Losses 4.840–4.864 to 4.534–4.543 on
the same training examples, not meaningful generalization.

- 24 length/seed cases per process: native contiguous logits vs explicit
  token-major position-selecting oracle max 4.173e-7. Full-KV companion
  vs independent full-history oracle max 2.981e-7.
- 144 incremental traces overall (72 each replay; single, aligned
  and irregular schedule), max error 4.173e-7; exact sequence lengths
  and same per-schedule raw-output digests when length order reversed.
- No observed prefix changes from altered suffix; three packed-document
  studies per replay, max separate difference 1.342e-7, zero change
  in other documents after first document altered.
- 144 cache allocations match native reported sizes and actual unique
  tensor storage bytes (distinct allocations); fixed maximum equal
  to tested context length. At 65 tokens, 22,784 bytes vs formula
  66,560 full-KV payload (65.77% less, 2.92x compression). At seven
  tokens, 7,936 vs 7,168, a 10.71% overhead; at eight, equal. At
  fixed model depth, asymptote is 4x payload compression rather
  than the published ten-global-layer system's 10x claim. The
  full-KV comparator size is computed, not a measured allocation.
- Shared history materially changes outputs: max difference 0.605
  vs full-KV on same weights. Do not treat cache sharing as exact
  lossless replacement of a full-KV architecture.

Full native+reference harness CPU 4.572/4.594s, process max RSS
283,372/282,952 KiB; entire processes including import 7.31/6.61
wall seconds (see stderr). Training, forwards, all comparisons
and digest generation included in harness CPU; imports/install
excluded; wall totals include imports. Not a matched-quality latency
comparison or power measurement. Memory above is only retained KV
tensor payload, excludes model, RoPE, temporaries, and framework.

## Reproduce

```sh
git clone https://github.com/Zefan-Cai/LastKV /tmp/lastkv-review
git -C /tmp/lastkv-review checkout --detach 16481546c8b85acbe2e6f663ad0b69990330e0e4
python3 -m pip install --target /tmp/x563-torch --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
PYTHONPATH=/tmp/x563-torch OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 tools/x563_lastkv.py /tmp/lastkv-review forward
# repeat with reverse; save stdout to forward.json and reverse.json
python3 tools/audit_x563.py runs/X563-dev-001
```

Reference shares the original weights, norms, RoPE/MLP and framework;
it is independent in sequence scheduling, attention and explicit
source-position selection, not independently implemented every operation.
The post-run stdlib audit independently recomputes gates from recorded
readouts. No claims about malformed cache updates, checkpoint compatibility,
FP16, GPU kernels, robust memory, language quality, or economic adoption.

Next: matched random initialization, token/update budgets, actual native
full-history and shared-donor training plus local-window comparator,
fresh held-out algorithmic text task with independently scored outputs;
compare quality and whole-system cost before larger language training.

Final validation: 4,681 ledger records, 61 pinned dataset resources,
preregistration and generated findings/frontier/site checks, internal
Markdown links and clean diff. 672 tests, 671 passed and one skipped,
including three new offline auditor regressions (wrong storage size,
future-token dependence and replay drift). Initial full test attempt
overlapped dependency installation and failed; rerun after completion
passed. No paid compute or power measurement.
