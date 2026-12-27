# A compound architecture worth testing next

The current evidence supports a **proposed division of labor**, not a winning general intelligence architecture. Small neural models are useful proposal engines when their capability is measured; exact state, constraints and source checks should control irreversible effects. Trainable representations can compress stable knowledge but cannot provide lossless editable memory. A system should spend more computation only when uncertainty, a difficult search or the consequences of being wrong justify it.

This is an integration hypothesis (SYS-D), building on SYS-A/B/C in the architecture ledger. The goal is a text-first system that can do a useful job over weeks, keep a truthful record of what it learned, recover from interruption, and improve its own procedures. Its neural backbones, memory technologies and controller may all be different architectures.

## Interfaces and responsibility

| Component | Contract | Evidence and limits |
|---|---|---|
| Event/source ledger | Append observations; source ID, effective and observation time, revision, authority, content digest; distinguish unavailable, contradicted, retracted and unverified | X07–X15 and X64–X66 show exact/revision-aware state can remove errors in bounded tests; retention is not recall or factual truth |
| World state and prediction | Reconstruct current typed entities, relations, preconditions, effect equivalence; carry uncertainty and source scope separately | X101–X102 show active diagnostics on supplied candidate rules, but misspecified rule-family recovery remains an open problem |
| Retrieval & association | Return candidate source spans with provenance, plus ranked alternatives; never claim retrieval completeness without a certified search boundary | X99 hybrid retrieval helps on a relevance-conditioned slice; X140/X141 hierarchy fails to beat simpler sparse/flat methods; X159 source binding transfers poorly |
| Proposal engines | Typed candidate intent, argument, rule or plan, not permission; specialist, compact language model, latent loop, exact search or other generator selectable by measured domain capability | X53/X61 support narrow specialists; X136–X154 tiny-model routing and slot tests warn against treating top-k retrieval as authorized action |
| Evidence controller | Choose read, ask, hold, deny, clarify or propose act; compare effect-equivalent possible worlds under budget and current source contract | X157 exact planning succeeds with supplied observation tables; X159 shows that text-to-typed evidence is still a bottleneck, not solved by this controller |
| Verifier and execution boundary | Revalidate source revision, goal, policy and effect immediately before release; durable idempotency key and postcondition receipt | X14/X15 and X27–X30 demonstrate stale/duplicate effect rejection in finite simulators; unknown effects require reconciliation, not blind retries |
| Learning and skill store | Retain failed cases and successful verified skills; propose edits to world rules or procedures, test in separate held-out cases before promotion | X93/X95 warn that distillation/transfer may lose to straightforward direct learning or replanning; X102 shows value of targeted diagnostics in a known rule family |
| Resource authority | Reserve budget, meter compute/read/verification, stop at explicit quality/scope limits, account for failed work | X56–X60 demonstrate transactional budgets in typed workloads. Watts and actual cost per accepted real task remain unmeasured |

The [StateGraph review](stategraph-review.md) supports a separate dependency-discovery interface: infer tentative scope-aware support links from text only when declared execution provenance is unavailable; exact propagation requires validated links. The source reports candidate recall 62.5%, edge F1 61.7%, and does not report action-decision outcomes. Keep unknown links and correlated verification errors outside the authority boundary.

Neural memory is a separate path: trainable static lookups and learned recurrent state may help a proposal engine. X156/X158 show promising shared-table and collision-aware allocation in tiny byte models, but actual peak process memory did not decline. X143's KV payload reduction likewise failed to reduce process RSS. Do not treat these component findings as proof of an economical whole system. Dynamic private or recently changed facts remain in the source ledger/retrieval layer rather than being frozen into table weights. Keep raw archival retention distinct from compact summaries and inference caching.

## Concrete control loop

