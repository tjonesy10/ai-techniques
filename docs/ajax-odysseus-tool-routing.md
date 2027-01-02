# Ajax and Odysseus: tool routing and specialization

Source review, 2027-01-02 UTC; no inference or training reproduced. Sources: [project](https://data.pewdiepie.com/), [Ajax model card](https://huggingface.co/pewdsiepie/Ajax-9B), [router model card](https://huggingface.co/pewdsiepie/Ajax-Router), [Odysseus repository](https://github.com/odysseus-dev/odysseus) (AGPL-3.0). The released model is based on Qwen3.5-9B and specialized for the Odysseus tool interface. It has modified refusal behavior; do not adopt that modification, and do not treat model behavior as the authorization boundary.

## Reported comparison

| Benchmark | Base/OpenClaw | Base/Odysseus | Fine-tuned/Odysseus | 4-bit |
|---|---:|---:|---:|---:|
| GAIA | 26.2 | 39.7 | 54.7 | 52.2 |
| BrowseComp | 8.0 | 13.0 | 31.0 | 35.3 |
| WideSearch item F1 | 32.3 | 44.3 | 51.3 | 49.3 |

GAIA gains: +13.5 points at the harness switch, +15.0 at the model-training stage, +28.5 total; the harness accounts for 47.4% of this sequential difference. This is arithmetic on author-reported scores, not a causal factorial decomposition. The two base columns use the modified base, not stock Qwen. The 4-bit GAIA drop of 2.5 points is within the project's reported ±4.3 uncertainty; this does not establish equivalence. No independent per-example receipts or matched end-to-end compute verified. BrowseComp's apparent quantized gain may be sampling variation. Training involved code-derived answers for synthetic tasks, successful teacher runs, low-rank adaptation and answer-reward reinforcement learning. No independent contamination/convergence audit.

## Useful mechanism and limitations

The tool router is a separate 0.8B model with 42 MB adapter, reducing approximately 91 offered tools to eight, reporting 46/48 everyday request successes. An optional deliberation router reports 138/143 correct choices; both require a reported 1.7 GB base and approximately 33 ms per decision on RTX 4090 D. These small panels do not establish out-of-distribution recall or whole-system savings. The route is a shortlist, never an authority decision. The main model's files, adapter, runtime and KV cache are additional; 4-bit GGUF file is listed at 5.8 GB plus adapter, not measured total RAM.

## Transfer to our lab (proposed, not run)

Before changing model weights, freeze a no-effect, read-only synthetic or public-data task panel. Compare full authorized tool catalog, exact type/capability filtering, BM25/semantic shortlist, and a small learned router only if available. Use same model, task seeds, call/output budgets and independent verifier. Record required-tool recall, accepted end-to-end task rate, wrong-tool offers, abstention, follow-up fallback, prompt tokens, latency and total peak resources. Include paraphrase, multi-step dependencies, irrelevant tools, changed tool schemas, and intentionally omitted required tools. An empty shortlist must trigger a safe bounded expansion or hold. Authorization is a separate trusted deterministic gate; no unapproved effects or untrusted tool calls. Then test harness-only versus authorized benign specialization in a full factorial comparison with fixed held-out tasks and account for training cost. This supports the existing W1/W2 compound-worker direction rather than replacing the current Dory/Inkling test backends.
