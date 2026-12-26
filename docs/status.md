# Current state and next work

Checkpoint: 2026-12-26 UTC. This is a dated handoff, not a live execution dashboard. Inspect `main`, issues/PRs and JSONL records before using it. Update this file when critical dependencies or validated conclusions change.

Lab process additions: contemporaneous preregistration, evidence grades, a quality-cost frontier, replication audits X83–X87, local X78/X79 CPU measurements, and a generated static site. See [GOALS.md](../GOALS.md), [findings](findings.md) and [frontier](frontier.md).

Historical reverse-chronological notes were moved verbatim to [status-log.md](status-log.md). Current counts come from the ledgers and the generated [findings scoreboard](findings.md).

## Current state

- Latest completed: [X142](../runs/X142-heldout-001/README.md), frozen 135M prompt selection. 5/96 to 48/96 both-order exact but all improvement from irrelevant cases, no correct relevant choices, selection collapsed to abstention. 33 wrong P0 agreed drafts; both held-out and dev exact repeats. Prefer explicit useful-coverage floors and stronger non-LLM baselines.

- Added detailed [sub-4-bit weight frontier](sub-four-bit-weight-frontier.md) and [conditional memory/cache composition](conditional-memory-and-kv-compression.md), five further primary reviews. [X143](../runs/X143-heldout-001/README.md) completed: INT8 shrinks payload 73.4% but peak RSS increases, both repeats; exact recall baseline 0/12.
- Reviewed [Fast QJL](fast-qjl.md) and added D-FQJL/P-FQJL to Q20; theoretical guarantees distinguished from unmeasured CUDA claims. CPU estimator audit follows X143.
- Added [per-layer memory](per-layer-memory.md), contrasting unigram and N-gram PLE, Engram and editable external retrieval. Kept reported serving costs distinct from trained quality.
- Added [Chorus, Ember and SlackTier](shared-table-deadline-placement.md) to Q20; next compare representation sharing, packed I/O and measured deadline scheduling. [X144](../runs/X144-heldout-001/README.md) completed: P-FQJL passes 3/6 matched shape gates, D-FQJL 0/6; per-query attention distortion remains despite empirical mean-bias checks.
- [X145](../runs/X145-heldout-001/README.md) completed: 162 real attention traces, simple residual sketches fail all nine quality strata. Native low-bit methods and deadline-aware lookup remain open.
- [X146](../runs/X146-heldout-001/README.md) complete: deadline partition passes 0/36; packed layout raises modeled early stalls, FIFO control redundant with EDF. Real I/O and stronger reuse trace next.
- [X147](../runs/X147-heldout-001/README.md) aborted at time bound: both native Bonsai models loaded; binary relevant 6/24 vs ternary 19/24, 49.3% smaller file but 12.4% slower on matched prompt prefix. Rerun only as separately frozen balanced cohort.
- [X148](../runs/X148-heldout-001/README.md) completed: fresh balanced native Bonsai comparison, exact repeated outcomes. Binary 3/12 relevant vs ternary 12/12, 10/12 irrelevant vs 8/12. Timing reverses with arm order; ternary lower time per correct both times. Gate fails; no autonomous authority.

- Maintainer supplied architecture/RAM overview; added Q20 [inference RAM frontier](inference-ram-frontier.md), five architectural pillars and four reviewed primary source mechanisms. Test actual resident memory, not active parameters or theoretical model size.

- Latest completed: [X141](../runs/X141-heldout-001/README.md), actual 23MB semantic embedding groupings on 36 fresh LongMemEval questions. Semantic centroid .667 recall@5 vs chrono .577 but flat dense shortlist .900 and BM25 .897; equal leaf budget. Exact bound all top10, search work gate fails. No reason to add this hierarchy on this workload.

- Latest completed: [X140](../runs/X140-heldout-001/README.md) source-backed hierarchical retrieval vs flat exact BM25 on 36 fresh LongMemEval questions. Exact hierarchy preserves all top10 but incurs 11.8% more term lookups than scan; sparse postings uses 53.9% fewer. Gist loses most gold evidence; prefix fallback recovers much but misses quality/cost gates. Next semantic grouping or procedural context optimization.