1. **Interpret:** emit typed candidate goals and referents; retain the original request, alternative interpretations and confidence. A cheap deterministic parser is the default for a supported grammar; a model proposes when the grammar fails.
2. **Acquire:** determine what each possible intended effect requires. Recover allowed evidence first when useful; avoid asking questions whose answer cannot change the action. Ask specifically or hold when the state cannot be resolved.
3. **Plan:** search over reversible or explicitly permitted candidate actions and verify constraints in the current world model. Make assumptions explicit. Budget expensive specialists, repeated inference and search using accepted-outcome measurements.
4. **Commit:** bind intent, evidence, goal version, policy and effect; independently check before any mutation. Distinguish terminal denial, blocked action, no reply and successful effect. Reconcile ambiguous receipts.
5. **Observe and learn:** compare predicted vs observed state; store falsified assumptions and propose a rule/skill correction. Promote only after independent tests on new cases; keep prior versions and allow rollback.
6. **Resume:** persist typed task progress, evidence dependencies and approvals so another worker can continue without replaying the conversation. Reschedule only tasks whose preconditions or evidence changed.

## Build a single milestone, not a collection of disconnected demos

**Research operations proving ground.** The lab already has versioned experiment protocols, evidence, run receipts, derived findings and a frontier. Use those real records as a read-only world. Tasks: inspect a measurement claim, locate the controlling run and scope, compare a matched baseline, disallow unsupported claims, and produce a reproducible correction or ask for the missing source. Begin with typed tasks and a narrow, independently verified JSON/text rendering contract. Then add text-extraction as a separate, frozen boundary. No automated edits or external execution from randomized tests.

| Stage | Required evidence before advancing |
|---|---|
| A. Typed evidence operations | Correct result and source revision on a frozen census of real lab records and deliberate malformed claims; low query work and zero stale publication after replayed source updates |
| B. Source-text bridge | Held-out natural paraphrases from new task families; report source/value correctness and explicit useful coverage, not merely abstention; compare lexical, semantic and typed adapters; exact gate still authoritative |
| C. Persistent task loop | Multi-session task board, partial completion, conflicting new sources, no user reply, interrupted work; independent replay checks actual valid outcomes, not final text |
| D. Adaptive composition | Freeze routing and procedure-learning rules, evaluate new task families under equal total budget; promote only changes that actually improve verified outcome/cost, including failed attempts |
| E. Independent stress test | Separate evaluator and new corpus/tasks, source revisions and failures not shown during construction; record why any baseline beats the compound system |

The first stage can use Python/SQLite and the repository's existing JSONL, not a new agent framework or expensive model. An explicit measurement/claim contract is a practical bridge between perfect retention and critical checking: preserve the actual measurement and dependency boundary, reject comparisons that mix accuracy with coverage or parameter bytes with resident RAM, and never turn a negative result into an unsupported general conclusion. Only after the typed layer is dependable should text prompts and multiple groups of agents coordinate over it.

## Evidence that would change this design

- A verified learned model that consistently binds source values or plans better than the typed baseline at comparable correctness and total cost would justify a wider model role.
- A shared neural memory that retains current, retracted, contradictory and provenance-labeled values with auditable exactness could take over part of the external memory role; current lookup studies establish neither that nor unbounded retention.
- A robust learned controller with calibrated uncertainty, fewer interruptions and valid effects under source misspecification could outperform finite exact planning at realistic scale.
- A new independent workload on which the full composition fails is more informative than another synthetic success. Log the failure and revise the weakest stage.

## First integrated evidence operations

The research proving ground now has reusable components, not merely proposed ones:

- [X162](../runs/X162-dev-001/README.md) binds a numeric expression to exact source IDs, digests, units and comparison scope. It accepted 64 valid expressions and rejected 376 hard negatives; pure arithmetic accepted 240 invalid expressions.
- [X163](../runs/X163-dev-001/README.md) resolves restricted textual intents and quoted aliases before compilation. The strict adapter answered all 64 resolvable controlled questions and held all 80 ambiguous, unknown, incompatible or unsupported questions. A greedy interpretation baseline produced 48 bad numeric answers despite using the same checked compiler.
- [X164](../runs/X164-dev-001/README.md) adds a durable SQLite response cache that depends on every current match, including empty reference sets. The dependency-aware board matched 864/864 current simulated outcomes; point-only cache returned 27 incorrect numbers and 70 stale receipts. It withheld 110 delayed results and reduced grammar evaluations by 70.6%. Timing is only a local replay, and this is a read-only operation, not an atomic authorization path.

