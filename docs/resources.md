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
- **Provenance and limitations:** MIT is declared for the publisher's curation, synthetic subsets, labels and packaging; original prompts retain upstream licenses. The card claims programmatic verification and 13-gram decontamination; neither has been independently reproduced here. All splits are for training, not a clean external benchmark. Do not add the clean preference subset to the full archive as extra independent examples. Separate by original source, normalized prompt and rollout group, deduplicate, and check overlap with independent evaluation sources. Teacher traces/labels are not proof of correctness, and token counts are not watts. No files were downloaded or models trained during initial registration. X74 later downloaded the hash-pinned main file for a 14-row final-answer audit; 11 blind matches, two unresolved, one auditor interpretation discrepancy resolved post-reveal. [X74 report](../runs/X74-dev-001/README.md). No training yet.
- **First proposed use:** Sample a pinned, bounded benign math subset, independently verify exact answer labels, compare a simple short-answer student baseline with verified-response or compact rationale distillation at matched compute, then evaluate on a separately sourced frozen task set. Measure exactness, abstentions, invalid reasoning, runtime, tokens, and total resource cost per accepted outcome. Do not begin paid training or use held-out data for selection. Register a protocol first.

## Hugging Face candidate catalog (2026-12-25)

The [machine-readable catalog](../resources/huggingface.jsonl) records OpenFrontier-10K and 25 additional datasets with pinned revisions, role, research-question IDs, priority, source-declared license and admissibility conditions. HF API metadata and publisher descriptions inspected; no dataset payloads downloaded, no harness code executed. Public visibility is not unrestricted licensing, and publication is not independent validation. A/B/C are **priority for review**, not permission to execute: A = promising next pilot, B = complementary, C = blocked/conditional or lower-confidence. Gated data is deferred. Exclude unreviewed security, medical, or other dual-use tasks; all tools must be inert or locally sandboxed.