- [X138 partial](../runs/X138-heldout-001/README.md): purpose-trained 135M tool generator exceeded registered CPU budget (180s); general same-size shared-prompt arm had 28 invalid results, eight overlength holds. No specialist correctness recorded; prefer a fresh constrained/quantized diagnostic rather than relaxing the cap.

- Maintainer added Q19 [frozen-weight adaptation](frozen-weight-adaptation.md), four layers and five proving-ground families; include checkpoint hash and total adaptation cost.

- Latest completed: [X139](../runs/X139-heldout-001/README.md), Bayesian Laplace last-layer head on 256 fresh BFCL requests. MAP and posterior mean both 59/67 correct selected (88.1%); posterior lower 54/61 (88.5%); no gates pass. Approximate posterior calibration alone does not authorize release.

- Maintainer added Q18 [hierarchical memory](hierarchical-memory.md), with five paradigm families and proposed text-first retrieval, revision, timescale, procedural and controller experiments.

- Maintainer added Q15–Q17: [Bayesian deep learning and uncertainty, generative and energy-based modeling](probabilistic-generative-energy-models.md). Five proposed experiment families, text-first, including uncertainty-aware tool planning and probabilistic world-state revision.

- Latest completed work: [X137](../runs/X137-heldout-001/README.md), held-out tool argument grounding even with gold tool and explicit slots: 13/96 full calls correct with DistilBERT, 7/96 literal; all improvement/coverage gates failed. Agreement only 3/96, none wrong complete. Next investigate purpose-trained compact generators and explicit clarification.

- Latest completed work: [X136](../runs/X136-heldout-001/README.md) fresh BFCL user-contributed schema routing: 256 calibration/512 test, lexical 214/256 relevant top1, MiniLM 225, hybrid 230; all policies fail calibrated release (hold every request). 7,386 score positions checked and exact repeat. Next separate argument grounding on unseen cases.

- Latest completed work: [X135](../runs/X135-dev-001/README.md) actual source metadata and verified repair drafts in persistent local advisory board. 432 exact scopes: 357 advisory and 14 infeasible published, 56 stale, five unavailable held; 49 current advisory. 59 original objects recover byte-exact; 1,329 attempts, two actual exits and exact repeat. Next fresh natural-language goal interpretation and real evidence acquisition, not more synthetic replay alone.

- Latest completed work: [X134](../runs/X134-dev-001/README.md) optimality-aware policy replay, 1,728 scoped states with 72 correctly infeasible; proof reuse all exact with 37.15% fewer solves, feasibility-only 156 suboptimal and 192 unnecessary changes. First elapsed saving 4.48%; repeated constraint compilation dominates. 5,184 outcomes independently checked. Next durable advisory board.

- Latest completed work: [X133](../runs/X133-heldout-001/README.md) real package metadata planning: 29 API and wheel pairs, 216 exact minimum-change plans vs root-only 54 valid and newest 96 valid; 174 vs 642 changes on mutually valid newest cases. 5,904 partial nodes vs 52,488 exhaustive assignments. All seven controls and repeat pass; no actual installation/security inference. Next durable advisory workflow and source/goal change invalidation.

- Latest completed work: [X132](../runs/X132-dev-001/README.md) runnable read-only evidence workbench, 933 exact scoped queries/311 histories; 67 current published,79 unavailable,155 unreviewed,10 insufficient; 16 stale tickets explicitly historical. Archive unchanged, corruption held. Direct .01435s vs decoded scan .02295s; 2x speed gate fails first, repeat passes.

- Latest completed work: [X131](../runs/X131-dev-001/README.md) actual text source bytes plus full event history reconstruct working database without original corpus. All 2,341 attempts and 12 crashes verified, 24.43% logical raw byte savings but content-address SQLite archive 19.29% larger than inline. Next usable evidence workbench and adaptive archival boundary.

- Latest completed work: [X130](../runs/X130-heldout-001/README.md) actual four-provider score traces, 526 earlier cal/600 contemporary heldout. Frozen primary374/600 vs pair384/600, margin383/600 at900 vs hash379.25 average; gain gates fail. 80/331 unanimous errors against venue label. Actual score ranking shifted on contemporary venues. Next raw evidence archival and replay.

