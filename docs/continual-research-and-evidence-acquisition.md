# Continual research needs independent revalidation

Primary preprint review, 2026-12-27. The three papers below report their own results; the lab has not reproduced them. Their workloads, priors and compute budgets differ.

## Learning which action rules are supported

[Learning Actions from Few Demonstrations](https://arxiv.org/abs/2612.38138v1), §§3–6, Tables 2–5 and Figs. 3–5, provides a finite symbolic version space. Its 324 candidate programs, observed role bindings and perfect full-state demonstrations are supplied, not learned. Retain every compatible program; certify only unanimous requested predictions, or choose a new allowed query. Target-directed EC2 maximizes expected elimination of target-disagreeing hypothesis pairs per observation cost. The exact finite minimax policy is a reference for small candidate sets, not an efficient general solution.

| Three total demonstration labels, 200 tasks per regime | Ordinary | Aliased initial state |
|---|---:|---:|
| Global entropy: all 16 target predictions certified | 48.0% | 32.5% |
| Target EC2: all 16 certified | 80.5% | 55.5% |

At the eight-label cap the target method's fresh mixed-mode accuracy is **80.88% vs entropy's 92.83%** on ordinary tasks. Optimizing the requested decision can underteach other modes. With an omitted condition, even a singleton grammar claimed 100% coverage while 59.55% of fresh predictions were wrong; a teacher-supplied new predicate and additional labels repaired the synthetic case, not an autonomous discovery of the predicate. The label corruption condition also produced wrong certificates in 3/200 replicates. Treat certificates as conditional on representation and evidence validity, not authority.

## Persistent research helps initialization, not necessarily final results

[From AutoResearch to Continual AutoResearch](https://arxiv.org/abs/2611.05108v1), Table 2 and §§5–6, matches reset and persistent versions of five frontier agents across 32 transfer tasks each, nine families, 30-minute per-task budgets. Persistent state includes transferable procedures and code rather than updating parameters.

| Native agent | Time-convergence gain | Final held-out outcome gain |
|---|---:|---:|
| Opus 5 | +7.5 | -0.9 |
| GPT-5.6-Sol | +6.1 | -0.8 |
| Kimi K3 | +21.3 | +0.4 |
| Sonnet 4.6 | +20.9 | +7.6 |
| GPT-5.4 | +3.0 | +0.2 |

Units are family-balanced normalized reward points (not accuracy or speedup). Matching candidate count reduces gains; after subtracting first-valid reward, none retains an advantage. A reusable procedure can produce a good first solution without improving subsequent search. Some tasks change symmetry or raw data resolution; a previous assumption must be retested. Hidden test evaluation also catches cases in which the agent discards its best candidate after overfitting development feedback. The streams contain only three to five tasks; agent scaffold differs across models. The paper does not establish local small-model efficiency.

## Selective concept learning does not guarantee useful generalization

[SCALE](https://arxiv.org/abs/2611.12120v1), §IV and Tables I–VIII, uses a small bidirectional GRU plus independent verification, selective LLM proposal of concept conditions, and cold archive. It is an adjacent *symbolic-event simulation*, not text or code performance evidence; sensor attributes are supplied, not inferred. Ten seeds: ordinary replay 95.39% held-out vs LLM error repair with recall 98.28%; routine rule mining 91.11% vs LLM abstraction 89.22% in Exp.4. In the challenging Exp.3 probe, the concept cue increased accuracy from 35.33% to 42.53% but false positives from 60.43% to 70.97%. In another matched frozen-memory test, active bytes fell 9.143→8.658 MB while P50 retrieval latency increased from 1.0668→1.1192 ms. All archived episodes remain, effective bytes exclude process RSS. Exp.4 had 256 logical requests and 336 attempts; configuration caps and schema changes limit cost interpretation.

## Lab design implications

- Save **procedures with applicability guards**, training/test scope, executable artifacts, failure cases and provenance, separately from final scores. Never transfer a task-specific learned result as a reusable rule automatically.
- Compare reset, warm start, and guarded warm start at equal candidate and time budgets. Record first accepted candidate, subsequent improvement, selected held-out result and regret. A warm start may save time and make the final selection worse.
- Distinguish target-local query efficiency, generalization to unrequested domains, and representation adequacy. On independent counterexamples, withdraw certificates or expand the hypothesis class with explicit evidence; agreement alone is insufficient.
- Before adopting a learned concept, compare simple rule mining at the same budget; test difficult negatives and charge verification/update costs as well as retrieval. Retain original events; measure working subset and process memory separately.
- Next experiment: controlled, repeatable procedural transfer through symbolic regression or rule acquisition, with deliberate non-transfer control families. Freeze candidate budget and separate development from final test. Compare blind reuse, reset, and scoped revalidation before using neural proposals.

Related local tests: [X333](../runs/X333-dev-001/README.md) found compact cards reduced model cost but the lexical baseline won; [decision composition and on-job learning](decision-composition-and-on-job-learning.md) separates model reading from decision rules. The code lookup returned no indexed implementation or independent replication for the three sources; supplied artifacts have not been fetched.

## Ramulus: organize research by claim dependencies, not chronological reports

[Primary paper](https://arxiv.org/abs/2612.41435v1) · [Code and proof artifacts](https://github.com/MoGuanlin/Ramulus). Design: user-approved problem and explicit closure condition; each campaign has a persistent claim tree whose nodes hold evidence and status, fresh proposing/proving/refuting tasks, route checks every third node, and deterministic single writer enforcing campaign rules. Route chooser can abandon branches or open new ones; claims may depend on earlier routes. The first closing Delaunay campaign used 73 agent tasks/26 nodes, reusing three earlier established claims; second direct proof used 137/44. Authors report exact value ~1.5934986 versus prior 1.5932–1.5949, with numerical interval checks. An independent concurrent proof emerged; this lab has not checked the 300+ pages. Ten posed questions, four answered on first attempt, three passed all judge thresholds. CapCert finds or certifies impossible full-set retrieval under a fixed dense index; equal 64-byte/doc comparison on 1,670 QUEST multi-answer queries gave 23–26% reachable sets for 32D half precision vs 100% for 512D binary. Reachable does not mean actual query encoder achieves recall. One closed problem, and beginning/middle/closure on separate research questions; compared agents not equal compute.

**Next operating-model upgrade:** add a typed dependency view over existing immutable experiment/claim ledgers, not a new competing database. Each open question needs exact closure criteria, unresolved prerequisites, competing hypotheses, negative results, approved evidence, and a bounded route budget. Existing evidence IDs and independently checked run receipts are canonical; a reviewer proposal cannot mark a claim established. Falsification invalidates dependent claims; re-evaluate only affected routes. Test graph vs chronological summaries on a known theorem or software benchmark with hidden deliberate false claims, interrupted campaigns, conflicting branches and out-of-budget stops; require zero unsupported closure and measure accepted progress/compute. Use a separate exact solver or checker for closure. Cost and novelty assessment remain separate from proving the result.
