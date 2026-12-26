# Evidence-led text memory and persistent work: candidate architecture

This is an implementation direction informed by the local experiments, not a claim that all parts work end-to-end or that the system runs at 20 W. Design the simplest working substrate first. Treat additional architectures as interchangeable, measured components.

See [hierarchical memory](hierarchical-memory.md) (Q18) for external paging, episodic, semantic tree/graph, procedural, and neural multi-timescale subsystems as replaceable mechanisms.

## One unit of useful work

A durable task may ingest a statement, identify what entity/event it refers to, decide what changed, derive an answer or plan, and act only if the cited facts and authorization are still current. A fact can be retained losslessly yet be hard to retrieve, incorrectly interpreted or stale. A model can read something correctly but still apply it to the wrong entity.

| Boundary | Owns | Required result |
|---|---|---|
| Observations | Exact append-only event archive | Original content hash, source, capture/effective time, stable event ID, supersession |
| Identity | Catalog and candidate retrieval | Ranked reference IDs, unresolved/ambiguous status, reviewed or authoritative binding |
| Interpretation | Small extractive/typed specialist or general model | Candidate typed assertions, precise evidence offsets, uncertainty |
| World state | Versioned symbolic/relational state | Current value and revision, explicit contradictions and invalidation dependencies |
| Decision | Rules, planner, decision model or larger model | Proposed action with preconditions, bound input version and expected consequence |
| Authority | Independent validator and scoped transaction | Accept/reject/review, replayable receipt, exactly-once observable effect where supported |
| Resource manager | Budget and durable scheduler | Reserved compute/review capacity, retry settlement, task checkpoint |
| Learning | Separate evidence and promotion loop | Measured candidate improvement on held-out work; rollbackable releases |

Neural representations are proposals, not the authoritative store. They may help find aliases, interpret text or compress predictable context. A cache/fast weight must not overwrite an exact fact or become its only copy. Even a perfect restoration of a learned matrix doesn't establish accurate recall at insertion.

## Concrete evidence behind the interfaces

- [X117](../runs/X117-dev-001/README.md): authoritative old-value difference preserved 253/256 untouched facts after rollback versus 1/256 coupled delta; exact archive 256/256. Known-vector alias assumptions made nearest lookup easy. This supports a versioned exact archive and a separate learned memory only if it earns value.
- [X115](../runs/X115-heldout-001/README.md): six public conversation histories, matched modeled bytes. Recent context loss 1.415 vs full 1.413, tiny fast-weight hybrid 2.097. Do not pay to adapt weights when plain recent history is sufficient.
- [X116](../runs/X116-dev-001/README.md): isolated frozen output-head objective, 128-row slicing at 1024 rows, lower peak CPU RSS and numerically matched gradient. Slicing is a candidate optimization, not a whole-model power claim.
- [X113](../runs/X113-heldout-001/README.md), [X114](../runs/X114-heldout-001/README.md), [X118](../runs/X118-heldout-001/README.md): retrieval coverage, free generation and extractive QA are separate bottlenecks; the 65M specialist improved strict span extraction but did not meet release gate. Evidence occurrence is not proof of correct meaning or temporal truth.
- [X119](../runs/X119-dev-001/README.md): real confusable product pair matching; embeddings did not beat cheap lexical F1 on disjoint unseen entities. Source split contamination found in two other variants. Treat identity uncertainty and data lineage as first-class.
- [X120](../runs/X120-heldout-001/README.md): on a real 400-entity catalog, combined top-five retrieval recovered 384/400 known queries; choosing high-score queries for 100 simulated reviews recovered 90 vs 77 random, yet no automatic identity gate qualified. Separate shortlist, review and explicit authority.
- [X121](../runs/X121-heldout-001/README.md): 627 wrong literal-ID links across real public XML model definitions, versus 25 correct and zero wrong with artifact-scoped namespace metadata. Recovery needed only three local file lookups when metadata was available; hold and one simulated request per missing artifact otherwise. Prefer recovering exact authority before asking a model or person.
- [X127](../runs/X127-heldout-001/README.md): standalone source-relative semantic accuracy 350/619, related NEI recall 109/158, no calibrated release. Availability guard held every missing/wrong-source control. Distinguish missing artifacts from reviewed insufficiency and unsettled semantic proposals.
- [X126](../runs/X126-heldout-001/README.md): compact semantic NLI improves paired ranking (320/400 vs cheap 277), but standalone labels 398/800 and release gate fails. Quantization faster, slightly worse; fixed-batch repeat exact but one inspected label flip under single-item inference. Neural proposal cannot be authoritative state.
- [X125](../runs/X125-heldout-001/README.md): cheap natural-text verifier failed every gate on actual evidence revision contrasts; 567/1,000 relative comparisons correct, 47 wrong among 423 gated decisions. Do not confuse exact symbolic dependency handling with dependable natural-language interpretation.
- [X124](../runs/X124-heldout-001/README.md): real changing rule documents, 2,077 additions and 1,080 removals. Complete potential dependencies (including absent rules) gave 192,810 exact, 78.52% fewer reevaluations; recording only prior winning proof allowed 16,116 stale answers. An unchanged proof can stop being sufficient.
- [X123](../runs/X123-heldout-001/README.md): real SPDX metadata release history, 23,870/23,870 exact current/historical answers; predicate-aware invalidation 83.71% fewer answer/predicate evaluations; delta projection 83.18% fewer raw bytes. Mostly additive, not semantic understanding.
- [X122](../runs/X122-dev-001/README.md): source-scoped identity and blind edits still produced 200 forbidden effects per available-source cohort on synthetic annotations. Bound source/goal/revision and atomic receipt preserved all valid effects and actual restart drill; correct identity does not authorize stale work.
- [X65](../runs/X65-dev-001/README.md), [X66](../runs/X66-dev-001/README.md): atomic invalidation and semantic revalidation prevented stale releases in typed synthetic state; version check alone discarded valid unchanged answers. Use current dependency checks at release, not a stale success flag.
- [X60](../runs/X60-dev-001/README.md): scheduled verified work under actual bounded search operations and injected process failures. A simple shortest-first policy matched a more complex adaptive policy in several cases. Keep scheduling replaceable and count retries.