- Latest completed work: [X129](../runs/X129-dev-001/README.md) asynchronous dispatch budgets, independent/correlated simulated review error and delay. Independent timely single 962 correct/92 wrong vs dual412/5; throughput gate failed. Correlated timely dual wrong fraction 6.93% vs single8.44%; stale results always charged and blocked. 159,872 independent outcomes, 12/12 exits. Next actual published score traces.

- Latest completed work: [X128](../runs/X128-dev-001/README.md) executable local evidence board, 622 scopes. Ranked 142 correct reviewed releases vs hash 116 at 156 simulated reviews each, zero wrong by annotation oracle; forced model 77 wrong. 151 unique source requests and 622 stale blocks per policy, 12/12 local process exits, 8,066 event outcomes verified. Next review error/delay and text-work integration.

- Latest completed work: [X127](../runs/X127-heldout-001/README.md) standalone semantic FP32 350/619, balanced accuracy 58.42%, related NEI recall 109/158; INT8 347/619, scoring 2.35× faster (1.72× repeat). No calibrated release; source guard held all 100 unavailable controls. Next executable evidence review board.

- Latest completed work: [X126](../runs/X126-heldout-001/README.md) FP32 NLI 320/400 pair correct vs cheap 277, INT8 310; only 398/800 independent labels FP32. NLI release gates failed. INT8 score 12.25 vs 52.50s (repeat 12.99 vs 29.38); 2.5pp accuracy drop, one inspected label flip on switching batch size. Next open-set insufficient evidence.

- Latest completed work: [X125](../runs/X125-heldout-001/README.md) Actual VitaminC revision contrasts: pair-aware 567/1,000, individual-relative 530, lexical 439; gated 376/423 correct (47 wrong), all gates fail. Independent source/feature/score audit, exact repeat. Next pinned small NLI model with distinct training corpus on separate preregistered sample.

- Latest completed work: [X124](../runs/X124-heldout-001/README.md) Actual public rule churn (2,077 added, 1,080 removed); complete potential dependencies 192,810 exact answers, 78.52% fewer reevaluations. Winner-only invalidation stale 16,116 including proof. 771,240 decisions independently audited; exact repeat. Next apply dependency discipline to natural-language propositions.

- Latest completed work: [X123](../runs/X123-heldout-001/README.md) Real seven-release SPDX metadata: 23,870/23,870 current and historical exact answers; field/predicate cache 83.71% fewer answer/predicate evaluations; projected raw delta archive 83.18% smaller. Independent SQL and all six corruptions, exact repeat. Mostly additive history; next test actual churn/deletion or natural text interpretation.

- Latest completed work: [X122](../runs/X122-dev-001/README.md) Scoped identity alone allowed 200 forbidden effects per available-source cohort; durable version/idempotence guard preserved all 150 valid effects, 4,986/4,986 exact end states, zero forbidden. 12/12 atomic actual process exit cases vs 6/12 split; 149,580 independently audited event decisions, full repeat. Next real document revision work.

- Latest completed work: [X121](../runs/X121-heldout-001/README.md) Literal IDs 15 correct / 627 wrong, 10 missed DI targets. Verified artifact scope 25 correct / 0 wrong; all five recovery gates passed. Three simulated requests across three missing/corrupt artifacts, no releases. Offline public source only.

- Latest completed work: [X120](../runs/X120-heldout-001/README.md) Unseen top-5 lexical/combined/dense 375/384/375 of400. Combined high-score simulated review 90/100 vs random 77/100, zero wrong links; no auto-link gate qualifies. Gates {'recall_5': True, 'auto_gate': False, 'review_gain': True}. Simulated review rather than real human evidence.

- Latest completed work: [X119](../runs/X119-dev-001/README.md) Unseen lexical F1 0.5106, combined 0.5000, dense 0.3354; no calibrated positive gate qualifies. Source audit failed: seen 35 and half 1664 contaminated pairs; full-unseen zero. All gates fail. Diagnostic audit and exact full repeat; new identity validation work next.

