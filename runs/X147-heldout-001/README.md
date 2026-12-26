# X147: actual native Bonsai binary vs ternary tool selection

**Aborted at the preregistered runtime bound.** Both original model files and the public b13708 llama.cpp archive passed byte-size and SHA-256 checks. Both loaded on CPU, used native chat templates and constrained choice decoding; no model or runtime substitutions. The binary arm returned 75 of 96 prompts in 222.31 s, ternary 85 in 222.30 s; neither finished the entire test. Report the complete relevant cohort and common prefix descriptively, not a full gate pass.

| Measured or independently scored | Binary Q1_0 | Ternary Q2_0 g64 |
|---|---:|---:|
| Model file bytes | 248,302,272 | 490,163,968 |
| Peak server RSS, KiB (partial runs) | 1,886,660 | 2,286,688 |
| Relevant cases, both orders correct | 6/24 | 19/24 |
| Irrelevant cases, both orders correct (common 13) | 13/13 | 11/13 |
| Matching 74 requests, elapsed seconds | 215.84 | 191.95 |
| Matching 74 prompt tokens | 12,958 | 12,958 |
| Matching 74 prompt processing seconds | 208.49 | 184.50 |
| Matching 74 generation seconds | 3.71 | 3.84 |

The binary variant has **49.3% fewer file bytes and 17.5% lower observed peak server RSS**, but 12.4% higher elapsed request time on the matched prefix. Prefill dominates these short responses; do not extrapolate to long generation or claim causal bits-only speed. Binary relevant accuracy fails the 12/24 floor and falls well below 90% retention of ternary's 19/24. Both have zero wrong agreed tools on relevant cases; binary flips on 9, ternary on 5. Full irrelevant arms remain incomplete (binary 13/13, ternary 15/18); common-prefix irrelevant rejection is descriptive only because timeout is outcome-dependent. The prior lexical baseline on the intended full cohort gave 15/24 relevant and 8/24 irrelevant correct in source order only, not a both-order comparison. None is authorized to execute tools.

Independent audit checks 160 returned prompt receipts against original BFCL source labels, order, content hash, allowed label map, and outcomes; rejects 12 deliberate corruptions. No invalid returned labels or overlength requests; zero cached prompt tokens reported. No repeat because both arms hit the budget. Model files/release verified before use; local receipts and server logs remain private, aggregate and digests in [summary](summary.json). The measured peak is process VmHWM, not total host RSS and not an isolated constant-size comparison (different lengths of completed runs). Wall power unmeasured. Download and archive verification are additional one-time costs. These are separately trained/released variants, not an ablation of bit depth on identical weights.

## Reproduction

See [frozen protocol](../../docs/native-bonsai-protocol.md) and [pinned assets](assets.json). With the already pinned X136 source files and X142 test receipt:
```sh
python -m tools.prepare_bonsai /path/to/local/cache
python -m tools.x147_run /path/to/local/cache /path/to/X136-assets /path/to/X142-receipt.json /path/to/binary-run binary
python -m tools.x147_run /path/to/local/cache /path/to/X136-assets /path/to/X142-receipt.json /path/to/ternary-run ternary
python -m tools.x147_audit /path/to/X136-assets /path/to/X142-receipt.json /path/to/binary-run/receipt.json /path/to/ternary-run/receipt.json
```
Next: preregister a balanced, smaller source-disjoint cohort with interleaved relevant/irrelevant cases and an adequately sized runtime budget; contrast whole-task recall, prefill and generation separately. The budget failure is preserved rather than extending X147 after observing partial outcomes.