Stage A has a concrete implementation; Stage B is partially implemented only for the controlled grammar. Do not widen it by letting a model fabricate an executable expression. Treat model-generated source/intent hypotheses as candidates, require user clarification or independent evidence for unresolved ambiguity, and test genuinely new phrasings. A source update between reading and release still needs a single consistent snapshot or a revalidation transaction when used for durable publication.

- [X167](../runs/X167-dev-001/README.md) adds atomic source-and-goal publication and [X168](../runs/X168-dev-001/README.md) exercises actual separate proposer/reviewer processes with retries and crash recovery. All 576 final outcomes across runs match, but parallelism shows no reliable speedup.
- [X169](../runs/X169-heldout-001/README.md) extends intent proposals to expert-authored FinQA. Cheap word classification offers useful selective confidence but misses the unknown-intent rejection gate. [X170](../runs/X170-heldout-001/README.md) shows arithmetic and evidence membership reject all absent-value mutations yet accept 98.23% of wrong-reference in-source mutations. Semantic row/column/role binding, not just retrieval or arithmetic, remains the key bottleneck.
- [Semantic evidence and targeted repair](semantic-evidence-and-targeted-repair.md) reviews three primary papers on independent verification, bounded repair and selective retrieval. The next stage requires separate evidence completeness and binding metrics with no gold hint at inference. 

This remains candidate architecture research. No system has reached general intelligence, perfect recall, autonomy over real-world effects or the 20-watt target.

### Neural proposal execution profiles

A checkpoint hash does not fully identify a neural computation. For a reproducible proposal receipt, retain model/export/adapter and tokenizer digests, prompt/context and effective token digest, truncation/padding policy, precision/calibration, runtime/backend and relevant kernel versions, sampling algorithm and seed when applicable, and a versioned serving profile. For diagnostics, retain batch shape and non-sensitive geometry digests in an access-scoped log; do not expose other clients' inputs or identifiers in a requester's receipt. If a profile is peer-sensitive, isolation by request or verified batch-invariant computation is needed before treating results as comparable. Repeating the same exact batch proves only repeatability at that geometry, not invariance across workloads.

[X198](../runs/X198-heldout-001/README.md), [X202](../runs/X202-heldout-001/README.md), and [X204](../runs/X204-heldout-001/README.md) support this boundary for a specific small NLI deployment. They do not establish a new mechanism or universal FP32 invariance. The [Thinking Machines Lab 2025 report](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/) separately discusses shape-dependent floating-point reduction ordering in GPU kernels. Distinguish that issue from data-dependent shared activation calibration: both affect replay, but fixing one is not proof of fixing the other. A proposal receipt preserves what ran and what it returned; exact independent checks still decide whether the proposal may be accepted. Cache validity must include profile and source/goal/policy revisions, not just prompt/model IDs.


### Clarification lifecycle and applicability

[X249–X254](observations-interpretations-commitments.md) separate identifying ambiguity, using a reply, binding source, and checking that the candidate operation is appropriate. Introduce a durable pending-question ID tied to task/goal revision, explicit alternatives, missing role or permission, candidate operation type, and the user response evidence. A reply only fills the declared role; it does not silently approve a different action. Retain unfilled roles, scope conflicts, source revision and verification independently. Reuse the typed execution/receipt boundary only after the requested operation is explicit. The X254 confidence gate falls from92.31% supported calibration to75% on reused validation and holds44/53 correct candidates; do not authorize on model scores. Next independent workloads: [DelegationCheck, ClarifySDK, TandemBench](clarification-delegation-and-team-verification.md).

### Query uncertainty and why a belief is still valid (Dec 26)

Do not conflate a partially unknown world with an unknown requested
outcome. [X286](../runs/X286-dev-001/README.md) found 16 supplied typed
cases where many hidden states agreed on the requested quantity. Exact
query partitioning chose all 64 reference decisions, compared with
29/64 for state-count and 53/64 for variable-diversity heuristics. Both
actual small models failed their both-order gate even with extreme-value
witnesses; the witness identifies query insufficiency, not which question
best resolves it. [X287](../runs/X287-dev-001/README.md) preserves the
complete requested-value and clarification partitions through state
merging, avoiding 94.5% of attempted transitions and saving 17.4× CPU on
24 supplied finite problems, with more live records; dense systems
benefit much less. Pick the solver by measured resource frontier.