- Latest completed work: [X118](../runs/X118-heldout-001/README.md) Old oracle 7/18 (both prior free generators 0/18); fresh oracle/retrieved 9/8 of20; gated retrieved 0 correct / 0 wrong / 20 abstain. Gates {'old_oracle': False, 'fresh_oracle': False, 'fresh_retrieved': True, 'fresh_gate': False}. Separate span proposal from current-state verification.

- Latest completed work: [X117](../runs/X117-dev-001/README.md) Stable recall 253/256 exact-old-value difference vs 1/256 best coupled; max relative restoration 2.57e-15. Gate True; at noise .75, archive 1024/1024 vs hybrid 890/1024, no wrong accepts. Synthetic capacity diagnostic; next evaluate ambiguous text identities.

- Latest completed work: [X116](../runs/X116-dev-001/README.md) 128-sliced at 1024 rows numerical=True, memory=True, latency=True; RSS reduction 59.10%, time ratio 0.690. Independent analytic FP64 gradient checks; isolated CPU mechanism, no whole-model or GPU claim.

- Latest completed work: [X115](../runs/X115-heldout-001/README.md) Hybrid NLL 2.09734 vs same spans 2.09735, strongest equal-byte 1.41456; gate False. Six histories, 42 arms, 5,334 NLL values independently audited; separate repeat. Compare same-byte exact memory before adding online training.

- Latest completed work: [X114](../runs/X114-heldout-001/README.md) 135M oracle/retrieved exact 0/0 of18, grounding gate None; 360M oracle/retrieved exact 0/0 of18, grounding gate None. 144 decisions independently audited. Distinguish retrieval coverage, reader competence and current truth. X115 independent fixed-budget fast-weight ablation preregistered.

- Latest completed work: [X113](../runs/X113-heldout-001/README.md) actual public LongMemEval cleaned small evidence retrieval. Full RRF ties BM25-all recall@5 .9722, all17/18; primary fails. Cascade12 71.3% less actual key encoding vs full RRF, same scores; choose lexical at this operating point. Mini-key top10 all18/18 but cost larger. 14,757 score positions, 126 rankings, six controls; two-question repeat exact. Next temporal/current-state validation and hard memory negatives, real downstream answer acceptance distinct from retrieval.


- Latest completed work: [X112](../runs/X112-dev-001/README.md) plausible corrupt observations and guarded expansion. Both matching-bound expanded/lazy solved 192/192 with zero wrong; primary +2.08pp vs uniform and lazy query-evaluation reductions .9%/4.5% fail registered gates. Supplemental bitset intersections -51.5%/-56.5%, actual CPU faster; wrong releases under wrong grammar/error cap. 10,752 audit outcomes, nine corruption controls, byte-identical full repeat. X113 LongMemEval retrieval preregistered.


- Latest completed work: [X111](../runs/X111-dev-001/README.md), cost-aware active questions. Noisy budget16 192/192 correct, zero wrong vs uniform 168, 46.3% fewer simulated query units; balance also192, cost-aware uses 6.2% fewer units but 646 vs365 questions. Clean gate not primary; narrow family wrong releases56/20. All 10,752 outcomes independently replayed; full repeat byte-identical. Corruption can be informative; next plausible in-family corrupted outputs and cross-domain embedding/memory test.


- Latest completed work: [X110](../runs/X110-heldout-001/README.md) actual MiniLM, ModernBERT and normalized decoder probes on 240 held-out new BANKING77 class examples. MiniLM passes at 136 labels: F1 .9155 vs char .8254, rare recall .95 vs .7833, 1.205s attributed vs .0717s; layer15 standardization .1962→.6413 F1; Modern128 rare decline fails. 6,720 decisions independently replayed; 80 repeated vectors exact. [X109](../runs/X109-heldout-001/README.md) TopK SAE F1 .1045 despite EV .99874; lexical .8437. Next: active discriminating evidence and robustness to noisy specification, cross-domain embedding/memory evaluation.


