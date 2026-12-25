# Research datasets and resources

This register is for useful external resources that need not have an associated research paper. A listing is not an independent validation or permission to train on all contents. Record immutable revisions, provenance, intended uses and constraints; review licenses and source overlap before creating an experiment. Paper-linked artifacts remain in [data/artifacts.jsonl](../data/artifacts.jsonl).

## OpenFrontier-10K

- **Resource ID:** R-openfrontier-10k
- **Source:** [aimar00/OpenFrontier-10K](https://huggingface.co/datasets/aimar00/OpenFrontier-10K), [pinned revision](https://huggingface.co/datasets/aimar00/OpenFrontier-10K/tree/a130bc6298412a468154910823a5adf918837b6a). API metadata inspected 2026-12-25; card v1.1 dated 2026-12-24. User-supplied resource.
- **Type:** English-language, multi-teacher training data for reasoning, post-training and preference learning. Parquet; four configurations, all train splits. Dataset card reports:

| Configuration | Rows | Potential research use |
|---|---:|---|
| default | 10,051 | Distillation and supervised learning; compare longer reasoning versus concise solutions; 9,791 include rationale traces |
| preferences_clean | 642 | Compare rejected and accepted answers; repetition, factual errors and verifier failures |
| preferences | 1,064 | Full archive including 422 infrastructure-related failures; useful for distinguishing model from environment failures, not clean preference training |
| rollouts | 2,084 | 722 prompt groups, reward and advantage fields; compare verification-aware learning and adaptive effort |

- **Relevant questions:** Q02, Q04, Q05, Q06, Q11, Q12, Q13, Q14. Topics include math, science, AI research, software engineering, kernels, long-context retrieval and calibration. Scope any pilot to benign independently checkable math or graph problems and omit unsafe or unreviewed dual-use samples; never execute dataset-provided code or instructions blindly.
- **Provenance and limitations:** MIT is declared for the publisher's curation, synthetic subsets, labels and packaging; original prompts retain upstream licenses. The card claims programmatic verification and 13-gram decontamination; neither has been independently reproduced here. All splits are for training, not a clean external benchmark. Do not add the clean preference subset to the full archive as extra independent examples. Separate by original source, normalized prompt and rollout group, deduplicate, and check overlap with independent evaluation sources. Teacher traces/labels are not proof of correctness, and token counts are not watts. No files downloaded or models trained in this registration.
- **First proposed use:** Sample a pinned, bounded benign math subset, independently verify exact answer labels, compare a simple short-answer student baseline with verified-response or compact rationale distillation at matched compute, then evaluate on a separately sourced frozen task set. Measure exactness, abstentions, invalid reasoning, runtime, tokens, and total resource cost per accepted outcome. Do not begin paid training or use held-out data for selection. Register a protocol first.