The language front end remains the bottleneck: [X285](../runs/X285-heldout-001/README.md)
shows a short-text sufficiency classifier losing transfer, and
[X289](../runs/X289-heldout-001/README.md) finds that adding dialogue
context and paired contrastive examples fails to make completeness
classification safe across source domains. Neither confidence nor the
absence of a warning authorizes an action. A proposed contract is:

1. Extract a source-bound observation or one candidate mutation; carry
   explicit unknown, alternative and contradiction rather than guessing.
2. Check semantic key binding, evidence span, value type and authority;
   leave unresolved candidates proposed, not current truth.
3. Maintain immutable observation identities and declared justification
   edges. Distinguish a new equal value from a reactivated observation
   unless the domain explicitly defines value equivalence.
4. Query only the necessary outcome or authorized effect; evaluate all
   feasible variants or use a certified exact projection. If outcomes
   diverge, choose the smallest question or observation reducing future
   uncertainty.
5. Revalidate goal, source and effect before release; log the verification
   result and propagate changes only to dependent conclusions.

The [justification-ledger review](justification-ledger-review.md) offers
external support for the neural/exact separation, but also an important
negative result: the authors' near-frontier comparison depends on a
literal copy rule that generates their labels, and LLM-inferred edges
perform substantially worse. Test version-specific support and
incremental relabeling independently (X290), then test one-slot mutation
routing on inspectable source spans (X291). Inkling passed 13/16 both-order with known source span and gold-included candidates. X292 removes the gold span and proposes 288/351 exact supported mutations using cheap factorized search, but no confidence threshold qualifies on calibration. X293 tests a fresh 16-case sample without oracle span or injected gold. Inkling prior-state agreement released 3/8 supported changes correctly (vs 4/8 without state) and reduced wrong releases from 1 to 0, but held 13/16 due to order disagreement; Dory held all 16 in both arms. Both gates failed. Do not treat the known-span X291 pass as reliable real mutation admission. Treat all proposals as unverified; add distinct mutation-necessity and semantic authority checks. These remain bounded proving
grounds, not an end-to-end language agent or 20-watt result.

### A source-only tool proposal is not an executable decision (Dec 26)

Recent small-model results narrow the missing part of the control loop.
[X310](../runs/X310-dev-001/README.md) and
[X311](../runs/X311-heldout-001/README.md) show that an actual compressed
4B model can manufacture typed arguments from raw requests: mixed top-8
coverage increases from 5 to 20/24 on BFCL single-tool development and
from 7 to 20/23 on a fresh multiple-tool split. Reference answers were
not injected into the prompt or proposal pool. Those are real model
forwards but candidate recall, **not** verified effects.

The independent Glaive transfer was less straightforward.
[X312](../runs/X312-heldout-001/README.md) could not parse twelve legacy
reference call envelopes. [X313](../runs/X313-retrospective-001/README.md)
repair recovered eleven, and the exact same outputs match ten. Yet
eleven of twelve reference no-call turns had valid model proposals.
[X314](../runs/X314-heldout-001/README.md) tested a new 24-case sample:
the direct prompt proposed calls on 13/14 reference no-call turns; a
literal support filter reduced that to 2/14 while keeping 6/8 correct
calls. The evidence prompt alone returned 8/8 correct but still
proposed calls on 11/14 no-call rows. Together the prompt and filter
kept 7/8 and reduced no-call proposals to 3/14, meeting all registered
gates. These synthetic annotations are not permission decisions;
two references remain unscorable. [X316](bfcl-abstention-transfer-protocol.md)
freezes transfer to purpose-labelled BFCL irrelevant-tool cases.

The next architecture boundary should preserve these separate outputs:

| Output | What it establishes | What it cannot establish |
|---|---|---|
| Tool candidates | Candidate operations available under a typed catalog | User intent or relevance |
| Argument candidates | Model or exact extractor proposes typed values | Every field has the correct semantic role |
| Evidence checks | Source spans or derivations support proposed values | Scope, intent, or permission |
| Applicability decision | Operation fits the user's goal; missing roles or ambiguity explicitly identified | Current authorization or effect |
| Execution certificate | Verified goal, source, policy, and effect at commit time | Whether an external service actually completed the effect |
| Receipt and observation | Observed result and state change, or specific unknown outcome | A new unapproved operation |