- Latest completed work: [X100](../runs/X100-dev-001/README.md) synthetic sparse autoencoder rare-factor recovery. TopK skew recovered 13/48 rare vs uniform 44/48 even as EV improved .8713→.9003; L1 EV .9172 but 0 rare, 16.82 active vs TopK3. Skew rare balanced accuracy .621, gate fails. 55,296 independent code/recon rows and seven corruptions; all 216 arrays exact full repeat. Next [X109 preregistered](text-activation-sparse-probe-experiment.md): actual SmolLM2 layer15 embeddings and rare BANKING77 probes; active discriminating evidence from X107 or X77 also open.

- Earlier completed work: [X108](../runs/X108-dev-001/README.md) actual compatible 360M→135M restricted-logit distillation, matched 240 teacher contexts per arm. Gate failed: teacher-on 0/72 vs teacher-off 0 and direct-on 2; stop 0/72. Teacher baseline 0/72 and stop 0/72; strict composition weak. Require teacher competence gate. Teacher is not competent here; direct supervision stopping does not yield robust composition. 432 held-out decisions and 480 teacher context receipts audited. X100 rare-factor recovery followed.

- Earlier completed work: [X107](../runs/X107-dev-001/README.md) real 135M two-step constrained search, 128 finite program tasks. Checked model 8 guesses found 22 correct and 10 wrong vs uniform 20/17 and greedy 8/8; gate fails. Exact scan + identifiability 92 correct/0 wrong/36 abstain in .0344s (model pool 50.84s). Rich examples uniquely identified all 64 target pairs within finite grammar; narrow only 28. 2,304 decisions audited, eight controls, 272 repeated logits exact. Active disambiguation and X108 distillation followed.

- Earlier completed work: [X106](../runs/X106-dev-001/README.md) real local SmolLM2-135M LoRA label ladder. At 50 labels, exact typed 31/96 vs logistic 64/96 and frozen zero-shot 35/96; 0/16 unfamiliar rejection vs logistic 16/16, 45 vs 20 wrong accepts. At 200 LoRA 43/64 known vs logistic 36, but 39 wrong accepts. 2,208 decisions audited, eight controls, same-seed adapter and 96 logit vectors independently re-executed in separate process. Gate fails; favor cheap candidate plus independent semantic verification. X107 checked search followed; X108 corrective distillation followed.

