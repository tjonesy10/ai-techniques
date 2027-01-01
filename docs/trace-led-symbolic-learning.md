# Trace-led symbolic learning: research gate and experiment sequence

Question: can the persistent worker discover a small, reusable program from its own errors, instead of relying on hand-authored rules or repeatedly invoking a language model? This extends X479 (example-based text transformation), X531 (compiled candidate bank) and X606 (frozen causal interpretation). None established that the worker itself learns a useful rule from real operational experience.

## Ten separate discovery angles, January 1, 2027

Ten targeted web queries, grouped into three retrieval requests, followed by opening original paper/author pages; the older sources are foundational, not the current-paper scan. The result is a bounded methodology review. Several sources were read at abstract or excerpt level only; do not treat this as ten replicated or exhaustive full-paper reviews. Separate the 02:00 alphaXiv scan for primary multi-page evidence: [three primary papers](research-scans/2027-01-01-0200.md).

| Angle | Primary source and observation | Implication |
|---|---|---|
| Dynamic invariants | [Daikon author documentation](https://plse.cs.washington.edu/daikon/) describes observed invariants, not universal proof | Mine candidate rules but keep claims qualified |
| Reusable abstractions | [DreamCoder](https://arxiv.org/abs/2006.08381) extends a symbolic grammar and learns a search guide | Measure reuse separately from search cost; neural guidance is not necessary to start |
| Active discovery | [Jeppu et al.](https://arxiv.org/abs/2112.05990) use model-checking counterexamples to refine learned abstract state models | A historical event log lacks a complete equivalence oracle; never claim all behavior is captured |
| Exact PBE baseline | [Gulwani et al. survey](https://web.eecs.umich.edu/~weimerw/2022-481F/readings/Gulwani17.pdf) covers grammar-based program synthesis | Constrain implementable rules and count naïve lookup/grammar search as controls |
| Skill reuse | [SkillWeaver](https://arxiv.org/abs/2504.07079) learns reusable web-agent skills | Persist typed procedures and their provenance, not only traces; do not import uncontrolled web actions |
| Repair | [Syntax-guided automated program repair for hyperproperties](https://finkbeiner.groups.cispa.de/_assets/paper.D_1veFow.pdf) uses explicit relational constraints in repair | Keep old successes and revisions in the check set; observed trace agreement is weaker than proof |
| Weight execution | [Looped WSP](https://arxiv.org/abs/2612.41432) and [WSP as Compilation](https://arxiv.org/abs/2612.46094) separate written recurrent computation from ordinary program execution | Compile only a discovered, qualified program; compare exact interpreter and all exit depths |
| Search efficiency | [Conflict-driven synthesis](https://trustml.github.io/docs/pldi18b.pdf), [abstraction refinement](https://www.cs.utexas.edu/~isil/syngar.pdf) | Reuse failures to prune; include search and verification charges |
| Negative evidence | [Padhi et al.](https://link.springer.com/chapter/10.1007/978-3-030-25540-4_17) show expressive grammars can increase spurious candidates and counterexample rounds | Fixed modest DSL, no arbitrary expansion after scoring, same grammar/budget for uniform mining |
| Economic boundary | [Learned symbolic execution search heuristics](https://arxiv.org/abs/1907.09700) and [What Heuristic Learning Leaves Behind](https://arxiv.org/abs/2612.48218v1) distinguish cheap reuse from expensive discovery | Match available label and compute budgets; include repairs, old regressions and amortization |

## Independent synthesis (Sol 6.2 xhigh)

A dedicated Sol 6.2 xhigh worker synthesized the ten evidence packets and independently checked candidate dataset and split references. Core decision: separate discovery, qualification and execution. The candidate is a **read-only next-event process monitor** learned from failures, not another hand-written finite state machine. [BPI Challenge 2019](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/) is a real purchase-to-pay event log; a prediction is neither authority to act nor a compliance determination (the log omits approval workflows). The source is public development, not secret test data. Processing rights need explicit metadata confirmation before acquisition. No upstream code is needed.

The source offers a 17 MB gzip and a 38 MB CSV zip; original DOI [10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) and [TU/e catalog](https://research.tue.nl/p/en/datasets/bpi-challenge-2019). The organizer identifies 76,349 purchase documents, 251,734 purchase items, 1,595,923 events and 42 activity categories. These are publisher counts, not independently measured. [Weytjens and De Weerdt](https://arxiv.org/abs/2107.01905) explain why standard case-start splits can leak future observations and distort representation.

### Sequence

1. X607: source and metadata admission only. No rows opened or prediction fit. Verify release rights, archive identity, bytes/digest and safe acquisition plan. If actual release cannot be qualified, hold; no unofficial substitute.
2. Pre-register and implement metadata-only whole-document groups, chronologically distinct fitting, repair and scoring windows with no PO overlap. Do not use future-labeled training prefixes; unknown next events and unresolved ties held; EOF is not completion. Retain only minimal typed observations in local ephemeral storage and publish aggregate counts, hashes and code, not source records.
3. Freeze mode, suffix backoff, typed-state frequency and capped shallow tree baselines. Mine guarded residual rules from baseline misses vs uniform sampling, with the same DSL, search and labeled examples budget. Independently replay frozen prediction outputs. Proposed adoption: +2 pp over strongest equal-coverage baseline, paired PO-bootstrap lower confidence bound >0, and at most 1.25x total inference CPU per correct prediction. Report total discovery, verification and amortization separately. This is a proposal, not a frozen scoring protocol; exact cuts and budgets must be frozen before source outcomes.
4. If error-targeting does not beat uniform mining, do not adopt. If the symbolic learner passes, compile the learned program into a recurrent specialist; measure exact transition/terminal parity, precision/length/depth, mutation rejection, construction cost and end-to-end CPU vs interpreter. A semantic failure or unfavorable economics is a valid negative result.

The hypothesis is that old observed failures expose diagnostic structure reusable on unseen documents, not that symbolic methods universally outperform gradient learning. The matched baseline must be strong enough to falsify the claim. No model calls, data download, scoring or empirical result in this synthesis.
