# X563: native small LastKV CPU implementation qualification

Pin upstream MIT LastKV at `16481546c8b85acbe2e6f663ad0b69990330e0e4`.
Review native text execution path, use only trusted PyTorch 2.8.0 CPU
distribution, no model downloads, weights, GPU kernels or remote code.
The harness bypasses eager unrelated multimodal and ops package initializers;
the actual native text classes and CPU attention functions are unchanged.
This is a development qualification on generated random tokens, not language
competence, benchmarking the released Qwen checkpoint, or a trained-model result.

Use exact author smoke dimensions: four layers, width 64, four query/two KV
heads, vocab128, FF128, chunk8, donor index2, sliding_1c, default non-shared
projection, no other adapters. Three fixed seeds 56301–3. Two AdamW updates on
2x24 random tokens, same weights within each comparison. Check loss and gradient
finiteness and nonzero gradients. Draw eight lengths 7,8,9,15,16,17,25,65 before
evaluation. Both contiguous and incremental native results must match a
token-major oracle, which retains full per-layer lists, selects explicit
positions, uses same projections and rotary but no native caching/attention.
Compare force_full_kv to separately computed full-history oracle. Full-KV is
an architectural comparator, not expected to equal shared history. Single
tokens, chunks of 8 and irregular 3/7/2/8/1 cover straddles and ring wraps.
Alter second half of each input, check prefix unchanged. Pack three documents
5/11/25, compare independently processed and change first doc only.

Six gates: (1) six training losses finite and all present gradients finite,
nonzero gradient count >0; (2) native contiguous and full-KV vs independent
oracle max logit difference <=1e-5 all 24 length/seed combinations; (3) all
72 incremental results and sequence lengths agree within 1e-5; (4) no prefix
or packed-document interference beyond 1e-5; (5) all actual storage bytes
agree with reported and formula 256*(n+3*8), compare at same n against
256*4*n; (6) two independent processes reverse length evaluation order,
same parameter count and per-schedule output digests and loss. Retain every
failed gate, no tolerance tuning. Record CPU and RSS including all model
work, no speed adoption claim (different algorithms/storage, tiny random
model; not a trained matched-quality comparator). Stop: 120s per replay,
no paid compute. Next only if integrity holds: matched native training
quality on an independent synthetic language task and then real text.
