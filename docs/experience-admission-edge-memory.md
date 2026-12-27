# Experience admission, edge memory, and learning plasticity

Primary paper review, 2026-12-27. These are author-reported results, not local experiments.

## HandyMem: A Live Conversational Memory System for Edge Devices

[Primary paper](https://arxiv.org/abs/2612.39825v1), Tables 4–5, 12, Figure 3, Limitations and Appendix A. LLM-free raw-turn memory with rule-based dates and reranker: Timestamped raw turns and retrieval query → Reranked chronological evidence for small reader.

LoCoMo 940 questions, 1.7B reader, 2300 evidence tokens: HandyMem 52.66%, core 52.34%, Mem0 8B writer 50.32%, plain RAG 44.79%. Plain RAG date normalization 45.5 to 52.4 in same-date-line rerun; core comparable to full. Device-time model 37 s vs 51 s core and 535 s Mem0-8B with date resolver and up to 100 reasoning tokens; not directly measured end-to-end.

**Limits:** Earlier version exposed to test splits, five test histories, English-only rules, judgment noise; noninferiority vs Mem0 8B with dates on REALTALK unresolved, 4B reader Mem0 ahead. Phone cost scenario models write replay and some iPhone runs use laptop. No lab power measurement.

**Candidate experiment:** Add date normalization to frozen lexical retrieval with independent temporal labels; compare recall, answer quality and cost at equal evidence cap.

## Continual Learning Without Forgetting? An Empirical Study of Optimizer Choice

[Primary paper](https://arxiv.org/abs/2612.38495v1), Section 2, Table 1, Section 3. Compare orthogonalized optimizers at matched learning strength: Frozen 3B Llama and LoRA adapters, domain sequences → Specialist or merged adapter, adaptation and retention scores.

Rank32 legal AdamW reduced loss 0.431 nats and lost 9.3 OOD points, Whole Muon reduced loss 0.126 and lost 0.9. Across 36 specialists Spearman -0.92 direct. Three-domain independent adapter merging retained general scores better in all 24 comparisons; merged adapter has rank 3r.

**Limits:** Shared LR 1e-5 and 313 steps/domain, training seed 42 only; not matched adaptation. Bootstrap items not training variance. Merges increase effective rank, format extraction confounds retention.

**Candidate experiment:** Compare replay and split adapters at equivalent held-out new-task quality, matched rank/bytes and measured update cost; score parsing separately.

## RCA: Verify Agent Experience Before It Becomes Memory

[Primary paper](https://www.alphaxiv.org/abs/2612.rca-agent-experience-admission), Sections 3–5, Table 2, Figure 7. Context-bound independent admission of agent episodes: Canonical episode, protected digest, task/tool version and replay → Eligible evidence or reason-coded quarantine.

RCA admits 0/130 vs replay-only 28/130 corruptions, 4/67 vs19/67 and 4/55 vs16/55 in distinct panels; 155/155 clean retained first. Matched 64-task learning: attacked RCA43/64 vs raw53/64, replay52/64, proof-clean60/64, parent50/64. 118 examples and 30 replay per arm, input token gap 2.32%.

**Limits:** Trusted verifier/reference, controlled offline replay only; residual duplicate amplification and unexplained later rejection denominator. Digest alone not authentication. Failed promotion, no general procedure induction or migration.

**Candidate experiment:** Equalize useful feedback exposure and distinguish rejected true experiences from invalid ones. Independently evaluate transfer after schema and permission changes.

## Lambda Meta Genesis: A Self-Programming Agent Framework with Scoped Procedural Memory

[Primary paper](https://arxiv.org/abs/2612.40671v1), Section II, Section V Tables I–V. Scoped callable procedure lifecycle: Session, project, root scopes with programs and explicit workflow ports → Applicable retrieved skill or bounded revised workflow.

Memory Continuation reaches 670/757 across 4 LoCoMo histories, compared with full-history only on conv-26: 178/199 vs146/199. LongMemEval-S 456/500 vs447/500; preferences 17/30.

**Limits:** Question answering is not procedural transfer, execution safety or permission validation; no measured equal-budget comparison of skill promotion. LoCoMo matched baseline only one history.

**Candidate experiment:** Compare ephemeral skills, project-scoped skills and verified promotion on unseen changed tools and unrelated projects; test scope, revision, invalid proposals.

## Agent-Venus: Advancing the Capability–Safety Frontier in Efficient Agentic Intelligence

[Primary paper](https://arxiv.org/abs/2612.39625v1), Figure 1, Sections 2–4, 5.5 and conclusion. Matched executable capability and authorization counterfactuals: Resettable environments, costly successes, failures, and paired authorized/risk controls → Process-audited traces and jointly post-trained agent.

35B total/3B active behavioral safety aggregate 81.6 vs backbone 77.7; 125B/6B 85.6. 35B content safety 75.8 vs backbone 60.3 under author reproduction. Both improve or match accuracy across 16 matched-harness tests, reduce tokens on 11/16 and 12/16 respectively.

**Limits:** Author evaluations and post-training on accelerator superpods; active params not full RAM. Token counts not total system time/power. Safety aggregates do not prove universally authorized execution; training cost not isolated by mechanism.

**Candidate experiment:** Use matched clean, insufficient-authority and authorized counterfactuals in local mock tasks; evaluate independent final effects and safe subtask completion before any learned update.

## Combined research direction

Preserve exact raw evidence; keep retrieval, admission, authority and verified execution separate. Cheap date-aware indexing may reduce writer cost, and scoped callable skills may cut repeated planning. Retention without adaptation and clean admission without transfer are insufficient. Compare the simple baseline against these additions one at a time, then combine only if each pays for itself on independent tasks. No local power measurements or commercial compute.
