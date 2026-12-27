# Scope completeness, composition horizon, and calibration

Four primary source reports from the [08:30 scan](research-scans/2026-12-27-0830.md), read through alphaXiv. All numeric results below are author-reported, not local replications.

## Candidate completeness before expensive reasoning

[RepeatMem](https://arxiv.org/abs/2612.34253v1) materializes postings of extracted session keys. A language model compiles a question into a restricted Boolean selection expression, parsed as an AST. Rather than requiring every condition to match an individual session, convert the formula into satisfying truth cubes and score sessions by minimum Hamming distance plus IDF for required keys. Fuse the rankings with native memory retrieval. This is an interesting alternative to flat vector ranking when a question asks for *all* qualifying evidence.

Table 2 full coverage (same per-query top-ten cap as native, or fewer where native returns fewer):

| Base | LongMemEval 500 | BEAM-100K 355 | MemBench aggregative 1,000 |
|---|---:|---:|---:|
| Mem0 | 17.8→80.0% | 6.8→28.7% | 0→0% |
| A-Mem | 80.2→91.6% | 40.6→47.9% | 5.4→12.4% |
| LightMem | 93.4→96.8% | 50.1→52.1% | 21.7→27.1% |

Mean FC gain 13.4pp; recall/nDCG +16.0/+14.2pp. Strict-to-Hamming execution without IDF increases FC from 28.1 to 35.4%; BM25 alone beats RepeatMem alone on BEAM nDCG (47.1 vs 39.5). Full scan 13.1s/query vs RepeatMem 1.2s + 8s construction/corpus, excluding failed inference; native methods 0.02–0.12s/query. Timing uses Qwen2.5-3B on two A100 GPUs and bge-m3 on one A100, not the GPT-5-mini quality setup. Index size averages .38MB/corpus excluding underlying native memory. Top-five generation LLM-as-judge relative win 50.4–65.7%, not absolute answer accuracy. Gold sessions can exceed output caps; Boolean query and extracted-key errors remain, and the truth-cube representation may grow combinatorially. No exact retention, time/revision semantics, or safe execution guarantee. Test against X384 size-aware retrieval using an unused corpus and preserve full source IDs; separate oracle scope from predicted scope, cap actual serialized bytes instead of just session counts, add failed-run costs.

[What Matters Under a Token Budget?](https://arxiv.org/abs/2612.40094v1) compares BM25+MiniLM RRF with cross-encoder reranking and separate extracted memory. Prespecified 512-token history-content comparisons (84 LongMemEval and 200 LoCoMo questions): FT5 top-50 improves accuracy from 63.1 to 85.7% and from 46 to 57% respectively. LongMemEval annotated complete coverage 61.9→84.5%. Development evaluation found 29/39 remaining missed turns absent from the candidate pool. At 2,048 tokens, a post hoc top-100 instead of top-50 increases LoCoMo accuracy 60→66%, usage 76.7→99.8%. At shared 4,096/8,192 pools, pretrained cross-encoder had no observed accuracy disadvantage versus fine-tuned across four conditions; two favorable contrasts excluded zero, exploratory. The answerer was Sonnet 4.6, primary judge Opus 5.5, secondary GPT-5.5 selected only. Estimated answer charges LongMemEval .0044 dollars for FT5@512 vs .3762 full context, excluding local compute, training, indexing and judges; Mem0 incurred separate extraction $143.41/73 fully ingested states and $39.62/ten LoCoMo chats. Eleven LongMemEval histories incomplete due to content filtering, and 16/178 test gold turns duplicated in train histories as non-pool negatives. Ten LoCoMo chats, reused questions in extensions; not independently confirmed. Annotated evidence and downstream correctness are separate. Compare cheap reranking with X384 and actual context serialization cap before considering fine-tuning.

## Spend recurrent compute only if it improves decisions

[Looping Can Improve LLM Self-Assessment](https://arxiv.org/abs/2612.36998v1) tests TML-d24-varloop-research, a research variant of Inkling 2 Mini (26.4B total, 3.4B active at one loop). Four depths (1/2/3/5) × three reasoning-effort levels, on 3,727 questions with valid confidence at all settings and both self-assessment protocols. Includes SimpleQA Verified, NQ, HotpotQA, GPQA Diamond, and text-only HLE Diamond knowledge/reasoning subsets.

Table 12 mean query-level results:

| Configuration | Estimated relative decoding cost | ECE ↓ | AUROC ↑ |
|---|---:|---:|---:|
| 1 loop low | 1.00 | 30.00 | 71.06 |
| 2 loops low | 1.09 | 23.71 | 72.41 |
| 3 loops low | 1.30 | 22.86 | 72.78 |
| 5 loops low | 2.01 | 22.34 | 73.47 |
| 1 loop high | 2.27 | 30.33 | 70.58 |

Post-answer 1→2 low changes ECE 32.15→27.42 at 1.18× cost; AUROC 73.09→75.57. Extra explicit reasoning can increase confidence even when wrong. Looping does not eliminate overconfidence, particularly after answering. Cost is estimated decoding, not runtime, full-system energy or cost per accepted task; valid-output intersection excludes failed confidence formatting and limits generalization. Model-specific; ordinary Inkling checkpoint is not this variable-loop research variant. For local Dory and Inkling, compare one-token confidence/margin, depth agreement, and calibration on fresh samples with independent exact labels; report invalid, false accepts, calibration and whole CPU cost. Don't treat confidence as authority.

## Composition: evaluate the hardest step and the whole result

[ResearchTree](https://arxiv.org/abs/2612.39702v1) decomposes 40 September 2026 theoretical papers (ten each in combinatorics, complexity, statistical mechanics and high-energy theory) into 2,065 self-contained tasks including 1,412 atomic leaves. Model answers every node independently, then a judge scores coverage of reference leaf derivations. Research horizon is fitted task size in leaf steps at expected score 0.5; decomposition deficit integrates missing coverage over frontiers. Not an autonomous research-time or discovery metric. Most leaf reference solutions include inferred steps; no domain experts audited before evaluation; authors of 20 papers later reviewed a sample. Papers postdate nine model releases but training data not audited. Ten models, two labs' own harnesses, $0.01–$1.22 listed solving cost per query, not training or total cost.

Table 2: Qwen3.5-9B LoRA two curricula, same 1,139 height-0–3 tasks from 20 papers, 256 planned updates (Appendix D notes curriculum actually applied 240); GRPO/CISPO, Qwen3.8-27B reward judge. On 284 composite tasks in 22 unseen papers (including two external papers), local judge base .339, mixed .393 and curriculum .439; independent Sonnet 5 mixed .484 vs curriculum .505, paired gain .021 [0.014,.030]. PRL-Bench independent score 27.9→29.7, HARDMath2 36.4→36.8, RealMath 22.6→23.1, ArXivMath 23.0→23.9; external results mixed and modest. One seed/run per arm, single-turn tool-free training is different from agent benchmark; judge-family and reference-path dependence, not universally correct. Base 9B estimated research horizon 3.6 steps. Open dataset and builder linked by paper; formal proof/executable evaluator preferred wherever feasible.

A local successor to X387 should compare a factorized relation proposal followed by independent binding and executable checking, versus full signature retrieval and a grammar baseline. Report atom-, intermediate-, and whole-plan accuracy separately under a fresh source and budget, reserving separate held-out structure and human paraphrase tests. Curriculum supervision could help learn composition, but test inexpensive nonparametric or supervised baselines before RL. Scope retrieval is complementary only if exact predicates and relevant source coordinates survive semantic compilation.
