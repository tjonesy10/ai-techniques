# X36: Genuine local small-model proposals — negative result

Registered commit 967879110c3148d6736c5d529e096b18a4295e37. Executed 48 actual local inference calls using Qwen2.5-0.5B-Instruct Q4_K_M and pinned llama.cpp b13708, four CPU threads, greedy, no prompt cache. Six authored theories, four input forms apiece. No retries or prompt tuning after the run.

| Method | Supported correct / 12 | Supported wrong | Supported abstain | Unsupported accepted / 12 |
|---|---:|---:|---:|---:|
| Model direct label | 5 | 7 | 0 | 12 |
| Model text + exact proof only | 2 | 2 | 8 | 1 |
| Model text + source replay + exact proof | 0 | 0 | 12 | 0 |
| No-model checked normalizer + proof | 12 | 0 | 0 | 0 |

**None of the twelve supported model targets exactly matched the registered canonical target.** Two apparently correct proof-only answers were answers to modified theories. Example: the user input 'Mira is kind. Mira is calm, if Mira is kind $query$ Mira is calm.' has the true answer. The model instead returned 'mira is calm. if mira is calm then mira is kind $query$ mira is kind.' That is also provably true, but it has changed the premise, causal direction and query. A second candidate answering unknown replaced 'Theo sees Ada' with 'Theo likes Ada' and changed the rule. A model-generated answer to the existential input invented blue facts and changed its query. These are not equivalent proofs of the supplied problem.

The guarded proposal path successfully refuses every malformed/altered target, but contributes **zero** useful answers. The no-model path is strictly preferable for this constrained grammar with these prompts and checkpoint. Do not treat the guard as a capability gain. For the next model experiment, separate low-cost *selection* of allowable operations from free-form rewriting, and compare on genuinely ambiguous/out-of-grammar input where a proposal can help a reviewer without automatic release. This exact grammar already has a complete deterministic baseline; do not optimize the model to merely imitate it.

24 direct calls: 2,922 input tokens, 48 generated, 12.17 s summed wall time. 24 proposal calls: 5,034 input, 287 generated, 24.95 s. Total elapsed including startup 38.02 s. All cache counts zero. A short unit-test suite ran concurrently during part of the inference run; elapsed counts are descriptive and not a clean hardware performance benchmark. No measured power.

Independent fixed table verified all 24 rows, exact target and checked decisions, model direct mapping, and rejected two deliberate mutations. Certificate-only labels were produced by the existing exact solver/checker, not independently translated from general language. This is a small controlled developmental workload and one model/prompt; no broad claim about stronger models, open language, independent human judgment, or energy.