- [X128](../runs/X128-dev-001/README.md): reusable local evidence board integrates model proposals, source recovery, scoped review and current publication. 142 vs 116 correct annotation-reviewed publications at 156 reviews, zero wrong by perfect oracle; 622 stale attempts blocked per policy and all 12 process exits recovered. Prior text outcomes, synthetic workflow, not actual human review.

- [X129](../runs/X129-dev-001/README.md): count asynchronous review work at dispatch, not accepted return. Independent dual-review reduced wrong fraction 8.73% to1.20% in synthetic timely noise but retained just42.83% of correct yield at equal budget; correlated dual6.93% vs single8.44%. All stale completions held; agreement is not truth.

- [X130](../runs/X130-heldout-001/README.md): actual published multi-provider review score traces; frozen pair384/600 vs primary374/600, neither full nor selective gain gate met. 80/331 agreed decisions differ from venue outcome. Different goal (continuous human mean) improves, illustrating target-specific validation and transfer risk.

- [X131](../runs/X131-dev-001/README.md): exact original source bytes and complete event envelopes atomically retained; 2,341 attempts replayed from archive alone, exact current/historical effects, all 12 exits. Logical dedup saves24.43% raw bytes but content-address SQLite archive is19.29% larger physically for short records. Separate retention and efficient encoding.

- [X149–X151](../runs/X151-heldout-001/README.md): exact eligibility protects blocked or stale items but not user intent. Candidate filtering can cause an otherwise legal wrong action, and a correct final hold can hide wrong intent. Freeze an explicit intent binding before authority checks.
- [X152](../runs/X152-heldout-001/README.md): external MuddleBench classifier missed calibrated coverage; 111/114 correct asks but only 9/114 correct acts. Target-only is a necessary shortcut baseline. Treat first-decision classification as a proxy, and independently verify the missing argument and ensuing trajectory.

See the [argument-evidence contract](argument-evidence-contract.md) for a proposed bridge from text proposals to typed belief, evidence recovery, precise clarification and verified effects.

- [X196–X200](../runs/X200-heldout-001/README.md): source-evidence retrieval and semantic stance have distinct error budgets. X197 compact quantized reader failed confidence precision; [X198](../runs/X198-heldout-001/README.md) global length scheduling saved 32–44% total time but changed 202/1,873 stance or gate decisions at fixed inputs and weights. Treat model runtime/batch regime as part of the validated behavior profile. [X199](../runs/X199-heldout-001/README.md) hard section pruning lost complete evidence; X200 small learned ranker added 6.125pp mapped complete recall but missed byte gate. Keep exact source anchors and test loss from hard pruning; learned ranking is neither fact authority nor guaranteed efficiency.

- [X201](../runs/X201-heldout-001/README.md) exact title-mention bridge boosts complete support +9.48pp at nearly equal text bytes on candidate-doc HotpotQA; [X203](../runs/X203-heldout-001/README.md) independent MuSiQue graph +5.01pp vs title, hybrid gain +1.61pp misses primary gate. At larger budget the frozen numeric + graph combination improves more, but extra multi-hop traversal and semantic ranking have costs. Graph edges are candidate source associations, not verified relations; preserve original paragraph coordinates and permit fallback rather than making hard pruning authoritative.

## Integration order and transfer gates

1. Start with a real-text entity catalog and unresolved identities. Accept only authoritative or reviewed binding. Use a fixed synthetic typed world state paired to each real entity for initial tests; never claim correctness on real product facts. Compare forced top-1, review selectivity, and authority-bound update logging.
2. Inject repeated revisions, corrections, ambiguous identities, stale goal versions, duplicate events and interrupted transactions. Measure correct end state AND intermediate wrong writes/releases, then compare with exact-id oracle.
3. Replace synthetic values with source-grounded typed text and explicitly reviewed assertions. Split selection, extraction and temporal truth; independently judge evidence and state changes. Do not assume self-reported confidence is calibration.
4. Train/route a small specialist only when it beats a cheap deterministic baseline on the same work. Evaluate actual batch/online cost, peak memory, valid outcomes and review requests, plus costs of invalidations. For open-ended reasoning or creative plans, proposal and verifier must each be evaluated separately.
5. Scale from single workflow to many tasks and nested groups under bounded resources, substituting learned routing only where it produces more verified useful work. Measure end-to-end success under failure and changing goals before comparing energy.

No system claims should aggregate incompatible tasks or resource boundaries. The first practical milestone is a self-contained executable text-work loop that is robust under ordinary corrections and restarts, exposes unknowns, and allows independent replay. The 20 W target needs a later authorized measured operating boundary.
