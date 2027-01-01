# Focused research: weight-space programming and looped transformers

Maintainer direction, December 28, 2026, 17:54 ET. Make the intersection of these subjects the immediate research priority. Maintain the live X429 calendar receipts and scheduled literature scans; other persistent-worker tasks can wait.

## Why combine them?

Weight-space programming writes an algorithm or targeted capability into model parameters instead of learning it exclusively through optimizer updates. A looped transformer repeatedly applies a shared block, providing additional computation without adding distinct block weights. They are independent mechanisms: a learned loop is not a programmed algorithm, and a written tensor program need not recur.

The strongest project hypothesis is a small **library of recurrent neural programs** with explicit state, typed interfaces, bounded depth, versioned weights and independent result checks. A larger model could design or repair a program offline, after which a small model can select the appropriate specialist and execute locally. Ordinary exact code is the mandatory baseline. A neural program has to earn its place through a capability, integration, portability, generalization or efficiency advantage; replacing fast classical algorithms with slow matrix operations is not an achievement.

## Starting evidence

- [LoopedWSP](https://arxiv.org/abs/2612.41432v1) reports analytical sparse transformer weights that solve bounded algorithm tasks with length extrapolation. [Our X298](../runs/X298-heldout-001/README.md) independently reproduced 112 parity/chain cases; [X299](../runs/X299-heldout-001/README.md) reproduced 80 graph cases across three depths. Classical code was about 531x and 294x faster, respectively, on the measured CPU workloads.
- [X300](../runs/X300-heldout-001/README.md) composed three released specialists with exact results, but 42/144 induced intermediate faults escaped final-only scoring. Exact stage checks rejected them all. Neural execution was about 196x slower than the exact pipeline.
- [X301](../runs/X301-dev-001/README.md) and [X302](../runs/X302-dev-001/README.md) tried actual Dory2.0-4B and Inkling 2 Mini for routing; both failed adoption gates. Preserve a typed applicability checker instead of relying on model voting. These trials were limited to small authored development sets.
- [Self-rewriting and WeightSmith review](weight-space-programming-review.md): editing existing language-model weights is a separate, more uncertain capability; existing reported evidence includes negative transfer, fractional tie scores and substantial teacher cost. Start with purpose-built isolated specialists, not arbitrary edits to a deployed model.
- [Looped transformers](looped-transformers.md) and the [22:30 scan](research-scans/2026-12-28-2230.md) cover adaptive depth, whole-loop pruning, state/cache management and depth-specific distillation. Do not assume convergence implies correctness or weight sharing implies less compute.

## Experimental sequence

| Stage | Question | Deliverable and test |
|---|---|---|
| A. Compile recurrence | Can a generic compiler convert a declarative bounded finite-state program into shared attention/MLP weights without training or hidden solver code? | CPU reference compiler and interpreter; fresh programs and sequences; independent reference traces, precision margin, halt/depth and corrupt-weight controls. |
| B. Programmable capabilities | Can a model write the declarative program or a restricted sparse tensor edit that works on unseen cases, rather than hand-authoring every network? | Compare deterministic compiler, model-proposed program, restricted direct tensor edits and exact code. Record teacher attempts and total construction cost. Keep untrusted proposals inert until checked. |
| C. Learned and programmed hybrid | Can exact programmed transitions provide structure or feedback that improves a small learned network on tasks with uncertain observations? | Compare exact, learned, programmed and hybrid at matched data and resource budgets. Analyze failures before investing in training. |
| D. Adaptive recurrent depth | Can loops be allocated on demand, halted on an independently checked state and resumed without losing information? | Compare fixed budgets, validated stopping and bounded continuation, including extra loops, invalid states, precision and held cases; distinguish looped hidden state, KV and durable memory. |
| E. Compound worker | Can a small text model use a library of these modules to solve sustained tasks more reliably or cheaply than direct reasoning? | Same data, authority, tools and accepted outcomes; real Dory/Inkling routing when feasible. Reuse W0–W4 durable state, source revisions, Lean/Rust guarded transitions and receipts. |

## First implementation: compiler for finite-state sequence programs

Build a generic numerical module implementing a finite-state transducer with a finite alphabet, complete transition table, fixed maximum sequence length and explicit terminal state. Use one shared recurrent attention block to select the token at the current position; the token position and input symbols are immutable initial encodings. A feed-forward ReLU block combines the current state and selected symbol, and a programmed matrix determines the next state. A position update and terminal rule advance or hold state. No transition table lookup, classical inference, gold result, or per-example weight rewrite occurs in the neural forward pass. Inputs are typed; the input adapter must not solve the task. Start with one controller token and an immutable token bank; describe the architecture honestly as a recurrent cross-attention/MLP specialist, not a full pretrained language model.

Use separate one-hot state and symbol subspaces, with analytically bounded attention error and ReLU conjunctions. A scale can ensure the selected token has a unique margin; report the actual minimum margin, error across depth, effects of precision and whether a fixed point is truly preserved. A valid program artifact contains declarative source, deterministic tensor construction, shapes, numeric dtype, bounds and content digest. A transition verifier can check all finite source state/symbol cases separately from full sequence rollout. A later Lean proof should cover the symbolic compiler semantics and explicitly state numerical assumptions; it cannot prove floating-point behavior without the correspondence check.

Freeze the experiment before running: multiple generated transition tables separate from development examples; sequences at several lengths, early depth and terminal excess depth; independent classical reference traces rather than shared compiler logic; invalid input and deliberate program/tensor mutations; compare complete accepted trace and terminal state, not just final answer. Measure compilation time, packed and dense bytes, full recurrent forward time, CPU, RSS, and classical baseline. Repeat deterministically. The criterion is exactness under the declared contract, not speedup on a task ordinary code already solves. If the neural path is slower, record it and investigate a useful hybrid or encoding advantage before optimizing kernels. Do not pay for teacher or training workloads merely to force a positive result.

## Literature agenda

Prioritize primary research on analytical transformer construction (including RASP/Tracr-style compilation), learned program induction, finite-state and algorithmic extrapolation, sparse tensor edit languages, loop-specific distillation, shared-state and multi-stream recurrent architectures, depth allocation and state/cache reuse. Read negative results and compare to usual compiled algorithms. Use alphaXiv discovery, primary papers and pinned open code. Distinguish proof of representability, independent reproduction, training/teacher cost, useful workload benefit and broad language capability. No hardware power measurement or paid compute.

## Competitive update (Dec 29)

[Six primary reviews](research-scans/2026-12-29-0030.md) identify a new MIT implementation of deterministic weight compilation with broader Python support and a separate verification API. Use it as a competitive/cross-check baseline after review, rather than reproduce its whole feature surface. ALTA and the private-game study distinguish representability from identifiability and challenge the runtime economics of known-rule neural modules. Our next work is acquiring useful programs from incomplete observations, typed revision and independent verification, and hybrid learning with protected exact transitions.

## Related learned recurrent graph reasoning

[Weave-8B](weave-relational-model.md) recycles its learned pair representation through upper transformer layers in deep mode. It is not weight-space programming, but suggests a useful bridge: use a typed recurrent program to constrain or check a learned relation graph, and compare one-pass, two-pass, and exact graph-solver outcomes. Do not replace the hidden-state identification workstream or assume a dense neural graph is cheaper than an ordinary solver.

## Learning between sessions

[Learner-1](learner-1-dreaming.md) motivates a specialist for external memory maintenance rather than generic in-session notes. For stages C/E, test whether separately validated procedural deltas can become recurrent programs or ordinary skills, with rule-family adequacy checks and invalidation on new evidence. No evidence that Learner-1 itself implements weight programming. Keep the present family-adequacy experiments first.

## Offline capability discovery

[Auto-evolved computational kits](auto-evolved-computational-kits.md) motivate evolving small reusable program portfolios against fixed independent objectives, then qualifying and routing them for new tasks. Start with the family-adequacy problem exposed by X459; compare portfolio-only and classical search alongside model-assisted selection and optional weight compilation. This is an experiment proposal, not a new measured result.

## Operational self-model and dispatch

[Callosum Arbor](callosum-arbor-review.md) suggests a distinct operational world model for resource state, dependency and cost-aware dispatch. In later stages C–E, profile actual costs, decompose typed work, estimate full-plan costs, assign only qualified specialists, and adapt from measured outcomes. Include fixed/simple policies, waiting, stale profiles, startup, cache residency and all verification costs. Preserve external truth and authority checks. This is a proposed follow-on, not a change to the current conformance experiment.

## Identification, interfaces and alternate compilation targets

[Seven more primary reviews](research-scans/2026-12-29-0230.md) connect sparse associative-memory WSP, interpretability audits, learned waiting-state consistency, L* extraction, active temporal specifications, constrained conformal program learning and C-RASP verification. A good compiler can target a lookup table or ordinary code when cheaper; a neural module must earn its place. For C, separate observer uncertainty from recurrent state drift and measure wait/write/hold failure modes. Ranking hints never establish authorization or justify eliminating hypotheses. Move from full family enumeration to observation-table learning only with explicit equivalence assumptions and counterexample tests.

## Learned recurrence and specialist interfaces (Dec 30)

[04:00 primary reviews](research-scans/2026-12-30-0400.md) identify a new bridge between stages C and E: early reusable circuits, state readability, and learned specialist composition. In the circuit-reuse study, variable-pass training helps but extrapolation differs across seeds; in Watermelon, native latent returns fail when the sender must retrieve parametric rather than contextual knowledge. Test fixed/variable passes and explicit or learned handoffs with four independent specialist swaps, free-generation exact outputs, no-message controls, and full CPU costs. Compare exact ordinary code, not only other learned models. ReDAPT and LeapStep suggest separate circuit adaptation from distillation or inference acceleration. No native model transfer established by these source reviews.

[X519](../runs/X519-dev-001/README.md) narrow learned interface qualification: linear aligned relay exactly composes, nonlinear chart relay fails even when standalone accuracy is 98.44%; typed reset to decoded state improves nonlinear exact trajectories from 712 to 1,441/1,536. Exact integer operations win all quality/cost gates against learned execution. Prefer explicit typed intermediate state in integrated worker, not unchecked latent handoff.

## Affine interface migration (X565)

[Two actual fitted Dory heads](../runs/X565-dev-001/README.md) preserve
all 2,176 reference choices under four synthetic reversible coordinate
revisions when the known affine map is composed into their weights.
The fused head path removes a repeated gather/scale/shift, saving 28–30%
CPU in this narrow workload including compilation. An unadapted head
disagrees 455 times. This is a simple exact algebraic rewrite, not learned
adaptation or evidence for editing deeper blocks. Retain the pinned
original head, manifest and authorization; require independently supplied
mapping and scope, not an inferred semantic correspondence. If any
dimension changes meaning or a nonlinearity intervenes, route through
an explicit adapter or hold. W1 specialist registration can reuse this
contract only after a real feature-version migration and full worker
cost comparison.

## New primary evidence (Dec 31)

[Systematic WSP, EchoQuant and Dory2.0 reviews](research-scans/2026-12-31-0400.md) strengthen the distinction between exact compiled computation and learned predictive behavior. General weight-only transfer remains weak; depth distillation is real training, not direct weight synthesis. Do not combine distinct cache and kernel gains as if jointly measured. Prefer real source-bound specialist deployment and independently qualified model interfaces before additional numerical microbenchmarks.


## Agnes 3.1 Flash: physical reuse versus checkpoint-level recurrence (January 1, 2027)

[Publisher release](https://huggingface.co/Agnes-AI/Agnes-3.1-Flash), pinned revision `1dee682a8f3fd044fe6fc58c4306cb39124db1e5`. Inspected the Apache-2.0 license, model card, config, custom decoder/configuration code, file tree and weight index without executing them. This is an unusually relevant combination: 48 text layers, 36 Gated DeltaNet and 12 indexed sparse attention, 8-of-256 routed experts plus a shared expert, 4-stream hyper-connections, bigram/trigram PLE at layer 2, one multi-token prediction layer, and publisher-described damped three-pass 4-layer recurrence (layers 16–27). Configured context limit 1,048,576; indexer selects 2,048 positions, not a demonstration that the whole cache is constant-size. The n-gram implementation gives 16 heads across two orders, ~10M rows each and width 128, roughly 20.48B table entries, not a 10M-row total table.

HF metadata gives 63,622,313,200 BF16 parameters and 35 int64 values; index payload 127,244,626,680 bytes, 37 shard files sum 127,244,851,888 bytes. The publisher reports ~42B language parameters, 4.4B active/token, ~41GB host table, ~84GB accelerator weights before runtime cache and ~130GB storage. Active compute is not resident memory. The reference constructor creates distinct decoder objects and the index lists separate tensor names for layers 16, 20 and 24; the forward path visits all layers with layer-indexed caches. The card asserts shared weights and 1/3 damping at checkpoint level; equality/scaling of actual tensors and physical deduplication are **not** established by the index. No weights downloaded, no custom code run. Treat the recurrence as a checkpoint-level claim until a tensor-level audit confirms it; do not count a memory or speed win from parameter reuse alone.

Publisher reports 73.45 DeepSWE 1.1, 23.80 HLE-Diamond, 85.86 GPQA-Diamond and 28.90 tau3-Banking. It uses own xhigh thinking harness versus external comparators with different prompts and budgets; no raw traces, independent parity or energy measurements. AA-Omniscience net is negative (-4.33). These do not establish generally superior reasoning or deployment suitability.

**Experiment direction:** on a tiny text-only decoder, compare (a) fully distinct blocks, (b) equal copied blocks with per-pass state, (c) true tensor sharing with per-pass state, (d) damped passes and (e) shared-state recurrence as an explicitly approximate alternative. Match inputs, effective depth, dtype and accepted task quality, check every exit and cached continuation against full replay, count unique resident bytes, cache bytes and startup/CPU cost; then separately ablate hashed PLE versus direct dictionary/external memory and DeltaNet/indexed attention. Keep exact ordinary code for symbolic specialists. Test one mechanism at a time before adopting the full combination. The 127GB release itself is outside current local compute; future execution requires reviewed custom code and separately authorized sufficient hardware. No model inference or adoption claim.
