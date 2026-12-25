# First looped-transformer evidence review

2026-12-25 UTC. Three selected source PDFs reviewed through alphaXiv; implementation
lookup on each. No local model inference or power measurement in this checkpoint.

## Evidence and counterevidence

- [ARLoop v1](https://arxiv.org/abs/2611.05234v1), Table 3: matched 0.6B, 180B-token,
  three-pass models compare attention residuals with ordinary PreNorm residuals.
  GSM8K 40.9 vs 35.7, MATH 26.3 vs 20.9, MBPP 36.2 vs 33.1, but ARC-Challenge
  45.5 vs 46.3. This isolates residual design within recurrent models more
  convincingly than comparisons with differently trained Qwen or Huginn.
  Table 9: full depth history/three-block window PPL 16.07/16.03 for a 140M
  recurrent model, versus 13.65/16.78 for an untied same-effective-depth model
  with more parameters. Appendix D: fixed training beats selected dynamic
  schedules at R=4; extrapolation beyond R=4 did not improve even after extra
  learned query training.
- [SMELT v3](https://arxiv.org/abs/2609.01343v3), Tables 2–5 and Fig. 1:
  two passes through middle half, narrower width, more experts, adjusted GQA.
  Typical budget mismatch <4% FLOPs/token, <1% non-embedding parameters,
  <4% KV cache. Fitted training compute frontier saves 6.8–18.0%, not
  observed wall power. 200M/S85% sweep loss 1.9445 (one visit), 1.9257 (two),
  1.9385 (three), 1.9360 (four). One training run per configuration, private
  corpus, multiple architectural changes and no implementation found.
- [Depth Is Not Enough v1](https://arxiv.org/abs/2612.12889v1), Table D.1,
  controlled scans / arithmetic trees: extra loops yield tree accuracy 0.25
  vs 0.23 baseline; operand oracle 1.00. In a separate intervention
  frozen true operand mask improves scan B1 depth32 from ~0.21 to ~0.95;
  ragged tree depth8 from ~0.15 to ~0.35, or ~0.49 after 50 tuning steps.
  Privileged dependency information is not a generally available neural
  capability, and mask insertion can hurt tasks using another valid shortcut.
  No implementation found, appendix specifies task generator and controls.

## Concrete local candidate, not yet executed

[Official code](https://github.com/OSU-NLP-Group/ARLoop/tree/16c8eaa6e841a6203a068c23394e0dbe69b08c55)
is MIT, and the two [ARLoop](https://huggingface.co/osunlp/ARLoop-0.6B)
and [PreNormLoop](https://huggingface.co/osunlp/PreNormLoop-0.6B)
0.6B model releases are Apache-2.0. See the pinned [checkpoint manifest](arloop-checkpoint-manifest.json).
Both are pretrained base models, not instruction-tuned agents. Metadata
establishes weights ~2.333 GB and ~2.331 GB FP32 storage, respectively.
Both share 18 physical layers, 3 passes, 54 effective layers, hidden width
1536, 4 KV heads of width 96, 4096 context. Source Python/config/index
files were retrieved at the pinned revisions and matched publisher Git
blob hashes; inspected rather than executed.

- Publisher local inference modules use standard PyTorch SDPA and BF16
  autocast (CPU listed in model cards); no FLA/Triton needed for this path.
  Cards prescribe transformers 5.22.0. Need pinned wheels, verified weights
  and offline local import of inspected code before readiness is established.
- ARLoop stores depth-specific attention residual queries/norms for 108
  effective sublayers; forward uses the configured loop count and indexes
  those arrays. PreNorm variant has no depth-specific routing arrays.
  Do not change loop count before checkpoint load: tensor dimensions
  depend on depth. After strict load, test 1/2/3 passes as **early exit
  ablations**, not as trained smaller checkpoints. Disable cache between
  comparisons or use fresh consistent caches. Four or more passes are
  outside stored routing capacity; no extrapolation claim.
- Code routes only recent residual blocks plus the initial embedding,
  but its Python list still keeps completed blocks during forward; don't
  claim measured activation memory savings. Standard KV cache is indexed
  by effective layer. Derived KV tensor payload for BF16 and batch 1:
  2(K,V) × 2(bytes) × 54 × 4 × 96 = 82,944 bytes/token;
  4096-token context ≈324 MiB, excluding allocator metadata and activation
  memory. This is a dimensional calculation, not a RAM or energy measurement.
- First readiness run: verify every manifest artifact including streamed
  weight SHA-256, inspect executable code before importing, run one model
  at a time locally, perform cached vs uncached next-token comparison,
  record dtype/runtime/RSS and explicit pass count. Require finite logits
  and cache equivalence within predeclared BF16 numerical tolerances.
  Do not use publisher evaluation flag that executes generated code.

## Architecture direction and next experiment

Track two distinctions: learned routing vs exact semantics, and stored
parameters vs executed work. Test the pair at three trained passes first
on frozen exact-scored short completions. Compare both at early exits
1/2/3 only after readiness. Use shared prompt/answer format, same token
budget, per-case outputs and independent parser/verifier, report all regressions.
Separate ability to discover the dependency graph from ability to execute
it: report raw serialization, explicit verified dependencies, exact
symbolic baseline. No single model is presumed the winner. No watts.
