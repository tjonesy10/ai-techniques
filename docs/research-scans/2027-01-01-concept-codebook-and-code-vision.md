# Concept codebooks and code as a model

Maintainer links reviewed January 1, 2027 UTC. Two distinct research directions: align learned representations through a common interpretable basis, and use a model to construct executable per-task solutions. Neither establishes general intelligence or general efficiency.

## Latent Concept Model (LCM)

[Carl Allen's Part I](https://carl-allen.github.io/latent_structure_part1.html), [pinned MIT implementation](https://github.com/carl-allen/latent-concept-model/tree/968dce78349f060053131e8b6526bd5d7123a8cf), [pinned CC BY 4.0 codebook](https://huggingface.co/datasets/carl-allen/qwen3-4b-lcm-codebook/tree/9e0a78bbf3439d31915fdba14aa0d09fd86ae69c). Reviewed theory, recovery, Tables 2–3, stitching discussion and scope, repository README and dataset card/API.

Under compositional concept and emission assumptions, the proposed model approximates centered output logits by a sparse word-concept matrix and conditional concept scores. It recovers a dictionary from frozen output weights and unlabeled activations, then refines the mixing matrix; this is optimization, not a gradient-free extraction theorem. On the author's 2,048 contexts, hybrid logits replacing only 31,588 whole-word rows yielded 0.062 nats teacher-relative KL, 87% top-1 and 99.5% top-5 agreement; matched random sparse codes gave KL 0.913. Reported PPL multiplier is exp(KL), not corpus perplexity against independent ground truth. Static cross-model ridge readouts give 96.5–99% median AUROC with 80/20 matched-word splits and training-only regularization selection. Sparse precision matters. The direct continuous bridge beats the binary bridge on 4/6 same-tokenizer architecture transplants, while the binary bridge wins 4/5 cross-tokenizer perplexity comparisons. These are author results, not ours. Whole-word output geometry does not establish a shared internal reasoning algorithm or causal concept identity, and the assembly is rank-limited.

### Verified artifact preflight

API metadata at the pinned dataset revision confirms an ungated CC BY 4.0 resource. Two small files were downloaded from their exact revision resolve URLs and independently hash-checked; the third is metadata only.

| File | Bytes | SHA-256 | Local check |
|---|---:|---|---|
| W31d_P1b_BlobPruned_P.npz | 1,235,682 | f37aca3728d14a6680578bfbf1b5f3d5e26ef90b12b8b2936fd58619f2767b06 | exact |
| whole_word_clean_indices.npy | 252,832 | 63b3a7f3f3719961764bc155d20e040eb4a8e3e0c97d98a547f18f88bd369b46 | exact |
| W31d_P1b_BlobPruned_M_ft.npy | 166,594,688 | 2dca99ae9b38cab63a455841372a6c2f60946169787d16f90795cc4fd47cef83 | API LFS hash only |

Using NumPy with pickle disabled, the COO arrays contained 518,150 distinct in-range integer index pairs, shape 31,588 × 16,269, covering every row and column, 16.40338 active bits per row. The token index array contained 31,588 distinct nonnegative integers. No token semantic decoding, full mixing matrix download, model inference, recovered concept judgments or downstream reproduction. These are artifact integrity facts, not validation of the concepts. No upstream code executed. The 1.49 MB pair is suitable for a small first CPU study.

### Text-first research implications

Before latent editing, ask whether a readable shared interface actually preserves transferable information. For a frozen qualified model pair, compare raw static embedding regression, random sparse codes at matched sparsity, recovered codebook bridge, direct lexical alignment and explicit typed handoffs (our X519 baseline). Require matched vocabulary, no leakage across inflection/lemma families, disjoint task families and held-out contexts; score sparse precision/recall, KL, exact behavior and resource cost separately. Determine whether shared lexical structure transfers across actual recurrent steps, not just final output heads. Avoid extrapolating static alignment to memory, proof, or general reasoning. A subsequent benign scoped latent intervention could be admitted only with independent target and preservation checks. Do not pursue safety-probe bypass or suppression of protective behavior. Complete the ten-pass gate before designing a new experiment.

## Code Vision

[Project](https://code-vision-model.com/), [primary paper](https://hokindeng.com/code-vision.pdf), Luo et al. Reviewed abstract, Sections 3–4 and discussion in introduction. Code Vision gives Astra a per-sample workspace and classical numerical libraries but no additional learned predictor, training, network, or reference labels. On 303 public samples across nine tasks it leads the chosen specialist on five aggregate metrics. Of these samples, 229 were development-held-out; 74 comparison, with 28 videos shared across two tasks. First attempts permit 64 model requests within an hour, remote inference plus two CPU cores/5 GiB; specialist GPU conditions differ. Iterative versus one-response comparison on 50 samples favors iteration on six tasks at about twice the elapsed time. Both systems have missing first outputs (293 versus 292 valid); repeat-completed pairs are exploratory. Specialist flow and multi-object tracking remain stronger. This is not matched-resource superiority or proof of reusable cross-video algorithms.

**Application:** transfer the pattern to text/code/structured tasks: expensive model proposes a measurement and executable program, deterministic runtime computes and checks it, independent grader checks meaning and exact outcome. Distinguish per-instance constants from reusable algorithms; freeze reusable code before fresh streams. Compare against simple code, one-pass synthesis, repeated model inference and amortized reuse at matched resource budgets. Distinguish offline revision from incremental commitments; do not permit lookahead into future events. No new vision dataset required for the text-first lab.

## Bias-Optimal Neural Universal Search (BONUS) and symbolic learning

[Schmidhuber et al., arXiv:2612.37003v1](https://arxiv.org/abs/2612.37003), December 22, 2026. Reviewed primary full text, definition 1.1, algorithm 1, sections 2–4 and tables 1–4. The LLM supplies a conditional prior over program prefixes, whose probability is the product of conditional token probabilities. Each doubling phase grants a prefix a time allowance proportional to its probability; incremental execution, verification, backtracking and state restoration share that budget. Prior solved programs can be reused in subsequent tasks (OOPS-style). The proposed scratch-search reserve protects against harmful reuse bias. This is a hybrid, not a gradient-free foundation model.

| Task | Model | Greedy | Matched-token strongest decoding baseline | BONUS |
|---|---|---:|---:|---:|
| HumanEval, 164 tasks | Qwen3-4B | 76.8% | 93.9% | 97.6% |
| MBPP, 500 tasks | Qwen3-4B | 64.4% | 85.8% | 93.6% |
| SciCode, 288 subproblems | Qwen3.8-27B | 38.5% | 44.4% | 59.0% |
| Game of 24, 100 puzzles | Qwen3-4B | 13% | 66% | 100% |
| 2×2×2 cube, 100 puzzles | Qwen3-4B | 0% | 29% | 96% |

Author-reported, not replicated. SciCode reuse increases success from 45.5% to 59.0% while cutting mean expanded tokens from 45,504 to 38,691 per subproblem; previous unverified syntax-valid code may still enter the interpreter if no verified answer was found. The experiments begin with a 60-second phase and allow up to 24 hours per problem; matching expanded tokens is not matching overall CPU/GPU time, wall time, memory, or energy. The verifier supplies benchmark tests during search; passing those tests is not a proof of the intended specification, and no independent hidden-test generalization is established by these scores. Puzzle-specific deterministic algorithms are essential additional baselines.

The mathematical guarantee is relative to the chosen prior, candidate space, verifier and computational model; a candidate with tiny prior probability can incur a huge multiplicative overhead. A uniform constant independent of problem size needs additional conditions on the prior and solver representation. Efficient state rollback is an assumption for the theoretical schedule, not permission to undo arbitrary external actions. A search failure under a finite budget does not show nonexistence. Asymptotic search optimality is not equivalent to data efficiency, practical optimality, or general intelligence.

**Research hypothesis:** learned weights may become primarily a proposal/representation mechanism, while reusable symbolic algorithms, causal models, explicit memory and verification carry an increasing fraction of routine computation and continual learning. Test the stronger claim that symbolic learning can supplant parametric adaptation, rather than assuming it. Compare a pure symbolic DSL/grammar search with uniform or description-length prior, a model-guided prior with frozen weights, a direct neural baseline and a parametric adaptation baseline where affordable. Use benign typed text-to-program tasks with fresh hidden semantics and independent exact checks; measure total proposal, verification, search, rollback, memory, failed searches, amortized reuse and human clarification costs. Compare against existing ordinary-code baselines and check transfer under renamed entities and changed rules. Start with bounded, sandboxed pure functions; no side effects, unbounded search, automatic model modifications or publication based on test passes alone. This connects directly to the existing weight-space/looped-transformer work: compile verified algorithms only when recurrence or learned interfaces bring a measurable benefit. Perform the ten-pass research gate before a novel implementation.
