# X505: stronger model fails balanced arithmetic qualification

**Development admission failed; no pretrained intervention.** [Protocol](../../docs/weight-space-competence-admission.md) and [preregistration](preregistration.json) frozen locally in 9cceaeb before inference began; exact tree published as 164fa5b5980c13706ab169b6d9fe72c2dd96ab4f during measurement. Actual Qwen2.5-0.5B-Instruct 494,032,768 parameters in stock Qwen2ForCausalLM, float32 CPU, safetensors verified using pinned LFS SHA256 (988,097,824 bytes), all six selected assets verified against pinned Hub tree/blob digests. Exact X504 exclusions reconstructed from the prior tokenizer. The source facts and arithmetic are 64 new independent groups, not 256 independent tasks. Two formats and two opposite label orders per group; four choices each.

| Format/domain | Original order | Reverse order | Both correct |
|---|---:|---:|---:|
| Raw factual | 29/32 | 29/32 | 28/32 |
| Chat factual | 29/32 | 30/32 | 29/32 |
| Raw arithmetic | 11/32 | 10/32 | 3/32 |
| Chat arithmetic | 7/32 | 9/32 | 0/32 |

All 256 unrestricted top tokens equal restricted predictions, so forced format is not the cause of failure. Descriptive post-run label bias: chat arithmetic selects B 54/64, A 10/64, never C or D; 24/32 pairs retain identical label despite reversed options, 0/32 preserve answer content. Raw arithmetic repeats the label in 18 pairs, preserving answer content in four. Factual chat preserves answer content in 31/32. This is a direct multiple-choice diagnostic, not free-form math or a quantitative conclusion about all model abilities.

Neither format passes the frozen >=24/32 both domains in each order and >=23/32 both-order gate. This rules out proceeding with this frozen model/format for the specific lesion test; does not establish absence of math representations or selective specialists. Stop model/prompt fishing. For bounded exact calculations, use a verified algorithm or compiled weight-space program with exact state; assess natural-language acquisition and route selection independently. Continue the approved looped Dory/Inkling path where competent on fresh real tasks, and revisit pretrained specialist sufficiency only when a genuinely competent checkpoint/backend is available. Do not use the held-out X504 set or this development cohort to claim new improvements.

Official full-vocabulary forward matched restricted readout on two controls (max absolute error 0). Independent source/arithmetic label recount covered 256 receipts, rejected 1,024 altered receipts; raw logits presented are model observations, not independently reconstructed full forward. Load 2.887 CPU s; full backbone and head 473.318 CPU s, peak RSS 3,361,780 KiB. CPU timing includes source-independent output-head control, no comparison to X504 timing given different test size and model. No wall-power estimate, no compute purchased.

## Reproduce

Use local verified files per [assets](assets.json); model tree metadata at https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775?expand=true. Original countries data and old tokenizer as in [X504](../X504-heldout-001/README.md). Stock CPU Torch 2.7.1+cpu, Transformers 4.53.3, tokenizers 0.21.1, safetensors 0.5.3.
```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 python -m tools.x505_admission /tmp/x505-model /tmp/x505-tree.json /tmp/x505-countries.json /tmp/x505-old-tokenizer.json /tmp/x505-result.json
python -m tools.x505_verify /tmp/x505-model /tmp/x505-countries.json /tmp/x505-old-tokenizer.json /tmp/x505-result.json /tmp/x505-verification.json
python -m unittest discover -s tests -p test_x505_admission.py -v
```
The database is not redistributed. [Primary numerical receipts](results.json), [verification](verification.json), [descriptive label bias](descriptive-bias.json).

Separate-model-load repeat: all 256 choices and unrestricted top IDs identical (True); exact candidate logits and asset bindings (True), maximum candidate logit difference 0; [repeat](repeat.json). Full pinned-dependency regression **525 tests passed** (15.498 s). An earlier concurrent run during dependency installation had incomplete imports and stale derived findings; rerun after install and regeneration passed. Corpus, preregistration, resources and Markdown link checks passed.
