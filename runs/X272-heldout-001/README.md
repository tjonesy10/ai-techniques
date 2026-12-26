# X272: external OpenBookQA evidence context

[Frozen protocol](../../docs/openbook-evidence-models.md), [original dataset paper](https://aclanthology.org/D18-1260/), [pinned source](https://huggingface.co/datasets/allenai/openbookqa/tree/388097ea7776314e93a529163e0fea805b8a6454). Same X271 two models, one token next-token selection. Twenty-four deterministic fresh-to-lab author test questions, all four context treatments for both models: **192 actual model forwards, 384 scored selections**. No model training, weight updates, power, GPU or spending. No missing or failed forwards; no tuning/retries.

## Results

| Model | Condition | Constrained /24 | Raw /24 | Raw invalid | Paired gains / losses (constrained) | Prompt tokens | Case CPU seconds / correct* |
|---|---|---:|---:|---:|---|---:|---:|
| Dory1 | Direct | 17 | 17 | 0 | — | 862 | 5.59 |
| Dory1 | BM25 | 21 | 21 | 0 | 6 / 2 | 1162 | 5.65 |
| Dory1 | Oracle | 22 | 22 | 0 | 6 / 1 | 1172 | 5.61 |
| Dory1 | Control | 18 | 18 | 0 | 3 / 2 | 1177 | 6.63 |
| Inkling3 | Direct | 9 | 3 | 19 | — | 906 | 63.81 |
| Inkling3 | BM25 | 17 | 14 | 5 | 8 / 0 | 1227 | 38.62 |
| Inkling3 | Oracle | 19 | 14 | 6 | 11 / 1 | 1234 | 32.93 |
| Inkling3 | Control | 18 | 14 | 6 | 9 / 0 | 1242 | 39.19 |

* Case CPU plus full shared BM25 setup and retrieval when relevant (1.546+0.104 s charged once per model as stand-alone usage). Model case measurements exclude shared loader/cleanup, included in full process below. Oracle/control CPU excludes corpus selection and does not imply real retrieval cost. 1,294 unique normalized training facts, all 24 oracle facts present; BM25 exact match 5/24, not a semantic-recall measure.

| Model | Full process CPU seconds | Wall seconds | Peak RSS KiB |
|---|---:|---:|---:|
| Dory1 | 458.43 | 81.71 | 3,298,880 |
| Inkling3 | 2,564.39 | 506.77 | 7,212,056 |

Dory's BM25 raises correct answers 17→21 and exceeds the control by three but loses two prior correct cases, and slightly raises adjusted CPU per correct. Oracle 22/24 loses one and slightly increases case CPU/correct. Neither passes the full gate. Inkling BM25 9→17, no regressions and lower CPU/correct, but scores one lower than the length-matched control, so evidence-specific gate fails. Its oracle and control satisfy purely numeric improvement gates; neither is a deployable retrieval method. The control itself may be useful or incidentally relevant. Raw Inkling direct produced 19 non-label tokens; restricted decoding selects a label even when the model would continue writing instead. One-token raw completion is deliberately narrow and disadvantages models trained with different dialogue/reasoning styles. Do not infer general quality ranking or superiority from this.

## Verification

Independent main-file audit checks all 500 main/additional identities, exact 24-source-ID selection, 96 prompt templates and hashes against pinned source, 192 forward records and both label selections, and five label-parsing controls. No missing case, all timestamps nonnegative finite. It does not independently replicate model or BM25 ranking. Holdout is public and new to this lab, not guaranteed absent from model pretraining. The raw prompt corpus is intentionally not redistributed: Hub card data license unknown. Manifest records source IDs and hashes and receipts store generated answer tokens. Reconstruct from the pinned files through the registered code. Full runtime logs remain uncommitted; compact metadata excerpts identify loaded layers. 

## Next
The most useful next question is whether Inkling's formatting failure can be fixed with the **official chat template and multi-token answer generation** without relying on forced-choice logits, followed by fresh source IDs. Include the raw completion as a matched baseline. Test the same source-backed context methods on a fresh cohort only after freezing the prompt and output-budget policy. Separately compare lexical retrieval against a semantic retriever at a measured end-to-end budget; measure fact recall and answer correctness, not assume retrieval from control gains.