| Priority | Dataset and pinned revision | Role | Why it fits |
|---|---|---|---|
| A | [nvidia/OpenMathReasoning](https://huggingface.co/datasets/nvidia/OpenMathReasoning/tree/d3d08664755704f422af97d43a7ff0ded4bd95df) | training | 306K unique math problems; multiple CoT, tool-integrated, and solution-selection traces. |
| A | [xiaowu0162/longmemeval-cleaned](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/tree/98d7416c24c778c2fee6e6f3006e7a073259d48f) | evaluation | Timestamped conversation questions, answer sessions, oracle/small/medium histories. |
| A | [ai-hyz/MemoryAgentBench](https://huggingface.co/datasets/ai-hyz/MemoryAgentBench/tree/7ea066982b140a19337e17e60d45d4076e042faf) | evaluation | Accurate retrieval, conflict resolution, long-range understanding and test-time learning. |
| A | [ant-intl/MPB_Missing-Premise-Benchmark](https://huggingface.co/datasets/ant-intl/MPB_Missing-Premise-Benchmark/tree/5465d36698e82d980c3886685a944c5976e8348d) | evaluation | 274 human-reviewed underdetermined problems. |
| A | [google/IFEval](https://huggingface.co/datasets/google/IFEval/tree/966cd89545d6b6acfd7638bc708b98261ca58e84) | evaluation | 541 prompts with mechanically checkable instructions. |
| A | [gorilla-llm/Berkeley-Function-Calling-Leaderboard](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/tree/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda) | evaluation | Function-call evaluation; pinned release files include multiple, parallel and irrelevant cases. |
| A | [SeerRay-Lab/TAE-Bench](https://huggingface.co/datasets/SeerRay-Lab/TAE-Bench/tree/b8d111a17a6b6bcf9b0c9925a4650b3cb2064990) | evaluation | 191 long-horizon multimodal tasks with evidence-graph-based tool-call grading. |
| A | [ScaleAI/cooperation-bench](https://huggingface.co/datasets/ScaleAI/cooperation-bench/tree/63b7a0ae359942b23df7a481ddcaa8a9f2db3133) | evaluation | Simulated company, 25 public of 75 tasks; coworkers and changing requirements. |
| A | [ybkim95/teambench](https://huggingface.co/datasets/ybkim95/teambench/tree/8e6a393ffa8da5a18c90928f08d7ef3a63cdd743) | evaluation | 851 task templates, 931 seeded instances, role-separated planner/executor/verifier. |
| B | [open-thoughts/OpenThoughts3-1.2M](https://huggingface.co/datasets/open-thoughts/OpenThoughts3-1.2M/tree/61bcf9d4eb38b30295efc2021227a63cc5bb34c8) | training | Large math, code and science reasoning corpus (~1.2M examples). |
| B | [openai/mrcr](https://huggingface.co/datasets/openai/mrcr/tree/f4c69fae7cf81f7ca26b9fee34b392a50f6b8a1d) | evaluation | Repeated-needle co-reference at different context lengths. |
| B | [TAUR-Lab/MuSR](https://huggingface.co/datasets/TAUR-Lab/MuSR/tree/7c365b439a222150f317764d4f16ae6c96d7d94a) | evaluation | Synthetic natural-language multi-step reasoning; use benign object-placement or team-allocation tasks. |
| B | [bigcode/bigcodebench](https://huggingface.co/datasets/bigcode/bigcodebench/tree/b74c0d0bf70d2c0bc459be537895cca163007f1a) | evaluation | 1,140 library-oriented tasks in two prompt styles with tests. |
| B | [openai/gsm8k](https://huggingface.co/datasets/openai/gsm8k/tree/740312add88f781978c0658806c59bc2815b9866) | training/evaluation | 8.5K school arithmetic word problems; separate train and test. |
| B | [AliceKJ/IdeaTrail](https://huggingface.co/datasets/AliceKJ/IdeaTrail/tree/56a26582c8723992ce1e9e289953e24e03977aa7) | training | 1,170 multi-turn scientific ideation trajectories with role exchanges and artifacts. |
| B | [6cf/liveideabench-v2](https://huggingface.co/datasets/6cf/liveideabench-v2/tree/163d44a56b4e2a01b4e701dcbe3417dcae7d7562) | evaluation | Scientific creativity prompts and model-scored evaluation dimensions. |
| B | [LongmemOS/longmemos-benchmarks](https://huggingface.co/datasets/LongmemOS/longmemos-benchmarks/tree/5010fd489715e8ba90a0cbb6394662316974ea53) | audit reference | Published audit ledgers of 10,957 questions across five source memory benchmarks. |
| C | [PrimeIntellect/INTELLECT-3-RL](https://huggingface.co/datasets/PrimeIntellect/INTELLECT-3-RL/tree/a9eb9183224cec63fe9a71e7a3a80cff14868624) | training | Code, logic, math and science reward-oriented data; source has difficulty/pass-rate field. |
| C | [tasksource/proofwriter](https://huggingface.co/datasets/tasksource/proofwriter/tree/ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd) | evaluation/training | Natural-language facts/rules with truth labels and proof fields; repackaged dataset. |
| C | [facebook/AbstentionBench](https://huggingface.co/datasets/facebook/AbstentionBench/tree/af06080e2cbfff73f02a7c33135e5567d6f7ce6a) | evaluation | 20 datasets spanning situations where the system should abstain. |
| C | [Kirito-Lab/EntCollabBench](https://huggingface.co/datasets/Kirito-Lab/EntCollabBench/tree/df95c87317863d507f229df190b2c0a29c4e4afc) | evaluation | Simulated enterprise tools, approval and delegation workload. |
| C | [princeton-nlp/SWE-bench_Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) | evaluation | 500 human-validated issue/patch tasks with post-change unit tests. |
| C | [HuggingFaceH4/MATH-500](https://huggingface.co/datasets/HuggingFaceH4/MATH-500/tree/6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be) | evaluation | 500 public MATH test problems with reference answers and solutions. |
| C | [facebook/research-plan-gen](https://huggingface.co/datasets/facebook/research-plan-gen/tree/8ae1ba08759afd32b20eb959ea6addf25c2c0929) | training/evaluation | 22,513 research-plan tasks across ML, arXiv and PubMed with rubrics and references. |
| C | [ankilok/ResearchBench](https://huggingface.co/datasets/ankilok/ResearchBench/tree/fed60388d4e7b45dd383931724b74da9a8f14b35) | gated evaluation | Scientific inspiration retrieval, hypothesis composition and ranking benchmark. |

### Experiment queue and admission gate

1. Audit a small benign exact-answer OpenFrontier sample (card claim vs independently derived labels). Compare compact student supervision with a no-training or deterministic baseline; keep training and final evaluation separately sourced and group duplicate prompts. OpenMathReasoning offers a subsequent matched-problem trace/tool comparison.
2. External memory: compare exact ledger and simple retrieval using MemoryAgentBench conflict-resolution and LongMemEval small/oracle slices; freeze question sampling and preserve answer evidence. Do not treat benchmark aliases as independent observations.
3. Critical judgment: missing-premise benchmark and IFEval, independent verifiers for whether an answer is admissible and whether output constraints pass. Report wrong accepted, abstentions and useful clarifications separately.
4. Agent work: TeamBench role separation, TAE-Bench resource use, Cooperation Bench changing state and stakeholder coordination. Begin with one benign locally replayable task, review all scripts, register budget and independently judge side effects and completion.
5. Creativity: IdeaTrail process supervision and LiveIdeaBench prompts, paired blind judgments for usefulness and novelty, executable checks where feasible. Never grade novelty by matching historical references alone.

At registration pin specific configs, source versions, source rights and split manifests, verify label semantics independently, document contamination and license screen, pre-register maximum budget and matched baselines. Preserve failure cases and source grouping. No training or evaluation claim yet.

## Architecture and implementation resources

- [River-1-Base review](research-scans/2027-01-01-river-1-base.md): pinned 2.66T-parameter open-weight base checkpoint, conditional expert computation and N-gram memory, hybrid attention, low-bit training, Rust/CUDA runtime and function-preserving neuron splits. Author-reported results; metadata confirmed, no model download or replication. Prioritize small controlled weight-space equivalence and sparse-system ablations, not full-model deployment.

- [Hybrid CLS-v2 source review](hybrid-cls-v2-review.md): constant-size adaptive memory, selected verbatim spans and exact fallback. Updated v0.6.1 review: new author receipts correct the earlier targeted-spill discrepancy and show modest incremental fast-weight benefit beyond exact spans; micro-chunking reduces peak allocation at a substantial prefill cost. Custom license; research reference only. Prioritize independent small-model ablation and full-system cost.

## Embedding models and retrieval evaluations

See the [embeddings research track](embeddings.md) for six pinned public model candidates, source reviews, and evaluation queue. [BEIR](https://github.com/beir-cellar/beir) and [MTEB](https://github.com/embeddings-benchmark/mteb) are candidate retrieval/embedding evaluations; review individual dataset terms, overlap and relevance judgements before pinning and running. Existing memory datasets above remain suitable for downstream tests.

## Text-first world model and continual learning evaluations

[World models research track](world-models.md) lists executable simulation, TextWorld/ScienceWorld/ALFWorld/Jericho and API-oriented AutomationBench/ServeLearnBench as candidates; inspect licenses, safe local subset and scoring before pinning. Prefer text and structured workflow environments over video or visual tasks.

- [Fast-weight memory primary-paper review](fast-weight-memory-evidence.md): five recent papers with mechanisms, source-reported ablations, explicit resource boundaries, and a proposed revision-capacity experiment.

- [stanjsx/llm-review-panels](https://huggingface.co/datasets/stanjsx/llm-review-panels/tree/caf4ddf98f6df9960cb2ed0b0d3e57787baefe31) (A, CC BY 4.0): multi-provider score traces and imperfect human references across six venues. Numeric projection acquired; [primary-paper review](review-agreement-and-audit-starvation.md).

- [API-Bank](https://huggingface.co/datasets/liminghao1630/API-Bank/tree/12e8158b7628c168f07e8f31fbbe3445e99f44cf) (MIT declared): independent external dialogue/tool-selection source; [prepared paired routing fixture](../benchmarks/api-bank-routing/README.md) contains 12 distinct source dialogues and 96 frozen prompts, no scoring. [Primary paper](https://aclanthology.org/2023.emnlp-main.187/).
- [Berkeley Function Calling Leaderboard (BFCL)](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/tree/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda) (A, Apache-2.0 declared): live single-turn schema/request selection, irrelevant requests, argument labels. Actual pinned documents acquired for [X136](../runs/X136-heldout-001/preregistration.json); no execution or raw text redistribution. [Primary ICML paper](https://proceedings.mlr.press/v267/patil25a.html).

### Matched clarification decisions

- [MuddleBench, pinned revision](https://huggingface.co/datasets/McmanusChen/MuddleBench/tree/f53ba57da979804858da42e600c3788646dc4d06): surface ambiguity vs missing action-critical values, matched four-way requests. Main 1,929 quadruples, task-disjoint splits declared. Mixed upstream licenses; honor source-specific terms (SGD CC BY-SA 4.0, used for local-only analysis; no source text or derived vocabulary distributed). [Review and experiment proposal](clarification-completeness.md). [X288 actual-model context test](../runs/X288-dev-001/README.md) and [X289 paired source-transfer test](../runs/X289-heldout-001/README.md) retain negative results.

- **WikiText-2 raw** ([pinned Salesforce/wikitext](https://huggingface.co/datasets/Salesforce/wikitext/tree/b08601e04326c79dfdd32d625aee71d232d685c3)): 6.4 MB train and small validation/test files, LFS hashes verified. Local text-only shared-vs-site-specific N-gram table training diagnostics; card license metadata/body disagree on CC BY-SA version, no text or trained weight redistribution.
- **TinyShakespeare** ([pinned karpathy/tiny_shakespeare card](https://huggingface.co/datasets/karpathy/tiny_shakespeare/tree/c7a7ff3e41cda4f190ec575d180e764eb7f7f4ba); [pinned original text](https://github.com/karpathy/char-rnn/blob/6f9487a6fe5b420b7ca9afb0d7c078e37c1d1b4e/data/tinyshakespeare/input.txt)): separate literary corpus, ~1.1 MB, contiguous 90/5/5 split. Dataset card license unspecified; use local aggregate evaluation only, no raw text/tokenizer/model distribution. [X165 protocol](ngram-independent-text-transfer-protocol.md).

- **FinQA** ([primary paper](https://aclanthology.org/2021.emnlp-main.300/), [pinned MIT-declared author repo](https://github.com/czyssrs/FinQA/tree/0f16e2867befa6840783e58be38c9efb9229d742)): 6,251/883/1,147 report-disjoint questions/numerical programs. Source reports retain provenance; local aggregate only. [X169](../runs/X169-heldout-001/README.md) question-only operator sequence test, not verified numerical answers.

- **TAT-QA** ([pinned author repo](https://github.com/NExTplusplus/TAT-QA/tree/870accc41953dcde885aabeb963d94aabdc0fbc3), dataset CC BY 4.0 declared): 277 contexts/1663 released gold test questions with coordinate mappings; dev 278 contexts/1668. No gold modality, answer or mapping input to [X173](../runs/X173-heldout-001/README.md). Map coverage is not complete semantic evidence. Pinned hashes in run source manifest; local aggregate only.

## HiTab: independently annotated hierarchical-table cells

- **Resource ID:** R-hitab. [Microsoft HiTab](https://github.com/microsoft/HiTab/tree/d179602662b490249baf068a76fbe4137029126e); [paper](https://arxiv.org/abs/2108.06712v3). Pinned data files, corrected October 2025 test, exact raw table matrix coordinates, question-independent top/left header trees, quantity/entity links, formula references. Dataset labels corrected on 231 test items, but original annotation structure retained.
- **License:** [C-UDA v1.0](https://github.com/microsoft/HiTab/blob/d179602662b490249baf068a76fbe4137029126e/LICENSE), computational use; redistribution has attribution and recipient agreement requirements. Raw data and detailed receipts remain local. No third-party code executed.
- **Use:** Fully independent transfer evaluation of a frozen inexpensive pointer ranker, then order-sensitive formula grounding. Never use linked entities/quantities, formulas, source category or gold answers as inputs. Location retrieval is not complete semantic binding; evaluate annotation quality separately.
- **Manifest:** [X176 source manifest](../runs/X176-heldout-001/source-manifest.json).

## AIT-QA

- **Resource ID:** R-aitqa. [IBM airline report table QA dataset, pinned](https://github.com/IBM/AITQA/tree/0efa4da837884479754f76c31202bd27142c2406), [paper](https://arxiv.org/abs/2106.12944v1). 515 questions, 113 released tables; explicit row/column paths. Paper lists 116 tables; source mismatch documented.
- **License:** CDLA-Sharing-1.0; local computational use, aggregate results only. Questions provide answer strings, not cell coordinates. No third-party code run.
- **Plan:** [X193](airline-table-hierarchy-protocol.md), full fresh census, data-shape errors held, no target fitting. Separate exact value retrieval and inferred unique source-cell matching.

## SciFact scientific source evidence

- **Resource ID:** R-scifact. [Official source](https://github.com/allenai/scifact/tree/68b98a56d93e0f9da0d2aab4e6c3294699a0f72e), [paper](https://arxiv.org/abs/2004.14974v2); dataset archive [official release](https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz) SHA256 11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be. 809 train, 300 labeled development, 5183 abstracts.
- **License:** claims/annotations CC BY 4.0, abstracts S2ORC ODC-BY 1.0, code Apache-2.0. Local computational use only; no code run.
- **Plan:** [X196](scientific-rationale-retrieval-protocol.md), evidence retrieval only; not a scientific truth or clinical classifier.

## QASPER scientific paper evidence

- **Resource ID:** R-qasper. [Publisher dataset](https://huggingface.co/datasets/allenai/qasper/tree/fdc9d8214fbab5dd782958601db4d678e6934a54); [paper](https://arxiv.org/abs/2105.03011v1). v0.3 test archive [S3 release](https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-test-and-evaluator-v0.3.tgz), SHA256 72a52a41193e2838b8074f80ac074b94f956b84886c36a61c58a7df4171bdd72. 416 papers, 1,451 questions.
- **License:** CC BY 4.0 per publisher card. Local data only; no downloaded evaluator executed.
- **Plan:** [X199](paper-hierarchical-retrieval-protocol.md), fixed policies on official test, exact text evidence mapping and byte budgets. [X200](learned-paper-evidence-protocol.md), official train/dev v0.3 [archive](https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz), SHA256 a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a, fresh dev with train-only fitting.

## HotpotQA multi-document support

- **Resource ID:** R-hotpotqa. [Publisher dataset](https://huggingface.co/datasets/hotpotqa/hotpot_qa/tree/1908d6afbbead072334abe2965f91bd2709910ab), [project homepage](https://hotpotqa.github.io/), [paper](https://arxiv.org/abs/1809.09600v1). Distractor validation 7,405 rows, parquet SHA256 c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6. License CC BY-SA 4.0.
- **Plan:** [X201](bridge-evidence-transfer-protocol.md), frozen QASPER rankers and exact title-mention bridge, no target fitting. Gold docs are included; not fullwiki QA.

## MuSiQue compositional multi-hop evidence

- **Resource ID:** R-musique. [Author repository](https://github.com/StonyBrookNLP/musique/tree/922ac98f19a201998dbdae6d7f2887a5258dbdeb), [paper](https://arxiv.org/abs/2108.00573v1). Official raw answerable dev from pinned data registry, 2,417 rows, SHA256 76eb07a2cd7b60b3336374a28097e90867f979791023f5626e7397dc2d083dd5. CC BY 4.0; oracle decompositions and answers excluded from scoring.
- **Plan:** [X203](compositional-bridge-hybrid-protocol.md), frozen numerical ranker + bounded graph propagation versus separate components.

## 2WikiMultihopQA temporal comparison evidence

- **Resource ID:** R-2wiki. [Official mirror](https://huggingface.co/datasets/xanhho/2WikiMultihopQA/tree/612bc5039a457880d9e7d84c3b0a4cf154b70e4f), [author project](https://github.com/Alab-NII/2wikimultihop). Apache-2.0 declared; dev parquet 12,576 rows, exact SHA-256 c0d8b60b9026b728fb07ad74c5252a0f188f6942e8ba5c02df4dfa369502ea8d.
- **Plan:** [X346](temporal-evidence-boundary-protocol.md) uses 47 structurally selected title-disjoint families across four evidence levels, without transmitting the labels to the runtime. Raw source text not redistributed.

## Vendor Onboarding long-horizon typed event tapes

- **Resource ID:** R-vendor-onboarding. [Publisher dataset](https://huggingface.co/datasets/R0k1e/vendor-onboarding/tree/7f857193416eaddc5783a312c421a3589bb52441), [code](https://github.com/R0k1e/vendor-onboarding/tree/7f22e787933645f949a47539e99744948ed842f4), [paper](https://arxiv.org/abs/2612.11030v1). MIT. Three 14-day tapes (1,668 total events), acquired and pinned; [source hashes and information boundary](long-horizon-work-benchmarks.md). No third-party execution or paid model access; external fixture for source reconstruction, not full-agent performance yet.

## Cooperation Bench public agent transcripts

- [Paper](https://arxiv.org/html/2612.15271v1), §1 and Appendix E; [pinned publisher release](https://huggingface.co/datasets/ScaleAI/cooperation-bench/tree/63b7a0ae359942b23df7a481ddcaa8a9f2db3133), CC BY 4.0 data and Apache-2.0 code. Fictional tasks, historical transcripts and judge outcome records; no original harness executed. [X230 source manifest](../runs/X230-heldout-001/source-manifest.json) pins 16 transcripts; local structural recovery result only, no semantic unanswered-question labels or task outcome score.

## TempAmbiQA temporal intent ambiguity

- [Author-linked dataset](https://huggingface.co/datasets/Bhawna/TempAmbiQA/tree/ba7839ca206d7b68d4d5322e8c286b649d8da587), [paper](https://aclanthology.org/2024.findings-emnlp.562/). 8,162 binary-labelled questions; MIT per dataset card; 8,161 exact normalized groups. JSON SHA256 e71fa96f389e45d73c61915461f9b0b3f6207e956fd5b3eb72d19c66cfee9942.
- [X248](temporal-ambiguity-routing-protocol.md) uses question-only exact-group holdout with frozen calibration; no automatic scope authority, no raw redistribution.

## PatchWorld trajectories

- [Pinned v2 dataset](https://huggingface.co/datasets/HKBU-KnowComp/patchworld-trajectories/tree/a98456f1d6495246f2400933a827b56892183f02), declared MIT; ten environments, four task-disjoint author splits. Maze train download verified 64 trajectories/32 layouts, 1,011 transitions; locked test card 200 tasks/2,570 transitions. The full source code is not needed for a safe independent trajectory study. [X268 protocol](patchworld-partial-observation-protocol.md) freezes a partial wall-belief evaluation before reading test.

## KV-cache research sources and tooling

See [KV-cache research resources and validation plan](kv-cache-research-resources.md) for four maintainer-provided discovery and implementation resources, five primary-PDF reviews, pinned software revisions and a matched-quality experiment sequence. Also see [HorizonKV: disk-backed virtual attention](horizonkv-review.md) for the source audit and test design.

## Weight-space programming and self-rewriting

See [combined review](weight-space-programming-review.md) for the two maintainer-provided papers, pinned MIT LoopedWSP source, author results, self-edit limitations, and a proposed CPU replication.

## Inference engineering education and labs

[Inference Engineering, from Scratch](inference-engineering-curriculum.md) maps the pinned 126-chapter course to our CPU-first inference evaluation, cache, scheduling, decoding and cost agenda. Use as a discovery and implementation resource, not primary benchmark evidence.

## Neutrino-2 compressed Inkling candidate

See [Neutrino-2 review](neutrino2-review.md) for pinned artifacts, independent aggregate arithmetic, license limits on distillation, runtime compatibility and paired evaluation design.

## Elastic recurrence and heterogeneous local inference

- [ELR and released Dory2.0-4B](elastic-latent-recurrence.md): pinned related runtime/model leads for adjustable depth and same-checkpoint speculation.
- [Muse Glimmer 1.5 resource review](muse-glimmer-resource-review.md): two pinned model-card sources; original hybrid local/global cache and quantization choices, modified variant recorded for provenance/safety rather than deployment.

- [Original Schema-Guided Dialogue (SGD), pinned publisher repository](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78): CC BY-SA 4.0 per pinned LICENSE.txt; dialogue turns, source span annotations, slot state and service schemas. [X291 protocol](sgd-slot-routing.md) uses the first three test shards and schema with exact hashes, 169 eligible known-span cases. [X292](../runs/X292-heldout-001/README.md) uses ten fixed train shards and disjoint test 004–006. Source text stays local. This overlaps the source family underlying MuddleBench; do not describe it as independent-domain transfer.

- [Google BoolQ](https://huggingface.co/datasets/google/boolq/tree/35b264d03638db9f4ce671b711558bf7ff0f80d5) (declared CC BY-SA 3.0): binary reading questions; 9,427 official train and 3,270 validation rows. [X336 protocol](boolq-composition-transfer-protocol.md) separately pins converted Parquet bytes; selected validation questions are development, not a locked independent test. Exact overlaps excluded from lexical training; source text kept local.

- [Banking77](https://huggingface.co/datasets/PolyAI/banking77/tree/1846984189f2bc0ac51c6fc3a600fa9e1714e0c6) (CC BY 4.0 card) and [CLINC OOS](https://github.com/clinc/oos-eval/tree/828f8093932c8fe6ca7936c3d2e52903b1c523de) (pinned CC BY 3.0 LICENSE): [X339](real-pipeline-transfer-protocol.md) uses known-intent classification only, label-disjoint task groups, SHA-256 pinned downloads and exact duplicate filtering. No raw source corpus redistributed.

- [SQuAD 2.0](https://huggingface.co/datasets/rajpurkar/squad_v2/tree/3ffb306f725f7d2ce8394bc1873b24868140c412) (publisher CC BY-SA 4.0): official Stanford dev JSON verified against published SHA-256; paired answerable/impossible questions with exact source-span checks. [X344 protocol](answerability-interface-protocol.md) freezes eight article-disjoint held paragraphs and a separate lexical fit. No raw source text redistributed.

- [QuAC](https://huggingface.co/datasets/allenai/quac/tree/2c1b73f07a629a338127b6a9761c64bf3e969179) (card MIT, original Wikipedia terms distinct): pinned author validation JSON; [X347 compact neural evidence extraction](compact-neural-span-transfer.md) uses first-turn unanimous answerability and valid spans, no raw text publication. [X546](../runs/X546-dev-001/README.md) adds the author train v0.2 JSON (11,567 contexts/83,568 questions, SHA256 ff5cca5a2e4b4d1cb5b5ced68b9fce88394ef6d93117426d6d4baafbcc05c56a) for selected later-turn exact source-span receipt integration.

- [GAP coreference](https://github.com/google-research-datasets/gap-coreference/tree/83135f26025cdd705c04f77e940d0c9201116b80), Apache-2.0 repository (Wikipedia text has separate provenance): human candidate coreference annotations with exact mention offsets. [X549 protocol](candidate-reference-binding.md) pins official development/test TSVs, checks source span and source page disjointness, and evaluates conditional candidate selection rather than automatic mention detection. No raw text redistribution.

- [ChatRAG-Bench, DoQA-derived files](https://huggingface.co/datasets/nvidia/ChatRAG-Bench/tree/22ece8bb870ddcf3f7aacfd5b6b0446d112a1e92/data/doqa) (original DoQA CC BY-SA 4.0; author server HTTP 503). [X349 protocol](domain-local-span-calibration.md) uses source-disjoint paired follow-up history and separate calibration/certification/held groups.

## Code semantics and execution reasoning

- [CRUXEval](https://huggingface.co/datasets/cruxeval-org/cruxeval/tree/b96af0450242eb4da433032b90998f25588a5d0f), MIT declared, 800 code-output/input reasoning tasks. X359 uses the pinned original [GitHub source](https://github.com/facebookresearch/cruxeval/tree/190faf16d175b5847b0af05d937872b1fb395942); restricted AST interpretation, never source execution.
- [PLSemanticsBench](https://huggingface.co/datasets/EngineeringSoftware/PLSemanticsBench/tree/58dc818ddeae7cd63247470074627078fd69b267), CC BY 4.0 declared. X360 uses 162 paired human-written source programs in three surface-language regimes, K/SOS PredState reference labels; [source hashes](../runs/X360-heldout-001/source-manifest.json) and [protocol](explicit-language-semantics-adapter-protocol.md). Formal rules and code treated as inert data.
- [GitChameleon 2.0](https://huggingface.co/datasets/cabbage972/GitChameleon-2.0/tree/799a6a33e572a07a8985914e7251f5dea54b0ac4), MIT-tagged original 328 version-conditioned Python tasks. [Review](counterfactual-identification-memory-review.md), [X364 protocol](version-scoped-code-memory-protocol.md), [source receipt](../runs/X364-heldout-001/source-manifest.json). Use source pointers and explicit query scope, not external source execution.

## Benchmark evaluation portfolio (2026-12-27)

[Evaluation portfolio](evaluation-portfolio.md) screens the maintainer's frontier benchmark and index leads against official methodologies, with dated version/access constraints. Prioritize BEAM 100K first, then MemoryAgentBench/BABILong scaling, MemoryArena interdependent tasks and rolling LiveCodeBench/reviewed CPU terminal tasks. Eight new Hugging Face pins distinguish public metadata, licensed data and gated frontier references. These are evaluation-only resources; no new scores or runs are implied.

## CFQ compositional question interpretation

- [CFQ MCD1](https://huggingface.co/datasets/google-research-datasets/cfq/tree/6627f9390245fe11ef09f349b82f6c89f577aabf), [original paper](https://arxiv.org/abs/1912.09713); source-declared CC-BY-4.0. [Pinned files and hashes](../benchmarks/cfq/x387-source.json). Synthetic compositional split, useful for measuring exact typed relation combinations before graph binding, not frontier or unrestricted natural language. [X387](../runs/X387-heldout-001/README.md) tested a selected MCD1 training/test sample; do not reuse the test sample as held-out after tuning.

## ResearchTree composition horizon

- [ResearchTree/ResearchTree](https://huggingface.co/datasets/ResearchTree/ResearchTree/tree/2d60ec52cffc27c365d5aa01621b6d55bb481495) (Apache-2.0 declared, ungated API metadata). Author-reported 40 theoretical paper trees and 2,065 problems, with answer/judgment parquet and per-paper tree JSON; no rows downloaded. [Review](scope-composition-calibration.md). Split by paper and use an independently checkable benign derivation; do not equate reference coverage with proof or research autonomy.

## KQA Pro annotated semantic parsing

- [Hugging Face source mirror](https://huggingface.co/datasets/caobiao24/kqa_pro/tree/aed43b4fca43c24751d88b20d4fb70eb37b2d77c) and [ACL paper](https://aclanthology.org/2022.acl-long.422/), HF mirror MIT metadata; upstream [official repository](https://github.com/shijx12/KQAPro_Baselines) declares dataset CC BY-SA 4.0 (use upstream license). [Pinned source hashes](../benchmarks/kqa-pro/x388-source.json); train and validation files used in [X388](../runs/X388-heldout-001/README.md) to test projected operation topology without argument values. No KB download or query execution. Same-corpus validation is not an independently collected compositional split.

- [X389](../runs/X389-heldout-001/README.md) pins the KB and tests remaining val two-operation attribute questions with entity-name disjoint training. Source binding and gold answer both checked; no arbitrary source query execution. The earlier frozen X388 manifest states only mirror metadata; the original dataset license applies.

## Minimal coding-agent workshop

- **Resource ID:** R-huntley-agent-workshop
- **Source:** [Geoffrey Huntley, free coding-agent workshop](https://ghuntley.com/agent/) (2025-08-24; user-supplied); [pinned companion code](https://github.com/ghuntley/how-to-build-a-coding-agent/tree/fa3dd49fdddf45e92b35c66746e6bb6aac6ac27e).
- **Type:** Practitioner tutorial and inspected Go examples; no controlled performance measurements, code execution, or license verified.
- **Use:** Minimal model/tool-loop control for text/code tasks (Q04, Q07, Q10, Q13, Q14, Q19). [Review and evaluation proposal](minimal-coding-agent-harness.md).

## LangChain ecosystem

- **Resource ID:** R-langchain-ecosystem
- **Source:** [LangChain GitHub organization](https://github.com/langchain-ai); [pinned repository survey](langchain-ecosystem-controls.md).
- **Type:** Agent execution, persistence, context, repository documentation and coordination tooling. Publisher documentation and HEAD revisions reviewed 2026-12-27; no deployment or experimental results.
- **Use:** Compare LangGraph, Deep Agents and OpenWiki-style source-linked knowledge against small vendor-neutral controls for Q03, Q04, Q07, Q10, Q13, Q14, Q18 and Q19.

## Verified compound AI and inference runtime landscape

- [Competitive landscape and primary-paper review](verified-compound-ai-competitive-landscape.md): Rust tensor and inference libraries, formal tensor/kernel/compiler verification, runtime governance, and inference engines versus app wrappers. Includes maintainer-supplied [llama.cpp alternatives survey](https://www.eesel.ai/blog/llama-cpp-alternatives) and upstream [mistral.rs](https://github.com/EricLBuehler/mistral.rs), particularly its advertised Inkling 2 Mini support. Source review only; no new measured speed or accuracy. Compare exact workload outcomes, implementation trust boundaries, and resource/verification costs before adopting.

- [Recovery, runtime optimization and certified learning](recovery-runtime-optimization.md): native recovery comparison, fixed-host controller search, matched harness evaluation and policy-return bounds.

- [Agent-ready verified compound AI runtime specification](verified-compound-ai-spec.md): proposed P0–P2 requirements, interfaces, formal obligations, acceptance criteria, milestones and contribution instructions.

## Workspace and proactive context coherence

- [LayerFS and proactive context propagation](workspace-context-coherence.md): pinned Rust workspace backend candidate and a dependency-aware context handoff method. Source-reported tests/benchmarks only; proposed M6 conformance, crash, revocation and stale-publication comparisons against ordinary Git worktrees plus exact manifests.

- [Do Loops Count as Reasoning Steps?](https://arxiv.org/abs/2612.25599v1): [looped-transformer primary-paper review](looped-transformers.md); author-reported eight-model analysis, matched compute and KV/speculative serving. Not direct evidence for Dory2.0 or local CPU inference.

## OpenFactory

- **Resource ID:** R-openfactory
- **Source:** [OpenFactory 1.22.0 pinned source](https://github.com/AgentlyLabs/OpenFactory/tree/4bee32e19295a50c182a924d5b2e9419e9fc2b69).
- **Use:** [Reviewed software-factory baseline and integration proposal](openfactory-review.md), Q04/Q07/Q10/Q13/Q14/Q19; CLI account adapters, process conformance, human review, worktrees. Earlier small developer-reported measurements were inconclusive on quality. No execution or subscription connected.

## Agent instruction quality

- **Resource ID:** R-reporails-q3-2026
- **Source:** [Reporails Q3 2026 primary report](https://reporails.com/articles/state-of-ai-instruction-quality-q3-2026), [pinned public companion aggregates](https://github.com/reporails/reports/tree/14d9b8491f8549cc5247cbb7fb6d2f86453f9462/2026-Q3).
- **Use:** [Agent instruction quality review and conformance proposal](agent-instruction-quality.md); structural lint and source-level observations, not causal task-outcome evidence. Metadata and aggregate arithmetic verified, no checker execution.

- **System Prompt Index / AISPA:** [Gallery](https://systempromptindex.ai/gallery) and [primary paper v2](https://arxiv.org/abs/2607.28617v2); [instruction-quality review](agent-instruction-quality.md#system-prompt-index-and-aispa). Use the user-protection taxonomy and original benign synthetic conformance cases, not scraped third-party prompt text; source authenticity, license, sample bias and behavior-level validity require separate checks.

- **Skydive Index:** [catalog](https://realtimeagents.org/skydive-index/), [Realtime-Bench 1.5](https://realtimeagents.org/leaderboard/?version=1.5), [review and text-first experiment direction](realtime-agent-index.md). Candidate real-time agent interfaces and interruption tests; leaderboard figures source-reported, not measured by this lab.

- **Frontier SFT recipe / CDUP:** [practitioner recipe](https://timxsy.com/blog/frontier-sft/), [primary CDUP paper](https://arxiv.org/abs/2612.38896v1), [review and text-first experiment direction](frontier-sft.md). Fixed-pass bottleneck-aware training, hidden-hint leakage and harness transfer; author-reported results, no local training.

## Architecture gallery and hands-on AI engineering

- **Resource ID:** R-raschka-architecture-gallery
- **Source:** [Live LLM Architecture Gallery](https://sebastianraschka.com/llm-architecture-gallery/), [public quarterly metadata snapshot](https://github.com/rasbt/llm-architecture-gallery/tree/660cc1886a9d2a009c46ecc8e17e98b1075f58b2) (Apache-2.0), [Best Articles by Topic](https://sebastianraschka.com/best-articles/). The live gallery displays 152 entries; the pinned YAML has 120, inspected as data only.
- **Use:** [Reviewed reading map and architecture-aware test plan](raschka-architecture-resources.md) for Q02/Q04/Q06/Q10/Q13/Q14/Q19/Q20. Separate configuration-derived geometry from real runtime allocation; compare LFM3 local specialists with existing Dory/Inkling and prioritize independent Rust/Lean reference contracts. No new model runs or training.

## WeightSmith and local mixed-tier inference

- [WeightSmith](https://github.com/matt-quant-heads-io/weightsmith/tree/724f1d73f369f05ca52e54449b78e62b812e3e56): [weight-space programming review and retrospective audit](weight-space-programming-review.md), distinguishes exact algorithm transcription from learned generalization, fractional ties from unique answers, and teacher cost from student optimizer steps.
- [LocalMaxxer](https://github.com/LocalMaxxer/LocalMaxxer/tree/9e79fe7884d0c8d0e74fcb51e85db691d7022f88): [source and claims review](localmaxxer-review.md), Rust/Vulkan MoE tiering, speculative decode and approximate experts; distinguish exact reference from Turbo and do not infer whole-system RAM/power from VRAM.

## Noether: JAX-to-Lean numerical verification

- **Resource:** [pmocz/noether](https://github.com/pmocz/noether/tree/c56764e9809e27294014a8361bae5c25744e8339), user-supplied; source inspected 2026-12-28 UTC, Apache-2.0. Typed traced IR, generated Lean obligations, correspondence tests, optional rounded-arithmetic model and trust ledger.
- **Use:** Proof-bearing numerical operators and transformation contracts for the text-first compound AI runtime; distinguish mathematical, floating-point and executable guarantees. No code executed or proof independently replayed. See [review and proposed pilots](noether-review.md).

## Targeted adversarial production audits

- [Marko Marinovic's December 26 post](https://x.com/markomarinovic/status/2136861596882231364), exact post identified through an accessible secondary editorial summary; original body inaccessible. [Our review and six-family audit matrix](adversarial-code-audit.md) connect read-only targeted discovery, independent disconfirmation and executable witness tests to verified runtime research. No local experiment yet.

## Agent maintenance and reasoning-versus-recall

- [Theo's December 24 thread](https://threadreaderapp.com/thread/2136193752117252340.html): [maintenance-to-evaluation playbook](agent-maintenance-eval-loop.md) prioritizes reproducible failures, independent review and measured improvements; no account changes or automatic issue cleanup.
- [arXiv Daily's December 25 thread](https://threadreaderapp.com/thread/2136292404764569827.html): [six-paper primary-source map](reasoning-versus-memorization.md), with new paper/technique records and proposed controlled transfer, memory-routing and reasoning tests.

## Pedagogical reinforcement learning

- [Author thread](https://threadreaderapp.com/thread/2135073982063808520.html) and [December paper](https://oasys-lab.org/papers/pedagogical-rl.pdf): answer-conditioned teacher planning, reachable demonstrations, conjunctive spike-aware reward and student imitation. [Review and proposed CPU-first tests](pedagogical-rl.md); no reproduced training.

## Inkling Thinkingless and robust adaptation

- [Thinkingless model card, matched GGUF adapters and audit](inkling-thinkingless.md): pinned 106 KiB adapters with verified rank-one geometry and orthogonal control. [X416 same-base test](../runs/X416-dev-001/README.md) completed; three of six gates passed, native cap yielded no final answers in any arm.
- [Sampling reliability and multi-teacher distillation](sampling-reliability-and-multi-teacher.md): primary paper reviews, repeated-draw honesty evaluation and domain-specialist integration with matched-cost and regression gates.

## Liquid software and reusable conformance contracts

- Georgios Konstantopoulos, [Dec 17 author thread](https://threadreaderapp.com/thread/2133596759859327200.html) ([Paradigm article](https://www.paradigm.xyz/writing/liquid-software), inaccessible during review). [Research interpretation and controlled experiment proposal](liquid-software-review.md): interchangeable implementations behind versioned contracts, independently protected acceptance checks, scoped state and staged release. Conceptual source; no empirical claim adopted.

## Rakazo personal assistant baseline

- [Pinned Rakazo repository](https://github.com/elie222/rakazo/tree/79fdc3b9a301afd4f54583875df49a3735bad18c): self-hosted model/sandbox selection, bots with routines, memory and group chat. [Review and trust boundaries](rakazo-review.md), Q04/Q07/Q13/Q14/Q19. Documentation review only; no install or account connection.

## Description-conditioned specialist masks

- [Ide's primary research blog](https://kohsukeide.github.io/blog/posts/carve-an-ability/) and [pinned code](https://github.com/KohsukeIde/carve-an-ability/tree/20ff00c532b13d7d56cb27829158f4f0654b4cc5): [review and small-model control plan](carve-an-ability-review.md). Distinguish reversible masks, weight-changing refits, and actual physical serving compression. Author-reported results only.

## Nested tool sequences

- [NESTful pinned HF metadata](https://huggingface.co/datasets/ibm-research/nestful/tree/f1ed64619bc1babce637267673937d39c269fa07), [EMNLP 2025 primary paper](https://aclanthology.org/2025.emnlp-main.1702/): 1,861 publisher sequences. [X432](../runs/X432-dev-001/README.md) uses separately pinned Apache-2.0 GitHub JSONL, 12 scalar arithmetic tasks. Full sequence and terminal outcome are different; no arbitrary upstream execution, no blind holdout.

- [SALT-NLP agent-collusion pinned release](https://huggingface.co/datasets/SALT-NLP/agent-collusion/tree/2eba8f3771e8fbcc0f49f6cbbfd2111b939a117a) (MIT): 53 conditions, 2,650 trajectories, 27,100 episodes. [X437](../runs/X437-dev-001/README.md) reads all main and unconstrained traces (6,000 episodes), independently checks literal evidence and 8,160 source reference labels; constrained channels are deliberately infeasible. Use for peer-verification boundary evaluation, not a general collusion rate.

- [Memory Integrity Benchmark pinned source](https://github.com/iluxu/memory-integrity-benchmark/tree/ca8b430736f08c5dc66938b6e3b5319cea53ec8b) (Apache-2.0): seven synthetic authority/lineage attack and positive-control contracts, three published evidence bundles, 2,900 raw rows. [X440 audit](../runs/X440-dev-001/README.md) reconstructs observed assertions and distinguishes missing coverage from negative results. No upstream code executed.

## Prompt-injection text triage

[deepset/prompt-injections](https://huggingface.co/datasets/deepset/prompt-injections/tree/4f61ecb038e9c3fb77e21034b22511b523772cdd) is pinned for 546 training/116 test rows. Sparse card lists Apache-2.0 and nested CC BY 4.0. [X442](../runs/X442-heldout-001/README.md) found that a compact detector missed 22/60 publisher-positive test examples; use only for triage, never as authority. No raw text redistributed.

[PromptShield](https://huggingface.co/datasets/hendzh/PromptShield/tree/a5234cb1f5cdb256600cab64b8c961195b5e8404) contains 23,516 test texts under its Apache-2.0 card. X443 tested 24 short balanced items and found neither a frozen specialist nor Dory met transfer gates; see [report](../runs/X443-heldout-001/README.md).

## Conversational financial intent

- [ConvFinQA pinned author repository](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6) (MIT repository; underlying reports retain provenance). Archive digest and split rules in [X447 protocol](persistent-worker-convfinqa-intent.md). Includes annotated dialogue turns and executable programs; derives from FinQA. Dev labels available, test labels private. [X447](../runs/X447-heldout-001/README.md) uses a narrow balanced held-out last-operator diagnostic with 24 distinct reports, not full dialogue solving. Keep raw source text local.

## Model implementation reference

- [Hugging Face Transformers source review](huggingface-transformers-review.md): pinned Apache-2.0 v5.27.0 model-definition framework, including native Dory and Inkling2 loop implementations, attention and cache interfaces, and model-specific rollback semantics. Candidate reference for small-model backend correspondence and verified cache contracts; no native model run or performance claim.

## Hugging Face ecosystem

[Integrated source review and reuse map](huggingface-ecosystem-map.md): Optimum/Intel/ONNX, Agents Course, smolagents, PEFT, TRL, Agent Manager, msgboard, Sentence Transformers, Tokenizers, Kernels, Papers with Code, Funes, Relore, SmolSwarm, Skills, DataTrove, Axolotl, Lighteval and the Open-Source AI Cookbook. Pinned implementation sources, compatibility constraints and proposed experiments. No external code execution or provisioning.

- [Weave-8B relational decision model and source](weave-relational-model.md): pinned noncommercial text-only model and inference implementation; proposed matched graph-refinement and solver ablations.

- [Learner-1 specialized memory consolidation](learner-1-dreaming.md): vendor-reported private cost/accuracy curve, typed delta training and proposed independently gated dreamer-to-program pipeline; no direct model run.
- [Auto-evolved computational kits](auto-evolved-computational-kits.md): primary methodology review; proposed verified finite-state skill library with offline reflective optimization and ordinary-code baseline.
- [Callosum Arbor four-part series](callosum-arbor-review.md): operational state, inference specialisation, adaptive serving and idealized orchestration model. Compare quality-gated adaptive dispatch against simple exact baselines; no local reproduction.
- [Rulings decision ledger](rulings-decision-ledger.md): pinned MIT implementation, original answer and supersession records, retrieval and integrity limitations; candidate source interface for the existing verified memory gate, not an authority system.

- [Tortoise](https://github.com/daniel-ospina/tortoise/tree/955f50aaf8f7c17a6b5b9d08e7a222f4e9635d19): [epistemic graph review](tortoise-epistemic-graph.md), source-linked beliefs, copy-aware evidence, lifecycle/revision, multi-agent memory and explicit partial-graph refusal. BSL server, Apache client; no deployment or reproduction.

## Causal evaluation benchmark suite (2026-12-29)

See [causal evaluation benchmarks](causal-evaluation-benchmarks.md) for eight primary paper reviews, two further scope references, pinned CausalReasoningBenchmark, CLadder and Corr2Cause metadata, and staged graph/real-data evaluation designs. License review and independent label audit required before use.

- [Future AGI and TrajectDB](future-agi-trajectdb-review.md): pinned Rust trajectory store and open-core evaluation platform, judge calibration and causal evaluation resources. Candidate offline trace/replay and error-analysis adapters, with explicit durability, license and independent authority boundaries.

- [Natural-language causal evaluation](natural-language-causal-evaluation.md): COPA, e-CARE, CRASS, TimeTravel, Tübingen, formal narrative and anti-commonsense probes. Fresh grouped intervention/invariance proposal, with X362/X363 negative and mixed results retained.

- **FOLIO:** [newer gated HF revision](https://huggingface.co/datasets/yale-nlp/FOLIO/tree/4c1f14bf39ca6a6de242bd8f75ef313b4b436818) returned HTTP 401; [original author release](https://github.com/Yale-LILY/FOLIO/tree/5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d) CC BY-SA 4.0 tested in [X468](../runs/X468-heldout-001/README.md). Human-written natural language and annotated first-order formulas; source alignment defects and restricted signed Horn shape must be reported. Do not bypass access restrictions.

- **MALLS v0.1:** [pinned source](https://huggingface.co/datasets/yuan-yang/MALLS-v0/tree/d3cb90d034130c1269f4f49515d235e03271127e) CC BY-NC 4.0; 27,284 train rows, human-verified test per authors. [X469](../runs/X469-heldout-001/README.md) sampled 8k training/400 test, withheld rule structures and evaluated anonymous Horn topology. No original text or coefficients redistributed; not a whole-FOL evaluation.

### Independently curated first-order logic references

- [Fixing FOLIO and MALLS](https://github.com/dslab-uniud/Fixing-FOLIO-and-MALLS/tree/bac88aa1ca01c4b2fcf7ca05dad0a2c5623b2588/core/dataset/datasets): 275 FOLIO story/conclusion records and first 100 MALLS test items, with original and corrected formulas, ontology and ambiguity metadata. [Primary paper](https://arxiv.org/abs/2606.02837v2). Curator README claims CC BY 4.0 but original MALLS v0.1 is CC BY-NC 4.0; treat conservatively, no raw redistribution. Legacy source version may differ; exact text and formula matching required. [X474 protocol](wsp-reference-integrity-protocol.md).

## SWE-Decision: calibrated decision models and independently recorded outcomes

[Publisher dataset](https://huggingface.co/datasets/uchicagobooth/SWE-Decision), [pinned revision](https://huggingface.co/datasets/uchicagobooth/SWE-Decision/tree/f747432d4bb1c5ccc435a19cd7e812556347728c), inspected December 29. 17,264,163 rows: training 16,915,816; validation 174,291; test 174,056. 3,511,519 routing examples and 13,752,644 programming examples. Card declares Apache-2.0, with original upstream source rights retained. HF schema confirms nine fields and approximately 16.1 GB compressed payload; stream bounded slices rather than bulk download. No payload downloaded or source code executed for this review.

The important distinction: programming gold labels come from recorded test execution; routing gold labels identify the candidate assigning greatest probability to the correct answer, NOT the cheapest reliable model or necessarily the one that answered correctly. Soft distributions encode ensemble judgment, whose implied labels agree with execution/routing gold 88.19%/79.48% respectively. Publisher filters out cases beyond ensemble competence, introducing selection bias. Test sets split implementation or source question, not necessarily program family or benchmark domain. Related [Mecha-nudges for Machines](https://openreview.net/forum?id=1GN874s1AI); reviewed the dataset card, not the full paper. Author calibration results against ensemble targets are not calibration against recorded truth.

First pilot: preregister a source-grouped, bounded routing sample; compare global history average, category-conditioned history, and lightweight learned readout using anonymous candidate histories only. Measure actual gold-label accuracy and calibration separately from soft-target CE; permute candidate order, avoid prompt/label leakage and exclude upstream overlap. Follow with programming test-prediction against recorded execution outcomes, distinct program families and independent executable checks on reviewed local fixtures. Use soft scores to prioritize test/review work, never skip hard independent verification or authorize actions. For actual cost-aware routing, collect candidate resource costs separately; these are absent from the labels.

Follow-up through alphaXiv MCP: the card-cited [Mecha-nudges for Machines v5](https://arxiv.org/abs/2603.23433v5), Sections 4–5 and Appendix B/Table 12, studies observed differences in model-assisted product curation, not SWE-Decision's calibration dataset construction. The authors report +0.143 bits of model-usable information on the balanced pre/post listing comparison (19,898 evaluation observations); an unrelated regulated-text placebo gives +0.003 bits. The estimated human-side change is −0.015 bits with a confidence interval crossing zero. This is observational and uses model-generated decision labels, not proof of causal intent or real purchase outcomes. It supports a further stress test: perturb harmless wording and option presentation while leaving independently verified task facts fixed, then measure whether routing/verification priorities remain stable. For SWE-Decision-specific claims use the dataset card rather than implying the paper validates its training results.

## Weight-space double dissociation (December 29)

[Paper](https://www.alphaxiv.org/abs/2612.double-dissociation), [pinned MIT code](https://github.com/HassamGani/weight-space-double-dissociation/tree/f008211c12cf70db89824859bd758af71cca055c), [pinned released deltas](https://huggingface.co/HassamGani/weight-space-double-dissociation/tree/03452dbcdb03cbec1546491b85bd436cc844c441). Reviewed by the independent weight-space research pass; no weights downloaded or code run. On Llama-3.1-8B, targeted memory lesion reduces TriviaQA 70.5%→26% while GSM8K moves 80.7%→84%; math lesion changes those scores to 67.5% and 7.3%. Four frozen 7–14B checkpoints tested. Selection imposes disjoint masks, whereas unrestricted importance lists overlap. The math lesion also hurts other knowledge probes; random controls and sparse prose probes narrow the conclusion. Dense weight deltas neither compile a sufficient reasoning subsystem nor demonstrate compute savings. See [seek 7 and contrary evidence](research-scans/2026-12-29-ten-seek-decision-models.md#7-weight-space-separability-and-recurrence) for controls and experiment implications. Future reproduction on compact checkpoints must establish necessity, sufficiency, restoration, cross-domain interference and actual full-system costs, not only score losses.

## Paired language-to-program source: NL-RX

- Source: [DeepRegex data](https://github.com/nicholaslocascio/deep-regex/tree/096490db7f4b0394fbb46b914cb35a0aa1cba29c/datasets), [original paper](https://arxiv.org/abs/1608.03000). Publisher dataset README declares MIT; all four paired source/target files and license pinned in [X527 protocol](regex-language-admission-protocol.md). No third-party code executed.
- 10,000 generated target expressions with both human paraphrase and synthetic specification; exact paired labels, not separately adjudicated human intent. The original regex dialect includes intersection, complement and word-boundary semantics; Python `re` is not a valid oracle for the full corpus.
- [X527](../runs/X527-dev-001/README.md) groups by paired row, normalized prompt and exact target before splitting; connected group split retains 959 grammar-eligible heldout pairs with no exact source/target leakage. Semantic overlap and ambiguities must be assessed separately. Use an independently validated automata equivalence checker and a new preregistered split before any model evaluation. No training or evaluation of heldout responses yet.

## LongMemEval-V2 (2026-12-31)

[Apache-2.0 dataset, pinned revision](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/tree/f152293e235517d504809563c833d7190b8c713b)
for synthetic web and enterprise memory trajectories. [X566 admission audit](../runs/X566-dev-001/README.md) independently checked the manifest and both haystack maps. All 451 distinct questions, including 55 enterprise dynamic/state abstention questions with null question image. Both tiers have only two disjoint exposure components (domains); every enterprise dynamic question shares trajectories with every other. No independent enterprise train/test exposure groups under the original mapping. This does not prove gold-answer leakage. Null question image is not evidence of text-only solvability. The published 1.2 GB trajectory file and screenshots remain unacquired. Prioritize bounded evidence-coordinate review and competent oracle reader before retrieval experiments; compare descriptive fixed-haystack cold/warm retrieval without claiming cross-environment transfer.

## JSON Patch public conformance tests

- **Resource:** [json-patch/json-patch-tests at pinned revision](https://github.com/json-patch/json-patch-tests/tree/2a928f9044aad35c74e2788d498bcf2c6b91adea).
- **Scope:** two inert JSON case files, 112 rows total; [X569](../runs/X569-dev-001/README.md) independently verifies Git blob identity and rejects duplicate member names in both files. [X570](../runs/X570-dev-001/README.md) quarantines both affected rows completely and tests all 42 eligible cases for a restricted test/replace/remove interpreter. Pins and hashes in [protocol](pointer-recurrent-patch-protocol.md).
- **Limitations:** public regression fixtures, not uncontaminated training or general language-understanding evidence. No original source copied into this repository; license for redistribution or training not independently qualified. Use exact row semantics, not last-member-wins decoding. Other operations are outside tested scope.

- [GrainWiC pinned evaluation-only lexical sense pairs](https://huggingface.co/datasets/cardiffnlp/GrainWiC/tree/c0eae8a9555a11cba7c6c9fa6420ce21876cc7de): [X572 source admission](../runs/X572-dev-001/README.md), 32+32 frozen fine groups, independent graph replay. No raw redistribution, evaluation tuning or gold-definition leakage.

### Independently annotated sense contexts

- [Maru et al. WSD hard benchmark](https://github.com/SapienzaNLP/wsd-hard-benchmark/tree/74ff055519b3c426330df9974a6603a0e638a3db), [primary paper](https://aclanthology.org/2022.acl-long.324/), CC BY-NC 4.0, 42D BNC fragment terms. [X575](../runs/X575-dev-001/README.md) verifies source/menu metadata, but ALLamended has only 23 XML document IDs; 32-document qualification held. No scores or raw redistribution. 42D is a rare-sense challenge, not a balanced competence gate.

## Spool: communication protocols for agent teams (2026-12-31)

[Spool at pinned revision](https://github.com/matt-quant-heads-io/spool/tree/5886faa458e09319e520d602f108adaa39b12de5), [protocol guide](https://github.com/matt-quant-heads-io/spool/blob/5886faa458e09319e520d602f108adaa39b12de5/docs/protocols.md), [task results](https://github.com/matt-quant-heads-io/spool/blob/5886faa458e09319e520d602f108adaa39b12de5/docs/task-runs.md) and [security boundaries](https://github.com/matt-quant-heads-io/spool/blob/5886faa458e09319e520d602f108adaa39b12de5/SECURITY.md). MIT license at the pinned commit; user-supplied source. README and documentation reviewed; no upstream code executed, models downloaded or GPU jobs started.

The pattern is relevant to our Rust/Python runtime: Python task and tool definitions, YAML-selectable communication topology, and a Rust message router which enforces role-specific delivery and model assignment. The host reconstructs final votes against the delivery log. Five protocols cover peer groups, hierarchy, paired debate, recursive delegation and committee judgment. Eight-person boards with cross-group direct messages bound each peer's incoming evidence independently of swarm size. MCP integration exposes local inboxes and boards to existing clients. Treat this as orchestration middleware and an experiment comparison, not a verified autonomous runtime.

**Reported evidence, not reproduced here.** One 109,000-peer replay using Qwen3-0.6B on eight H200s took 479 seconds after startup, with 545,000 model calls and all final votes accounted for; the mean probability rose from 85.99% to 87.92%, against a market midpoint of 50%. The reported compute charge was USD 4.20 before setup/shutdown and transfers. Neither agreement nor complete vote delivery establishes forecast accuracy. The smaller 15-run study is particularly useful: checkout hierarchy chose the wrong diagnosis despite valid reports; debate passed a string-based latency evaluator despite an incorrect total. Each task/protocol combination ran once, and the hierarchy used a different model mix. These data do not rank protocols or show a scaling benefit in correct work per dollar.

**Security and fit.** The application targets a trusted single-user host, with no dashboard authentication and common OS-user access to agent sockets. Model text can repeat private inputs. The router's delivery checks are distinct from formal end-to-end isolation, source authenticity, current permissions, crash-safe effects, or correctness. Trusted Python tasks execute with the user's permissions. Do not expose the dashboard, load unreviewed harnesses, connect paid GPU services, or interpret a verified vote as an authorized decision.

**Proposed comparison, not preregistered or measured.** Reuse [X518's scoped communication protocol](scoped-swarm-event-protocol.md) and the [verified compound AI specification](verified-compound-ai-spec.md). First inspect the pinned router and replay code with inert model adapters, then compare one direct worker, independent candidates with no communication, a scoped board, hierarchy and recursive delegation on identical text evidence and total model/tool/verification budgets. Use independently labeled causal evidence tasks where one worker has an informative observation, misleading replicas are correlated, and evidence may be revoked. Track recovery of the informative source, wrong releases, held decisions, redundant messages, total calls and CPU time per independently accepted result; require current evidence and authority on every release. Verify log identity and outcomes separately. Compare against cheap checkpoint polling, which already won the X518 economic comparison. Only move to real small-model inference after a reviewed local offline adapter passes the delivery and budget gates. Do not increase population until the small comparison shows repeatable benefit.

## Science Intelligence Index / SciOpt (2026-12-31)

[Primary paper](https://scienceintelligence.org/sii-paper.pdf), [task catalog](https://scienceintelligence.org/tasks), [pinned dataset](https://huggingface.co/datasets/hhhhhhejia/sciopt/tree/c7008f05193a4be8bd220fc60390489004c28228), [published manifest](https://huggingface.co/datasets/hhhhhhejia/sciopt/blob/c7008f05193a4be8bd220fc60390489004c28228/manifest.csv). Authors Hejia Geng and Zesen Huang. Reviewed paper Sections 2–7 and Appendices E–F, dataset card, tree, manifest and data license. Publisher CC BY 4.0 for data/tasks/traces, MIT for analysis/scripts; third-party excerpts retain original terms. No upstream program executed or task/trace archive downloaded.

**Evidence from the paper, not our reproduction.** Ten agent systems tackled 124 tasks in 39 fields with at most four hours per run; 25,886 intermediate programs were graded separately. For ideas absent from instructions, adoption differed by 48 percentage points between top and bottom groups. Among 193 ideas all six attempted, full implementation was 84% versus 50%. Large revisions agreed in direction on practice and unseen data 94% of the time; tiny ones only 65% (Figure 8, unequal change-size bins). Removing 17 dataset-specific tasks erased the leading system's 20-point Elo advantage. The ideal hindsight selector improved mean final normalized score by at most 0.0243. One run per system/task, unequal actual budgets, retrospective AI labels and an anchor optimized with access to sealed scores limit interpretation. The comparison describes the whole agent/harness, not intrinsic model capability.

**Artifact inventory independently checked.** Manifest SHA-256 `782516511805162ec5c17e75b37245ec2991e4fdd60277be521e845944202288`; 184 entries totaling 1,450,695,798 bytes (manifest excludes itself). Ten task archives total 91,927,535 bytes; 100 trace archives total 1,352,872,490 bytes. Only nine released tasks count toward the index; nickel-strain intentionally exposes a practice/grader mismatch. The other 115 scored task packages remain unreleased. The public tasks include their original hidden data and reference programs, so they are development/regression fixtures, not fresh heldout tests. The catalog includes json-transcoding and inventory-routing, both especially relevant to text/structured-data efficiency. The four small numerical files below total 1,624,097 bytes and are a preferable first acquisition; hashes are publisher assertions until the bytes are independently verified.

| Path | Bytes | Manifest SHA-256 |
| --- | ---: | --- |
| data/versions.csv.gz | 805095 | `125fd03514f752e1aa51476f344614ced797c61922a4f20d93c99713a06c5ae0` |
| data/lineage.csv.gz | 329082 | `eb1789f7c9dfbfd3e6ac3f7991bbfb9007e50eba5cfe817b4e8daa3ac2fd3986` |
| data/tokens.csv.gz | 28984 | `2bb4eaabddb36eb495f2edc720f7e3926fa7f8e70a6371dfbdc1fbb19bc2f351` |
| data/paper_curves.csv | 460936 | `7fb9f5f8fb7ad64440366b007b986199a07097a628d9ee54e847f4a82cb3bbb2` |

**Research agenda: make experiments themselves more intelligent.** A durable research worker should retain hypotheses, the rationale for each intervention, parent-program content hashes, source revisions, the conditions under which a test actually falsifies a hypothesis, and the cumulative execution/verification budget. A disappointing bundled experiment is insufficient to disprove every component. Prioritize informative isolated experiments and alternative implementations before final-candidate reranking. Preserve rejected work as evidence rather than treating discarded source as valueless.

Proposed next bounded study, not yet preregistered: independently validate the small version/lineage files against the pinned manifest, determine which versions were actually visible at each decision, quarantine inconsistent anchors and excluded tasks, and split by task family, not by correlated revisions. Freeze a decision policy using only information available up to each checkpoint, comparing latest, best practice score, conservative improvement thresholds, and evidence-driven retest. Seal score fields until evaluation; reconstruct rewards independently; report missing-parent coverage and resource cost. This is retrospective fixed-candidate policy replay, not causal evidence for a changed search trajectory. Separately create fresh small CPU tasks with identical mechanisms but changed input generation and independent judges, using an ordinary-code baseline and an intentionally misleading practice metric to measure resistance to shortcuts. Compare hypothesis persistence/isolated ablation against ordinary hill climbing under matched total execution budgets. Do not train on the public tests or claim a blind SII rating; do not run archived agent code without source review and isolation.

## OpenClaw Gym

- **Resource ID:** R-openclaw-gym
- **Source:** [pinned repository](https://github.com/vincentkoc/openclaw-gym/tree/0517ac0ef991407cdb0988db5ffdfac06cfd5329), MIT software and synthetic examples; external task/dependency terms separate. User supplied 2026-12-31.
- **Use:** Independent task grading, episode collection, offline RL transitions, reward validity, budget reservations and tool-set ablations. [Source review and bounded proposed integration](research-scans/2026-12-31-openclaw-gym.md). No execution or replication.

## Autoresearch Swarm / ClawPatch

- **Resource ID:** R-autoresearch-swarm-clawpatch
- **Source:** [Swarm pinned](https://github.com/vincentkoc/autoresearch-swarm/tree/c2a5de90606a1ffd3474620cd5a45a7a895a228d), [ClawPatch pinned](https://github.com/openclaw/clawpatch/tree/a99dde6679985b288fdafaf28757d4a1b6b451ca), both MIT. User supplied December 31, 2026.
- **Use:** [Updated review and proposed controlled comparison](research-scans/2026-12-31-research-swarm-clawpatch.md): persistent trial/attempt state, proxy-vs-truth audits, source-bound findings, independently verified repairs, explicitly gated publication. [Prior profile review](vincent-koc-project-review.md) also covers QwenGameBoy and ShellBench. No execution or replication.

## Cookout

- **Resource ID:** R-cookout
- **Source:** [Pinned repository](https://github.com/mattpocock/cookout/tree/e0e2e22af24bd4b5c371645f58ffd7bb42ff2058), MIT; user supplied December 31, 2026.
- **Use:** [Source review and bounded coordination comparison](research-scans/2026-12-31-cookout.md): human/agent message board, agent identity and revocation, mention-triggered sessions, pending decisions, acknowledgement and recovery. Board conversation is not a trusted job ledger or authorization; Claude Code joining is the currently documented integration. No execution or deployment.

## Agent factory feedback, CI and coordination
- **Resource ID:** R-agent-factory-feedback-ci
- **Sources:** [Microsoft review-loop study](https://commandline.microsoft.com/software-factory-experiment-learning-loop-vs-conversation-loop/), [OpenClaw CI study](https://vincent.build/openclaw-ci-cost-reduction/), [Vstack pinned](https://github.com/vincentkoc/vstack/tree/37f72b1cdffcfad1b6f13dd414af6ff7ab4cf662) (MIT), [AI Coding Dictionary pinned](https://github.com/mattpocock/dictionary-of-ai-coding/tree/8a56b8ae80dd184f83a958e898516bff52653633) (no reuse license established).
- **Use:** [Reviewed evidence and candidate lab application](research-scans/2027-01-01-agent-factory-feedback.md). Separate verified findings from advice acceptance; evaluate revision-bound review/CI reuse and durable claims against existing baselines. No execution or installation.

## Latent space programming
- **Resource ID:** R-latent-space-programming
- **Source:** [CMU project page](https://latent-space-programming.github.io/), December 29, 2026; full paper pending at review.
- **Use:** [Source review and text-first research proposal](research-scans/2027-01-01-latent-space-programming.md): scoped intermediate-state interventions, reusable skills and strict independent verification alongside weight-space programs. No reproduction or model execution.

## Latent Concept Model and Code Vision
- **Resource ID:** R-lcm-code-vision
- **Sources:** [LCM Part I](https://carl-allen.github.io/latent_structure_part1.html), [pinned implementation](https://github.com/carl-allen/latent-concept-model/tree/968dce78349f060053131e8b6526bd5d7123a8cf), [pinned codebook](https://huggingface.co/datasets/carl-allen/qwen3-4b-lcm-codebook/tree/9e0a78bbf3439d31915fdba14aa0d09fd86ae69c), [Code Vision primary paper](https://hokindeng.com/code-vision.pdf).
- **Use:** [Source review and cheap artifact preflight](research-scans/2027-01-01-concept-codebook-and-code-vision.md). Verified small sparse file and token indices; investigate concept-aligned handoffs and executable specialist synthesis against ordinary-code baselines. No model-quality reproduction.

## Bias-optimal neural universal search
- **Resource ID:** R-bonus-symbolic-learning
- **Source:** [Schmidhuber et al., BONUS](https://arxiv.org/abs/2612.37003), December 22, 2026.
- **Use:** [Primary-paper review and falsifiable symbolic-learning hypothesis](research-scans/2027-01-01-concept-codebook-and-code-vision.md#bias-optimal-neural-universal-search-bonus-and-symbolic-learning). Compare prior-guided symbolic search, scratch search, direct deterministic methods and neural adaptation at matched end-to-end budgets. No reproduction.

## Shell and reliability-first software factories
- **Resource ID:** R-shopify-shell-reliable-factory
- **Source:** [Shell](https://shell.app/), [Shopify launch, December 21, 2026](https://www.shopify.com/news/introducing-shell).
- **Use:** [Source review and design implication](research-scans/2027-01-01-shell-reliable-software.md). Durable trusted substrate, generated extensions, draft review, and explicit authority; compare complexity and independent correctness rather than code volume. No deployment.

## Design-system template
- **Resource ID:** R-design-system-template
- **Source:** [Pinned repository](https://github.com/jtriley2p/design-system-template/tree/e35f88a9e9505ae172b0929bf32a730cb717aea9); no license established.
- **Use:** [Reviewed constrained-library generation pattern](research-scans/2027-01-01-shell-reliable-software.md#design-system-template-constrained-generation); central typed tokens, generated targets, reusable skills and contract checks. No reuse or execution.

## Heuristic learning
- **Resource ID:** R-heuristic-learning
- **Source:** [Zeng and Long 2612.48653](https://arxiv.org/abs/2612.48653), [pinned MIT source](https://github.com/giogio444/heuristic-learning/tree/07aae51ff077b46a40a29dc4dcc8f468eb47a2a8).
- **Use:** [Primary review and text-first experiment direction](research-scans/2027-01-01-heuristic-learning.md): paired trace-led program revisions, module factorial comparisons, and replacement of learned decisions by simpler rules. No replication.

## Big O Speedrun
- **Resource ID:** R-big-o-speedrun
- **Source:** [Exact DFT challenge](https://bigospeedrun.com/exact-dft), [merged proof PR 454](https://github.com/bigospeedrun/verifier/pull/454).
- **Use:** [Proof-gated algorithm research pattern](research-scans/2027-01-01-big-o-speedrun.md): exact challenge semantics, verified cost bound, independent kernel/audit, attribution and immutable publication. No local proof rebuild.

## Spectral latent diffusion language models
- **Resource ID:** R-spectral-latent-diffusion
- **Source:** [A Spectral Perspective on Latent Diffusion Language Models](https://arxiv.org/abs/2612.42077v1), December 25, 2026.
- **Use:** [Primary-paper review](research-scans/2027-01-01-spectral-diffusion.md): separate computation clocks for long-range structure and local token binding; compare with explicit symbolic binding and matched-cost baselines. No reproduction.

## PhaseAttn
- **Resource ID:** R-phase-attn
- **Source:** [Pinned MIT v12 source](https://github.com/jacksonjp0311-gif/phase-attn/tree/d75a3e7cf5f8d2316b0b904e89f6414dd94a2c53).
- **Use:** [Source and receipt review](research-scans/2027-01-01-phase-attn.md): asymmetric KV quantization, rotary-key transfer, typed cache compatibility and falsifiable attention diagnostics. Author-reported results only.
