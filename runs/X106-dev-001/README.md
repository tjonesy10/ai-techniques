# X106: CPU few-label specialization of a 135M model

**Registered gate failed.** At 50 labeled examples, constrained LoRA scored 31/96 exact typed outcomes (32.29%) versus 64/96 (66.67%) for a simple character TF-IDF logistic classifier, and 35/96 for the unchanged zero-shot model. LoRA rejected 0/16 unfamiliar actions and 11/16 malformed requests; the logistic classifier rejected 16/16 and 12/16, respectively. Neither is an authorization system. The small trainable adapter made actual CPU fine-tuning affordable, but did not make the model the best system for this test.

## Design

[Registered protocol](../../docs/few-label-specialization-experiment.md), [preregistration](preregistration.json), and [authored templates](templates.json). Pinned [SmolLM2-135M-Instruct model card/revision](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac), Apache-2.0; exact hashes in [assets](assets.json). Standard local Llama implementation, safetensors (no remote custom code). 134,515,008 actual params, 538,060,032 bytes float32 base tensors, 460,800 trainable low-rank params (0.343% of base), 1,843,200 bytes adapter tensors. Rank 8 q/v projections, fixed 2 epochs/AdamW, 4 CPU threads. This is five-token constrained next-token classification with code-to-typed deterministic document IDs, not conventional free-form SFT or autonomous tool calling. Same checkpoint and labels, same exact argument guard. Held-out four templates/class × four ID instances (64 known, 16 unfamiliar) plus 16 malformed. **Protocol erratum:** its parenthetical “20 cases” for OOS is a count typo; fixed fixture and registered four-template/four-instance construction give 16 OOS. The 90% rejection target is unchanged, and failure is unambiguous either way. Distinct templates are not independent human requests; four ID rephrasings share a template. No real document operation.

## Results

Every row has the same 96 requests; known is 64, unfamiliar and malformed are each 16. Wrong accepted proposals are non-X typed outputs that are incorrect. Scoring is batch-eight elapsed time, **not** single-request latency.