- Maintainer added [relational/tabular foundation models](relational-tabular-foundation-models.md): 15 selected paper reviews, 40 discovery candidates, X103 local tabular context budget completed, X104 relational representation completed, X105 robust world-model learning completed. Check local checkpoint license and CPU readiness before testing.
- Ledger counts: run `python3 tools/build_findings.py --summary` or read [findings.md](findings.md). Do not copy older narrative counts forward.
- Publication and replication work: X83–X87, local CPU X78 speculative decoding and X79 GGUF quantization. Earlier work includes [X82](../runs/X82-dev-001/README.md): sequential arithmetic policy gradient versus supervised exact teacher and enumeration. Supervised beam8 52.93%/46.09% versus REINFORCE 19.73%/32.42% and learned baseline 18.75%/34.38%; exact scan 100% and faster on small retrospective timing. Previous RL checkpoint [X81](../runs/X81-heldout-001/README.md) remains: adaptive training reward increased at matched quota, but held-out routes tied simple margin; prefer margin.
- X80 retrospective contextual-bandit off-policy evaluation on X55 receipts. Doubly robust estimation reduced RMSE versus IPS under positive support; a direct model was best for one target; zero overlap required abstention. Not a new holdout or authorization result. See [X80](../runs/X80-dev-001/README.md). X76 and X75 are earlier authored RL MDP comparisons.
- Earlier completed work: [X105](../runs/X105-dev-001/README.md) under unannounced drift/diagnostic noise: expanded verified correct 878/1024 vs narrow 740; zero invalid with 305 checks, but 146 missed valid releases and 85.74% below 90% gate. Cumulative stale evidence hurt. 35,840 decisions audited and exact repeat. Next active diagnostic noise repair or sparse autoencoder X100 (completed).
- Earlier completed work: [X104](../runs/X104-heldout-001/README.md) authored corrected as-of RelBench predictions: both adoption gates fail. At 128 labels joint TabICLv2 .86062 AUC vs one-hop .86647; joint ExtraTrees .86006 at 7.8x lower median fit+cold. Exact SQL 4,013 feature rows in .112s; independent raw traversal audited all 64,208 features and 23,040 probabilities; repeat exact. Prefer cheap history, test native relational on a task where interactions matter. Followed by X105 world-model misspecification.
- Earlier completed work: [X103](../runs/X103-heldout-001/README.md) actual TabICLv2 CPU: AUC .8582 vs HistGB .8231 at 128 support labels, gate passes, .465s fit+cold vs .048s. 120 model-context receipts, 15,360 probabilities audited; exact repeat. Followed by as-of relational features and interaction preservation X104; [source admission](relational-data-admission.md) flags missing upper eligibility bounds in task SQL and proposes independent corrected labels.
- Earlier completed work: [X102](../runs/X102-dev-001/README.md) active rule repair: four balanced diagnostic queries 992/1,024 vs uniform 871, zero invalid; soft prior selection 1,008/1,024 with four, matching eight balanced. Hard pruning 45 invalid at four. Gate passes; all 25,600 decisions audited. Next: misspecified rule families, noisy observations, unannounced change.
- Earlier completed work: [X101](../runs/X101-dev-001/README.md) learned symbolic text rules: stable 273/288 correct, zero invalid vs exact table 204/288; stale drift 102 invalid. New-only full candidate space 240/288, zero invalid; nearest-edit prior 224/288, 59 invalid, gate failed. 5,184 decisions and 13,824 predictions audited. Next: active diagnostic rule repair with safe queries.
- Earlier completed work: [X99](../runs/X99-heldout-001/README.md) MiniLM+BM25 nDCG@10 .86507 vs BM25 .81375, recall .92083 vs .88958, 18.80s build and 2.98ms warm median; registered gate passes on 80 queries/601 docs relevance-conditioned public SciFact slice. ModernBERT+BM25 highest nDCG .87815 but 148.49s build fails gate. 480 outcomes audited and six corruptions rejected; exact repeat. No full corpus claim.
- Earlier completed work: [X98](../runs/X98-dev-001/README.md) isolated four dormant bits under distractor writes. At length256 full state exact 384/384, vanilla 68/384, gated 32/384, window16 27/384; dormant-only gated 43/384 vs vanilla 83/384. Gate failed, slower and larger. Use exact verified state when semantics supplied; test ambiguous observation parsing next. [X97](../runs/X97-dev-001/README.md) compared learned tanh recurrent memory against exact registers and bounded replay. At length256 width32 scored 288/384 versus window16 230/384, exact 384/384; gate failed. Halfway reset at length256 did not change predictions, so long-stream accuracy is not long-retention evidence. Prefer explicit state for known semantics; a fresh rare-write retention test is the next meaningful recurrence question. [X96](../runs/X96-heldout-001/README.md) tested soft-label distillation on external UCI SMS normalized groups. Distillation improved exactly one clean test decision versus direct, missing its balanced-accuracy gate; both students have the same cheap size and latency. Teacher had lower false positives and higher confidence coverage. X77 pretrained-model comparison remains open. [X95](../runs/X95-dev-001/README.md) tested successor-feature policy transfer. All eight seed means improved nearest-source reuse, but GPI missed the regret gate versus shared-model replanning and degraded under dynamics drift. Prefer replanning in this small environment. [X94](../runs/X94-heldout-001/README.md) tested unseen-subject activity personalization: full residual adapter missed its gate; 48-byte bias-only correction modestly improved frozen ridge on both support constructions, exploratory only. [X93](../runs/X93-heldout-001/README.md) compared distillation and direct tiny MLP on external UCI letters: direct was better on clean inputs, distillation gate failed. X77's sparse-text versus LLM experiment remains open.
- Reinforcement learning breadth: X88 reward shaping/initialization, X89 group credit and communication, X90 temporal options, X91 constraints, X92 distributional return, and X95 goal transfer. See [RL research agenda](reinforcement-learning.md) and findings. Synthetic results are development evidence, not general RL or architecture guarantees.
- Negative results that currently constrain architecture choices: X70 0/120 ARC with zero supported candidates; X73 1/120 on a disjoint ARC slice after X72 training gains failed to transfer; X49 diffusion proposer 0/16 valid and 20.9x slower than exact scan. Details are in the scoreboard.
- Efficiency intake added candidate paper and technique records for distillation, speculative decoding, quantization beyond BitNet, adaptive/test-time compute, RAG and DSPy. X78 speculative decoding matched greedy outputs on 8/8 held-out WikiText prompts but was slower (5.602 s vs 4.072 s median) and is not accepted. X79 GGUF Q8_0 and Q4_K_M stayed within 1.05× FP16 perplexity and reduced bytes; Q8_0 was fastest on this CPU. GPTQ/AWQ/LLM.int8 remain unreproduced. X77 distillation is still planned.
- Replication audits: X84/X53, X85/X61, X86/X67 and X87/X31 replicated. X83/X18 integer counts matched, but CLINC150 publisher splits contain normalized utterance overlaps, so that audit is partial.
- No system has achieved the 20 W target. Wall-power measurement remains deferred. No secret or independently scored end-to-end agent benchmark has run.
- Offline checks: `python3 tools/validate_corpus.py`, `python3 tools/validate_resources.py`, `python3 tools/validate_prereg.py`, `python3 tools/build_findings.py --check`, `python3 tools/build_frontier.py --check`, `python3 tools/build_site.py --check`, `python3 tools/check_markdown_links.py`, and `python3 -m unittest discover -s tests -v` after `python3 -m pip install -r requirements.txt`.

