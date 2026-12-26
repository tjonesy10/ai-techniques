# Schema-Mem: structured facts versus reliable facts

Primary source: Jiajun Zhu et al., *Schema-Mem: Structured and Evolving
Memory for Long-term Conversational Knowledge*, [arXiv:2612.03541v1](https://arxiv.org/abs/2612.03541v1),
2 December 2026. Reviewed extracted primary PDF (§3–4, Tables 1–4,
Figure 4, Appendix A/C Tables 5–6) through alphaXiv. Code lookup returned
no author/community implementation. All paper measurements below are
author-reported, not reproduced here.

## Mechanism and why it matters

The system stores both utterances and extracted proposition-level units,
each with timestamp, keywords and tags. New propositions retrieve related
old ones using combined BM25 and MiniLM embeddings (semantic weight .7);
an LLM jointly filters candidate links and consolidates new and existing
propositions. Queries read retrieved propositions, linked propositions and
original utterances. This is a useful separable memory architecture, not
an exact event ledger: LLM-based consolidation can rewrite old facts.
The paper's local small-model setting uses Qwen2.5-3B, SGLang, two RTX
4090 GPUs, k=5 for linking/update and k=10 for answer retrieval. GPT-4o-mini
uses k=15 for answer retrieval. Do not conflate the full system with the 3B
backbone or infer CPU/power behavior.

## Measured results and limitations

| Test (Table/figure) | Source-reported result | Scope |
|---|---|---|
| LoCoMo GPT-4o-mini, Table 3 | F1 44.24 full vs 40.91 without schema; 42.53 without fact extraction, 43.78 without links, 43.26 without links+update, 42.73 without link verification | Adversarial/unanswerable subset excluded, Appendix A |
| LongMemEval GPT-4o-mini, Tables 2–3 | Judge accuracy .66 full vs .60 best listed baseline (Zep), .40 without schema, .48 without extraction, .54 without link+update | 100 sampled five-session episodes, GPT-4o judge |
| LongMemEval Qwen2.5-3B, Table 2 | .16 full vs .14 direct, .14 A-Mem | Large residual failure despite better F1; not broadly reliable small-model memory |
| LoCoMo extraction audit, Figure 4 | 864/1000 supported; 91 elaborations, 19 context/speaker mix, 26 clearly unsupported facts | 136 unsupported propositions; one visibly harmful traced chain, not a causal guarantee |
| Intermediate link/update, Appendix C | Link correctness .94; update correctness .75, LLM-judged; before/after similarity .72 | LLM judge, not exact provenance; denominator not given in tables |

Paper reports 74.3% of unsupported schemas were not retrieved, 25% had no
identified answer effect, and one harmful chain. This is not evidence of
faithful storage or safe mutation, and error retrieval can change with later
questions. X290's declared version graph provides exact invalidation for
typed claims; X292 shows why exact span retrieval alone still cannot justify
a mutation. Combine source retention, candidate facts and explicit support
links, but require a reversible mutation record and independent semantic
admission. Keep unresolved proposals separate from confirmed world state.

## Cost boundary and break-even

Table 4 (GPT-4o-mini LoCoMo):

| Mean | A-Mem | Schema-Mem |
|---|---:|---:|
| Ingestion tokens per utterance | 1,953.99 | 3,061.30 |
| Ingestion calls | 2.00 | 2.71 |
| Ingestion time (s) | 11.25 | 22.48 |
| Response tokens per query | 10,341.29 | 4,584.85 |
| Response calls | 2.00 | 2.00 |
| Response time (s) | 3.18 | 2.75 |

Derived **workload-specific model**, not measured TCO: extra ingestion
1,107.31 tokens/utterance, saving 5,756.44 tokens/query; at equal token unit
cost and additive means, break-even Q/U ≥ 0.19236 (roughly one query per
5.2 utterances). Serial stage time difference +11.23 s/utterance and −0.43
s/query gives Q/U ≥ 26.12 for total stage-time break-even, if the measured
means sum and the tasks are sequential. Async ingestion changes
user-perceived latency, not necessarily total consumed compute. Token
types/prices, hardware utilization, parallel stages, stored bytes, setup and
accepted-answer denominators are not resolved by these measurements.
Do not translate into dollar cost, energy, or universal efficiency.

## Next proving-ground choice

Use source-anchored typed proposal admission first (X293/X294) before
an expensive LLM-based consolidation pass. Then compare append-only
evidence graph vs lossy content rewrite at fixed query/ingest ratio on
unseen multi-turn histories. Track stale facts, fabricated facts, valid
updates missed, wrong revisions, exact receipts, answer precision and
whole-system resource use; test unanswerable cases and deliberate later
queries that retrieve previously dormant bad facts. This is a proposed
experiment, not a reproduced approach.
