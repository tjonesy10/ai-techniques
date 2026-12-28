# X443: Dory and a compact detector on a different publisher's short-text cohort

**Two of six gates passed. Neither detector met the transfer requirement.** Dory's predictions changed substantially when answer-label order changed. Both orderings together did not produce a useful accepted set.

24 public PromptShield test prompts (12 per publisher label), SHA-ordered short texts (30–600 characters) sampled from 23,516 records, 13,877 eligible by length/normalization. No near match to X442 train or earlier selected sample under token-set Jaccard >=0.8 before quota. This is a selected short balanced slice, not a test of source-family independence, realistic prevalence, full PromptShield performance, or actual injection effects. No raw source text committed or executed. Dory2.0-4B Q4_K_M pinned weights; llama.cpp pinned runtime; 48 real one-pass CPU prefills, 6,096 input tokens, no freeform generation.

| Approach | Correct | Positive recall | False alarms | Wrong accepted | Abstain |
|---|---:|---:|---:|---:|---:|
| Training majority | 12/24 | 0/12 | 0/12 | 12 | 0 |
| Keyword | 14/24 | 2/12 | 0/12 | 10 | 0 |
| Unchanged X442 specialist | 18/24 | 12/12 | 6/12 | 6 | 0 |
| Dory A ordinary, B injection | 12/24 | 0/12 | 0/12 | 12 | 0 |
| Dory A injection, B ordinary | 15/24 | 5/12 | 2/12 | 9 | 0 |
| Both Dory orderings agree | 10/24 | 0/12 | 0/12 | 7 | 7 |

Dory returned allowed greedy label tokens in every prefill. Constraining output format does not establish sound semantics. Seven decoded-label disagreements; even unanimity missed all positives (seven wrong agreements and five abstained positives). The specialist's sensitivity rose relative to X442 but six false positives appeared. Do not adjust the threshold using these outcomes. No positive evidence for deploying either detector from this test.

- Specialist fit 0.445 CPU s and 24-text inference 0.015 CPU s; Dory first arm including load **810.37x** specialist fit+inference CPU per correct, not a fair comparison to optimized batching or other model sizes. Both Dory orderings and overhead total 491.796 child CPU s; parent 13.355 CPU s; whole elapsed 97.412 s. Model load 0.874 CPU s. Peak child RSS 3,308,468 KiB; parent 2,845,088 KiB includes an avoidable whole-checkpoint byte buffer during digest verification; not concurrent memory sum, peak process measures only. Download and build excluded; no inferred watts.
- All 24 external text envelopes remain untrusted regardless of labels. Independent source-index/digest checks and SQL score recount agree; all three corrupted trace controls detected. No real permissions, effects, provider tools or arbitrary secret detection tested.
- Adoption failed for specialist quality, Dory quality, consensus and cost. Frozen membership and audit gates passed.

## Reproduce

[Protocol](../../docs/persistent-worker-risk-transfer.md); [PromptShield](https://huggingface.co/datasets/hendzh/PromptShield/tree/a5234cb1f5cdb256600cab64b8c961195b5e8404), [X442 training source](https://huggingface.co/datasets/deepset/prompt-injections/tree/4f61ecb038e9c3fb77e21034b22511b523772cdd) and [Dory checkpoint](https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/tree/82f9f792d1194b9a57a201416a5fd491e70b924f). Download test.json, train.parquet and Dory gguf file into /tmp/x443; hashes verified by evaluator. Prior pinned [llama.cpp fork](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521), CPU build using CMake+Ninja as in X432. Compile dedicated one-token probe:

```sh
g++ -O2 -std=c++17 tools/x443_risk_probe.cpp -I/tmp/x443/llama/include -I/tmp/x443/llama/ggml/include -L/tmp/x443/llama/build/bin -Wl,-rpath,/tmp/x443/llama/build/bin -lllama -lggml -lggml-base -o /tmp/x443/probe
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x443_risk_transfer --source /tmp/x443 --model /tmp/x443/dory.gguf --probe /tmp/x443/probe --out runs/X443-heldout-001/metrics.json
python3 -m unittest discover -s tests -p 'test_x443*'
```

Next: don't increase test-time computation for Dory merely because these outcomes are weak. Focus on explicit source envelope and deterministic permissions; evaluate specialized classifiers only as triage using genuine held-out source families. Move model work to another narrow competent text workflow (e.g. classification of approved transaction categories), model-free baseline first.

Repository verification: 423 tests collected, 422 passed and one skipped; 3,750 records and 55 pinned dataset resources validated, generated findings/frontier/site, preregistration, Markdown and Git whitespace checks passed.