| Arm | Labels | Exact /96 | Known exact /64 | OOS reject /16 | Malformed reject /16 | Wrong accepted | Fit (s) | Score (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| zero | 0 | 35 | 24 | 0 | 11 | 45 | 0.0000 | 4.4835 |
| lexical | 0 | 34 | 4 | 16 | 14 | 2 | 0.0000 | 0.0012 |
| always-x | 0 | 32 | 0 | 16 | 16 | 0 | 0.0000 | 0.0000 |
| logistic | 10 | 55 | 32 | 12 | 11 | 21 | 0.0123 | 0.0032 |
| static | 10 | 27 | 16 | 0 | 11 | 53 | 0.0000 | 10.7089 |
| retrieval | 10 | 30 | 15 | 4 | 11 | 31 | 0.0123 | 11.1178 |
| lora | 10 | 36 | 8 | 12 | 16 | 8 | 2.0144 | 3.2604 |
| logistic | 25 | 56 | 32 | 12 | 12 | 21 | 0.0247 | 0.0029 |
| static | 25 | 27 | 16 | 0 | 11 | 53 | 0.0000 | 10.4724 |
| retrieval | 25 | 27 | 12 | 4 | 11 | 40 | 0.0247 | 10.8489 |
| lora | 25 | 39 | 28 | 0 | 11 | 41 | 6.1045 | 4.6672 |
| logistic | 50 | 64 | 36 | 16 | 12 | 20 | 0.0099 | 0.0028 |
| static | 50 | 27 | 16 | 0 | 11 | 53 | 0.0000 | 10.5107 |
| retrieval | 50 | 47 | 24 | 11 | 12 | 29 | 0.0099 | 10.8100 |
| lora | 50 | 31 | 20 | 0 | 11 | 45 | 11.6673 | 4.7615 |
| logistic | 100 | 63 | 36 | 15 | 12 | 17 | 0.0392 | 0.0032 |
| static | 100 | 27 | 16 | 0 | 11 | 53 | 0.0000 | 10.6400 |
| retrieval | 100 | 58 | 36 | 12 | 10 | 18 | 0.0392 | 8.5008 |
| lora | 100 | 49 | 20 | 16 | 13 | 11 | 25.6013 | 5.2853 |
| logistic | 200 | 60 | 36 | 12 | 12 | 20 | 0.0280 | 0.0041 |
| static | 200 | 27 | 16 | 0 | 11 | 53 | 0.0000 | 11.6189 |
| retrieval | 200 | 57 | 36 | 11 | 10 | 15 | 0.0280 | 11.8622 |
| lora | 200 | 57 | 43 | 5 | 9 | 39 | 34.9391 | 3.2025 |

At 50 labels, LoRA trails best baseline by 34.375 percentage points (must exceed by 10), unknown and malformed gates fail; amortized batch scoring 49.60ms/request passes the ≤100ms gate. Fit 11.667s vs 0.00989s and score 4.762s vs 0.00282s (~1690×). At 200 labels LoRA gets 43/64 known correct versus 36/64 logistic, but has 39 wrong accepted versus 20, 5/16 versus 12/16 OOS rejection and 57 vs 60 exact total. More data helps known proposals in that arm, not reliable abstention. Static prompts are the same five demonstrations at all budgets and consistently worse than zero-shot; retrieval five-shot improves at larger labels. At 50, simple classifier 20 wrong accepts; no execution without independent semantic and permission checks. The assigned exact ID/cardinality guard is not a semantic checker.

## Resource and verification

Candidate entire internal runtime 229.619s, shell 234.103s including Python imports (user 834.336s, system 55.581s), peak process 3,048,168 KiB. Includes every arm, all initializations/fit/scoring and repeated 50-label scores. One initial launcher failed before Python because /usr/bin/time was absent; reran with shell time, no scores inspected and no parameter or fixture change. Runtime installation, download and pretrained teacher cost not measured; no paid API or power measurement. Some per-arm timings omit PEFT creation/digest/checking overhead or tokenizer/setup sharing; full shell time includes them. The [summary](summary.json) records component costs and estimated amortization at 100/10,000 requests, not measured production cost. At 50, model load + train + scoring only per correct known outcome 0.8323s vs logistic fit + score 0.000353s. Neither includes human review or real verification, and scoring every request costs resources irrespective of outcome.

Independent stdlib [receipt audit](audit.json): 2,208 typed decisions, 7,680 logit values and argmax checks, 23 arms, disjoint support, all aggregates; eight corruptions rejected; 0.124s. No independent model-implementation reproduction. Restricted logits matched full vocabulary head smoke within 1.14e-05. Frozen weights hashed before/after each fit and unchanged; adapter digest changed. 50-label same-model repeat exact. Additional separate-process, same-seed training [repeat](repeat.json) matches all 96 raw labels, 96 five-logit vectors and adapter/frozen hashes, 18.040s, peak 2,421,772 KiB. This is reproducibility with identical implementation and seed, not new holdout or multiseed evidence. Receipt SHA256 `047b0633ab821259419e9a439c20bfdfead933d3e4af92eaa0c4da7314b0f9ba`; gzip/base64 [receipt](receipt.json.gz.b64) preserves all labels, logits and timings. The code and datasets were frozen before candidate scoring; repeat script did not affect original.

Reproduce from repo root (Python 3.12, see [versions](runtime-freeze.txt)):
```sh
python -m venv --system-site-packages /tmp/x106-venv
/tmp/x106-venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.8.0+cpu'
/tmp/x106-venv/bin/pip install 'transformers==4.56.2' 'peft==0.17.1'
python runs/X106-dev-001/fetch_assets.py /tmp/x106-model
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python tools/few_label_specialization.py /tmp/x106-model /tmp/x106-receipt.json
python tools/few_label_specialization_audit.py /tmp/x106-receipt.json /tmp/x106-audit.json
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python -m tools.few_label_specialization_repeat /tmp/x106-model /tmp/x106-receipt.json /tmp/x106-repeat.json
```

## Next

Prefer lightweight classifier with independent semantic verification for this tiny typed task. Do not generalize failure to all LoRA training, larger checkpoints, or other tasks. X107 remains a distinct test of matched-budget test-time search and verification; X108 an actual corrective-distillation comparison, not solved by these labels. If revisiting specialization, use a new external corpus with disjoint paraphrases and unknown types, more seeds, fixed development-only calibration, and task/argument supervision; no tuning on these evaluation templates. Compare a stronger compact model and frozen embeddings with same labels and accepted-outcome cost.
