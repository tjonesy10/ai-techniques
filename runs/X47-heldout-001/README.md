# X47 fixed public-slice model diagnostic

Registered before inference: 716fa97ada80148c499f29a9ed30856ac005ba95. Model Qwen2.5-0.5B-Instruct Q4_K_M, pinned llama.cpp b13708 CPU, four threads, greedy letter grammar. Twelve fixed HiddenBench tasks, paired forward/reverse options, 72 uncached calls.

| Evidence | Correct / 24 | Both orders correct / 12 | Input tokens | Total call seconds | Seconds / correct |
|---|---:|---:|---:|---:|---:|
| Shared only | 4 | 2 | 7666 | 29.63 | 7.41 |
| All unique | 2 | 1 | 10378 | 38.50 | 19.25 |
| Repeated shared plus all hidden | 2 | 1 | 16770 | 67.05 | 33.53 |

Unique versus repeated evidence lowered input tokens 38.1% and call elapsed 42.6%, with no accuracy gain or loss in any of the 24 paired outcomes. Unique versus shared-only lost two correct outcomes, gained none; more information did not help this model. A post-run constant-first-option baseline answers 6/24 in each arm; all three arms underperform it. 69/72 responses select the first or last option. This is a negative decision-quality result, not proof that hidden information or teams are ineffective. Do not mistake exact transport for sound inference. The model, prompt format, and small public sample limit generalization. The paired option orders are correlated, and no independent team deliberation took place.

Independent verifier reconstructs prompt hashes and source gold, checks all 72 receipts and rejects five corrupted controls. All prompts matched actual prefill token counts, cache_n=0, no truncation, maximum 1011 tokens. Runtime 136.50s from recorded start through completion, including readiness and overhead. No paid inference, energy or power measured. All timings specific to this process and hardware, no dollar estimate.

Reproduce on CPU:
```sh
python3 tools/prepare_model_runtime.py /tmp/x47-model
curl -L https://raw.githubusercontent.com/EonHao/AgentEcho/c82d4d5c14785ca36d19d061e9c5aa5ddc4bca50/data/raw/hiddenbench/benchmark.json -o /tmp/hiddenbench.json
# Choose the verified model and llama-server paths from the preparer.
python3 benchmarks/hiddenbench_model/evaluate.py --data /tmp/hiddenbench.json --model "$MODEL" --server "$SERVER" --out /tmp/X47-reproduction
python3 benchmarks/hiddenbench_model/verify.py /tmp/X47-reproduction/receipts.jsonl /tmp/hiddenbench.json
```
The preregistered stop was 240s for the evaluator and 60s for the verifier. See protocol and runtime/metrics receipts. Next: pre-register a stronger decision model and a model-free evidence/constraint baseline on a distinct slice; require improved correctness over both before adopting an aggregation policy.
