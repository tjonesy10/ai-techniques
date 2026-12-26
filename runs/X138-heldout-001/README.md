# X138: compact tool-calling generator (aborted)

The experiment stopped under the registered runtime budget. General SmolLM2-135M-Instruct using the specialist publisher's common plain prompt took 162.545s (peak 1,345,332 KiB), generated 2,510 tokens across 28 attempted cases, and produced no valid-format draft. Another eight exceeded 1,024 input tokens and were held; 24 relevant/12 irrelevant total. The general output census was independently recounted.

The purpose-trained 135M specialist hit the 180-second CPU arm timeout (exit 124) without emitting a complete receipt. No specialist quality or relative improvement is established; cannot accept/fail accuracy gates from incomplete comparison. Full corruption controls and repeat not performed. Initial schema alias preflight stopped before model inference, fixed in separate commit (see [preflight](preflight.md)). Do not extend the registered cap retroactively. General model performance reflects the shared raw specialist prompt, not its native chat template.

The result reveals a resource limitation: even a 135M autoregressive model with full tool schemas and bounded generation can be expensive. Register a new comparison on a shorter prompt budget/grammar-constrained step or faster pinned quantized implementation, retain all held requests and include setup/search cost.

## Reproduction

See [protocol](../../docs/tiny-tool-generator-protocol.md), [preregistration](preregistration.json), [specialist assets](specialist-assets.json), and [summary](summary.json). The general model assets are pinned in X106. Local only, no calls executed or source contents published.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
args=(/tmp/x136-assets /tmp/x136-out/receipt.json /tmp/x137-out/receipt.json)
timeout 180 python -m tools.x138_run "${args[@]}" /tmp/x106-model runs/X106-dev-001/assets.json /tmp/x138-general
timeout 180 python -m tools.x138_run "${args[@]}" /tmp/x138-model runs/X138-heldout-001/specialist-assets.json /tmp/x138-special
```