Keep candidate ranking and proposal production cheap. Perform literal
or exact checks before a more expensive semantic verifier, but retain
counterexamples: evidence can occur under the wrong field role
([X305](../runs/X305-heldout-001/README.md)), and an otherwise correct
call can be withheld because a conversion or inference has no literal
representation. A verifier must be capable of validating an explicit
derivation over source evidence rather than treating string overlap as
a universal rule. The operational controller owns clarification and
authority; a model merely producing valid JSON cannot become the
controller. Use cost per accepted correct outcome, including held,
wrong and invalid cases, to select the proposal engine and decide
whether further inference is worthwhile. Test each interface on fresh
text and independently checked end-to-end histories before combining
it with a real execution boundary.

## Integration checkpoint: read-to-publication, December 26

The latest source-trace work supports one narrow but useful end-to-end contract. Retain an evidence receipt and its exact immutable dependency projection; separately bind the current resolved actor, the requested object, and the applicable authority. Then publish atomically, and re-evaluate the **current** badge at view time. Historical correctness is not current correctness, and neither implies authority to disclose.

| Contract | Measured support | Remaining gap |
|---|---|---|
| Replay and retain source state | [X319](../runs/X319-dev-001/README.md): 223 matched mock filesystem transitions; 63/63 later reads with retained state vs 18/63 cold | Earlier tool actions supplied by source oracle, not chosen autonomously |
| Propose a typed read | [X322](../runs/X322-heldout-001/README.md): cue ranker 9/18 top-one, 15/18 top-eight; [X323](../runs/X323-dev-001/README.md): actual Dory/Inkling selective rankings 5/18 each, both fail adoption | Better generation, calibrated abstention, order-robust decisions |
| Validate freshness by dependency | [X324](../runs/X324-dev-001/README.md): 304 safe releases vs 134 full-state gating; [X325](../runs/X325-dev-001/README.md): 71 current, 50 historical, no wrong current labels | Scope discovery without oracle declarations, non-local effects |
| Commit and resume publication | [X326](../runs/X326-dev-001/README.md): 242 forced process exits across two campaigns, no duplicate rows; live badges repaired stale labels | Real service transactions, multiple simultaneous writers, access revocation during publication |
| Revalidate disclosure authority | [X327](../runs/X327-heldout-001/README.md): independent retail relational fixture, 298 allowed/773 denied correctly, 745 cached-scope false releases | Real authentication, session changes, ambiguous natural-language identity and scope |

**Next joint test:** an actor-scoped shared board on the public synthetic retail fixture. Separate (1) requester identity candidates and current actor scope, (2) read proposal and source-verified result, (3) pending publication and its scoped authority, (4) committed receipt and live visibility. Exercise changed actor, changed ownership, missing authority, irrelevant state revision, duplicate attempts and process interruption. A receipt may survive a scope change while its data is no longer visible to the new actor; do not confuse hiding the content with deleting historical evidence. Compare cached grant, full-state invalidation, and current narrowly scoped verification; report safe visibility, unnecessary holds, exact recovery, and total resource cost. Use digest-only public artifacts. After a frozen deterministic baseline, evaluate actual Dory/Inkling on sanitized text requests, with and without explicit scope context, using a separate evaluation split; models may propose clarification or a read, never grant access. This is a planned experiment, not evidence that a production multi-agent board is secure.

See [three recent controlled-agent mechanisms](controlled-compound-agents-literature.md) for primary-source ATLAS-Scope non-amplifying authority, ITR selective observation access, and CLEAR specification-centered repair. Their composition is still a research hypothesis.

## Integration checkpoint: typed observations, independently grounded decisions, and learning

[X328](../runs/X328-dev-001/README.md) completed the actor-scoped board milestone above: 4,896 view checks retained exact live scope and 2,448 actual forced exits recovered history, but all transactions were local mocks. [X330](../runs/X330-dev-001/README.md) showed that retaining complete alternative support proofs avoids false releases after dependency changes on 41,472 supplied symbolic cases; precise dependency semantics were provided. The source interpretation boundary is still the bottleneck. Do not route a model's own prior output into a trusted source field.

