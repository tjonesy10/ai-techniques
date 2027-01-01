# Heuristic language systems: learning executable meaning without gradient updates

2027-01-01. Maintainer-provided [Cawl Inferior](https://github.com/koriyoshi2041/cawl-inferior) motivates a separate **teachable semantic compiler** track, complementing [trace-led symbolic learning](trace-led-symbolic-learning.md), [weight-space programming](weight-space-looped-focus.md), and the [verified compound runtime](verified-compound-ai-spec.md). The goal is dependable text understanding with economical discovery, not a demonstration that rules replace all neural learning.

## What Cawl actually does

Reviewed the pinned [source tree](https://github.com/koriyoshi2041/cawl-inferior/tree/47884e04edd91a44e0e36c7cc0f6351185a2eeed), README, resource and evaluation descriptions, core manifest, grammar learner, clarifier, elicitation, state tracker and replay tooling. Independently verified each of 31 manifested hashes and summed file lengths: 373,989 bytes (337,699 Python, 36,290 JSON). This is a source footprint, not process RSS. The publisher describes a semantic configuration of 26.05 MB and full retrieval/PyBot configuration of 2.10 GB. No external program was executed for this review.

The unweighted grammar learner derives atomic denotations from demonstrations, enumerates concatenations of one or two entire argument spans (up to twelve fragments), intersects consistent candidates and selects a shortest expression. Reduction precedence is voted from examples where two parses predict different strings. Active elicitation proposes contrastive examples and resolution questions; the full text engine also has manually supplied lexical/role tables, regular-expression routing and specialists. Separate typed teaching, formula, option and text interfaces must not be conflated. A learned operation cannot automatically express a transformation outside its candidate language.

Independent recount of 1,912 archived publisher judgments (not an independent model run or correctness oracle):

| Panel | Cawl | SmolLM 360M | SmolLM2 360M | Qwen2.5 0.5B |
|---|---:|---:|---:|---:|
| BBH sample | 194/276 | 97/276 | 104/276 | 94/276 |
| bAbI sample | 320/320 | 132/320 | 144/320 | 159/320 |
| SCAN sample | 128/128 | 37/128 | 42/128 | 49/128 |
| SICK | 411/512 | 305/512 | 306/512 | 374/512 |
| PAWS | 406/512 | 279/512 | 279/512 | 374/512 |
| HumanEval | 54/164 | 25/164 | 31/164 | 52/164 |

The publisher reports learning SCAN jump split from 31 selected examples and succeeding on all 7,706 test commands; on 48 invented languages, one clarification per language raised 264/528 to 528/528. Those claims are not independently rerun. BBH fixed-choice formats informed parsers; bAbI uses a specialist tracker where neural comparators had three demonstrations; SCAN choice ranking and teaching are not identical to free generation. SICK/PAWS involve tuned semantic resources. HumanEval replay checks regenerated-code hashes, not independent execution. Broad multiple-choice scores (681/1,536 versus Qwen's 798/1,536), GSM8K (12/96 versus Qwen's 48/96), and SmolTalk (30/160 versus best comparator 66/160) expose the limits; text-only Cawl got 0/12 on the released text probes for five specialist teaching tasks. These are publisher results, not a matched-resource leaderboard. Apache-2.0 core; separate external data and illustration terms must be respected.

## Ten discovery passes and primary-source review

Separate searches across grammar induction, compositional language, construction grammars, compression, semantic parsing, logic-based induction, reusable program abstraction, grammar compressors, rule-based dialogue, and active symbolic automata. Primary methods where accessible, excerpt or abstract where marked; no claims of replication.

| Research line | Mechanism and transferable lesson |
|---|---|
| [ADIOS (Solan et al., 2005)](https://www.tau.ac.il/~horn/publications/pnas.pdf) | Statistical discovery of recurring hierarchical string patterns. Learn syntax from repeated forms, but grammar discovery does not ground semantic meaning. |
| [SCAN (Lake and Baroni, 2018)](https://proceedings.mlr.press/v80/lake18a.html) | Artificial language-to-action commands with systematic compositional holdouts. Separate novel composition from interpolation. |
| [Fluid Construction Grammar (Beuls and Van Eecke, 2023)](https://aclanthology.org/2023.cxgsnlp-1.6/) | Explicit constructions connect comprehension and production. Useful representation; not a general automated grammar learner. |
| Context-tree weighting/n-grams | A cheap sequential statistical control; measure predictive coding/compression and CPU cost, not semantic competence. |
| [TRIPS](https://cs.rochester.edu/research/cisd/projects/trips/architecture/parser.html) | Chart parsing, syntactic/semantic lexicon, ontology and dialogue interpretation. Expose domain assumptions and permit partial interpretation rather than invented facts. |
| [CHILL (Zelle and Mooney, 1996)](https://www.cs.utexas.edu/~ml/papers/chill-aaai-96.pdf) | Inductive logic programming learns search-control rules in a shift-reduce semantic parser from sentence/query pairs. Particularly close precedent for typed intent learning. |
| [DreamCoder](https://arxiv.org/abs/2006.08381) | Wake/sleep reuse of symbolic programs and library abstractions, guided by trained neural search. Separate library discovery effort from cheap execution. |
| [SEQUITUR](https://arxiv.org/abs/cs/9709102) | Incremental hierarchical compression of repeated subsequences, lossless. Treat recurring phrase structure as a candidate, not meaning. |
| [Rule-based dialogue implemented in a transformer](https://aclanthology.org/2025.naacl-long.163/) | ELIZA-like computations may be explicitly implemented with neural components. Strong motivation for a compiled/interpreted comparison, not proof of broader language competence. |
| [Active symbolic Mealy-machine learning](https://doi.org/10.1016/j.tcs.2026.116174) (abstract) | Query and equivalence-oracle assumptions matter. Historical traces do not provide an unrestricted equivalence oracle. |

### Further alphaXiv discoveries (screened, with full paper text retrieved)

- [CPG](https://arxiv.org/abs/2309.16467v2), [implementation](https://github.com/IBM/cpg): reported perfect compositional generalization on the specified SCAN/COGS splits from 14/22 selected examples. This is not an end-to-end 14/22-example gradient-free learner: CFG support, supplied COGS dictionary and gradient-trained rule-copy/substitution modules are substantive prior information. Paper used Adam and at least five seeds; CPU feasibility is promising.
- [ReaComp](https://arxiv.org/abs/2605.05485v1): agents induce reusable DSL solvers from examples; authors report 91.3% PBEBench-Lite, 84.7% Hard vs 68.4% LLM for their ensemble. Historical-linguistics sound-change task reportedly reaches 80.1%. No runtime LLM calls does not mean no construction or CPU cost. Compare against equally expressive search without an LLM.
- [Hypothesis Frontier](https://arxiv.org/abs/2608.10843v1): preserve multiple training-consistent executable conjectures and repair/simplify them; reported improvement in nine matched-round comparisons (6.2–25 percentage points). Exact agreement on training is not proof of a new rule.
- [G2L2](https://arxiv.org/abs/2202.08806): grammatical lexical categories paired with executable semantic programs, plus trained neural grounding. Test the typed compositional idea in structured text worlds without importing the visual model.
- [modeLing](https://arxiv.org/abs/2406.17038v1), [dataset](https://github.com/nathanchi/modeLing): 48 Rosetta-style puzzles across 19 low-resource languages. Useful development resource but disclosed since 2024; test fresh independently authored puzzles separately.
- [Learning compositional rules by program synthesis](https://arxiv.org/abs/2003.05562v2): neural proposal with symbolic consistency checking for SCAN and number words. Distinguish learned proposal priors from exact execution.
- [Hierarchical abstraction grammar](https://arxiv.org/abs/2606.20623v1): local/global grammar library and bounded search with rate-distortion tradeoffs. Human sequence-learning evidence is not broad machine language competence.

Sol 6.2 xhigh synthesis after the ten searches: focus not on recreating a chatbot, but on a compact system that learns reusable meanings from demonstrations, asks discriminating questions, emits typed proposals and verifies them. Keep explicit hand-authored priors and induced programs separately attributable. Use ordinary code as canonical executor; compile to recurrent weights only when independently demonstrated worthwhile.

## Architecture and evaluation sequence

1. **Input/lexical layer:** tokenization, finite-state morphology, learned lexicon, unknown rather than guessed meanings; explicitly record preloaded dictionaries and ontology.
2. **Hypothesis learner:** compositional language-to-typed-expression inducer, versioned candidates, counterexamples, reusable abstractions. Keep multiple consistent hypotheses until evidence distinguishes them. Use inexpensive exact program search first, statistical or small-model proposals only as replaceable aids.
3. **Clarification:** choose an observable query whose answer separates candidates; count human answers and acquisition time. If the query pool cannot distinguish them, keep the unresolved class.
4. **Meaning/state:** typed event, relation, query and action semantics with explicit scope/authority/time and provenance. A fluent parse is not a justified fact or permission to execute.
5. **Verification:** independent interpretation over contrasting states, rejection of corrupt receipts, explicit unknown/unsupported, replay of old skills after revisions. A syntactically valid wrong intent can produce a coincidentally correct answer.
6. **Execution:** small canonical interpreter with revision-bound memory; compare optional neural or compiled-weight implementations at equal end-to-end cost.

First bounded experiment: artificial nonce languages, all primitive words taught, one ambiguous operator example, one extra label via passive/random or contrastive choice. Compare whole-span grammar with typed candidate banks of equal expressivity and a disclosed expanded prior; include identifiable, unidentifiable and out-of-class ground truth. Hold out atom identities and nesting depths from operator teaching; verify actual outputs with independently specified oracle. Report correct/wrong/withheld, label counts, CPU cost and limitations. This is a developmental mechanism check, not natural-language validation. Register before measuring.

Next freeze independently written small read-only inventory/query languages with 4/8/16 demonstrations, operator combinations, nested clauses, paraphrases, entity reversals and genuinely out-of-class requests. Compare hand-written slot parser, nearest example, passive search, active search, Cawl on supported interfaces and tiny model typed proposal. Gold grammar is an upper bound only. Distinguish discovery/annotation effort from execution. Require more independently accepted releases at matched CPU and label budget, no wrong commits on frozen ambiguous controls and no old-skill regression, then transfer to independently paraphrased process-log tasks. Do not authorize external effects.

## UI-layer lead, separate from text reasoning

Maintainer also provided [VoiceDive](https://github.com/KinGao294/voicedive). Its public README describes a small zero-third-party-dependency Swift client for Apple Silicon macOS, native speech synthesis, local persistent preferences, direct command handoff to other agents and paid remote OpenRouter models for harder control tasks. The approximately 2 MB client claim is not total inference memory or an independently measured cost. The reported 17-minute session ($0.057, about 590 calls) is anecdotal, not a general hourly guarantee. The project explicitly warns about account restrictions for messaging automation. Treat the separation of local I/O, deterministic fast paths, model routing and authority/confirmation as a UI architecture lead only; no install, execution, permissions changes or external communications. Text-first work remains primary.