## Next priorities

- Maintainer supplied tiny model gain examples; [tiny model improvement](tiny-model-improvement.md) checks ten primary papers plus FunctionGemma model card, completed X106 and X107; X108 completed. Prioritize narrow specialization, full tool trajectories, checked search and measured stopping; no model size alone as efficiency claim.

- Maintainer scope: text and code first across the whole lab; multimodal second. Deepen [world models](world-models.md) as a core track (six selected primary reviews, X101 and X102 complete; misspecification/noisy evidence next); [sparse autoencoders](sparse-autoencoders.md) X100 completed rare-factor recovery with random controls.

- Maintainer addition: [embeddings research track](embeddings.md), including ModernBERT, Gemini Embedding 2 and EmbeddingGemma 2. X99 completed pinned external retrieval comparison; [report](../runs/X99-heldout-001/README.md). MiniLM+BM25 hybrid passes slice-specific gate; ModernBERT hybrid misses build-time gate. EmbeddingGemma 2 remains open. Continue IDA and memory work on separate frozen tests.

1. Apply accepted-outcome accounting to existing runs, then compare cheap exact or specialist baselines against any new model, retrieval or test-time compute candidate. Follow [efficiency and cost-effectiveness](efficiency-cost.md).
2. Keep ARC work on training-only representation changes; do not tune against X70/X73 evaluation labels. Prefer a cheaper symbolic approximation before long CompressARC-style optimization.
3. Distillation X77 remains unrun. Do not treat X78/X79 as GPTQ, AWQ, LLM.int8 or GPU speculative-decoding reproductions.
4. Continue durable memory, verification and routing work only where a new frozen test would change a decision. Cross-domain calibration remains open after X25/X26/X38.
5. Screen remaining discovery candidates only when the review would fill a named gap or change an experiment. Do not add papers merely to increase counts.

## Open decisions

- Power measurements and hardware decisions remain deferred. No spending or remote compute is approved by this file.
- The balance between continuously available 20 W operation and occasional high-power bursts still needs a measured workload definition.
- No framework selection has been made. Favor portable, small components with stable contracts until evidence supports additional infrastructure.
- Architecture, memory and autonomy claims remain hypotheses. See [roadmap](roadmap.md) and [charter](charter.md).

## Resume packet

A fresh agent should read [AGENTS.md](../AGENTS.md), select a bounded task from the priorities or an existing issue, and produce files plus evidence. Before stopping, leave changed paths/commit, experiment and technique IDs, exact verification or source references, unresolved blockers, and the next executable step. Update this checkpoint only for substantive changes; use issue/PR threads for transient coordination.