[X334](../runs/X334-dev-001/README.md) and [X336](../runs/X336-dev-001/README.md) supply a particularly useful negative transfer. Inkling's restricted joint decisions improved from 2/8 to 8/8 using separate facts and exact composition on structured mock filesystem text; exact parsing solved all eight without model inference. On natural BoolQ passages, Inkling stayed at 2/8, while Dory improved from 1/8 to 5/8 but read only 13/16 facts correctly. Exact composition prevents one class of decision error; it cannot compensate for a faulty reader. No general decision authority follows from these scores.

For future integrated evaluation, keep these contracts explicit:

1. A **source read** returns candidate facts, source digest and scope; the decision does not convert an unsupported model answer into observation.
2. A **decision proposal** uses the independently supported facts, and records ambiguity or abstention. It can share source encoding only when exact retained state and scope match. See [isolated-decisions review](isolated-decisions-and-calibration.md); even a small dedicated typed decision encoder has mixed natural-text accuracy and calibrated coverage.
3. An **effect certificate** binds exact authorized scope and every complete support proof. Confidence is a routing signal, never an authority bit.
4. A **learning proposal** is a separate scoped hypothesis about how to select or change a procedure. It must compete with reset and cheap global screening. [X335](../runs/X335-dev-001/README.md) found that reusing past candidate families saved work but failed under shifts; [X337](../runs/X337-dev-001/README.md) screened all candidates cheaply before full fits, solved all 64 synthetic structural shifts and allowed 254 independently witnessed correct releases with zero false releases. Supplied feature grammar made this tractable; tasks outside the grammar remained unsolved. [X339](../runs/X339-dev-001/README.md) transferred to real text with matched accuracy but increased CPU despite fewer row operations. [X341](../runs/X341-dev-001/README.md) shared identical feature-family matrices, preserved every matched selection and held prediction, and cut screening CPU by about 30%; shared screening remained about 33% slower than a simpler shared-reset search.
5. A **release witness** is new information acquired outside search and calibration. Store its source, cost, effective time and known scope. Never reuse the hidden audit labels to choose the candidate or to update the next prior.

The lower-risk integration milestone is a **source-bound classifier/decision registry**, not arbitrary self-rewriting neural weights. Represent a candidate pipeline, its frozen data and runtime, applicable task family, measured cost and uncertainty, and independent review history as typed records. Route out-of-family input to clarification or search instead of carrying over a confident answer. Under simulated source/domain changes, compare (a) static smallest adequate procedure, (b) guarded prior reuse, (c) global cheap screening, and (d) scoped witnessed release. Use exactly the same source records and keep correctness, acceptance, cost, source freshness and authority as five distinct outputs. Only if independent real text transfer and release quality support the mechanism should it be inserted into the long-running research workbench. Retain X01 power deferral.

### Confidence and scope are not authorization (Dec 27)

[X340](../runs/X340-dev-001/README.md) kept both language models frozen: Inkling Brier .253→.201, Dory .162→.165, neither found an eligible release threshold in 24 calibration examples. Better probabilities cannot replace correct proposals. [X343](../runs/X343-dev-001/README.md) uses a separate fit/certification/held split for a cheap real-text classifier: empirical nominal 10%-OOS thresholds violated 10% held risk at a 50%-OOS mix (raw 11.8%, calibrated 22.4%); independently bounded nominal thresholds had lower held observed risk (4.7%, 5.7%) but neither met the preregistered robust certificate. Scoped release must therefore retain its mixture assumption, evidence version and uncertainty; shift can invalidate certification, and abstention is not successful task completion. No production guarantee from fixed public benchmark strata.

### Separate extraction from deciding to answer

[Three primary paper reviews](answerability-extraction-and-evidence-boundaries.md) support measuring source answerability, conditional extraction and observed correctness separately. A proposal must retain exact source offsets and revision, but matching an existing span is not proof of its relevance. Compare policies at matched coverage, charge all model calls and invalid outputs, retain separate calibration, and test an evidence-level sequence (missing, partial, sufficient, redundant) without leaking gold support to the proposer. X344 tests answerability interfaces; X345 freezes an article-disjoint compact span specialist. Neither method authorizes arbitrary facts or actions.
