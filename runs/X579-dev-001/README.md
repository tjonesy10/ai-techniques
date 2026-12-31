# X579: Eos tokenizer parity

**Decision:** retain the released tokenizer path. All 220 segments across 44 views matched the pinned Rust-backed tokenizer JSON exactly, with and without special-token insertion. All 32 X578 input lengths reproduced, and all candidate endpoints/final queries matched the reviewed released serialization. The warning is not evidence of a tokenizer defect in X578. This is not an inference or accuracy retest.

The optional warning-suggested regex correction changed exactly two segments, both in the fresh Arabic example (prefix and candidate description), reducing the complete row from 111 to 109 tokens and shifting endpoints from [60,77,94] to [58,75,92]. It did not change the X578 inputs. No quality judgment about either segmentation is possible from this test; do not modify default tokenization or claim the previous decision failures were caused by it.

All six integrity gates and primary parity passed; five malformed receipt controls rejected. Default tokenization was reconstructed in a separate process by extracting only the hash-verified, reviewed pure serialization/encoding methods from the release via AST, without importing torch or running the model. The raw and corrected paths use the same underlying Rust tokenizers library, not independent implementations. Audit compares full default IDs, counts, endpoints, hashes and corruption controls; it is not a proof of the semantics of individual vocabulary entries. User-facing special tokens in edge cases are literal test inputs, not authority-bearing messages.

## Reproduce

Protocol and inputs frozen remotely in e08120b8d0f5d5738158c961927ad1d3d78921d4 before tokenization. [Protocol](../../docs/eos-tokenizer-parity.md); [harness](../../tools/x579_tokenizer.py); [separate replay](../../tools/audit_x579.py).

Download the five named source files from the [pinned Eos release](https://huggingface.co/vllm-sr/Decision-1.0-Eos-0.8B/tree/33e3c44f475b2e02a62ef1326e5168e74db3f411), preserving filenames. Digests match the X578 PIN. Install Transformers 5.17.0 and tokenizers 0.23.3 in a separate environment; no torch or weights. Set HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1. Run from repo root:

    python3 -m tools.x579_tokenizer --source /tmp/eos579 --output /tmp/x579.json
    python3 -m tools.audit_x579 --source /tmp/eos579 --results /tmp/x579.json --output /tmp/x579-audit.json

[Full token IDs](results.json), [audit](audit.json), [setup](setup.json), and [loader warnings](tokenizer.log). Main comparison 4.380 CPU / 4.379 wall seconds; separate replay 5.055 CPU / 5.050 wall. Command sequence including imports 13.074 wall seconds, acquisition and package installation excluded (not timed precisely). No paid work or power measurement.

Next: freeze a new independently labeled, text-first typed candidate problem including missing candidates; do not tune or re-score X578. Compare Eos against exact and cheap controls in a real worker where text ambiguity actually matters. Continue looped depth/weight-space work on a competence-qualified specialist; no weight edit or new autonomous adoption justified here.

Repository checks: all seven CONTRIBUTING offline validators passed (4,788 records, 63 pinned resources); the full unit suite ran 710 tests, 709 passed and one skipped. The focused receipt regression passed separately. The suite's simulated quote fixture does not represent spending.
