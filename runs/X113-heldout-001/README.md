# X113: LongMemEval evidence retrieval with local encoders

[Registered protocol](../../docs/longmemeval-evidence-retrieval-experiment.md) · [Summary](summary.json) · [Audit](audit.json) · [Repeat](repeat.json)

**The primary dense+lexical fusion gate fails: on this public slice, simple full-session BM25 already retrieves all evidence sessions for 17/18 questions at top5.** Full RRF and cascade12 tie it exactly (mean recall .9722, nDCG .9785, MRR 1.0). The cascade gate against full fusion passes, reducing actual key-encoding time 71.3% (21.342 → 6.130s) while matching recall and all-required coverage. That does not justify deploying an encoder where BM25 ties and costs less. MiniLM key-only top10 retrieves all evidence for 18/18 (one more question than lexical), but at top5 ties; need a harder/domain-disjoint slice and measure downstream use before adoption.

## Actual public test histories

18 answerable questions, six each knowledge-update, temporal-reasoning and multi-session from official cleaned small JSON (pinned MIT card), 883 session occurrences, 882 distinct question/session pairs, one duplicate ID ranked once; 40 positive evidence session IDs across questions. All source sessions retained; no gold-assisted retrieval or answer generation. User-side keys chunked by 96 words. Compare against all-role full-session baseline: a strong baseline sees more text than key-only arms, deliberate actual cost/coverage comparison. No private user data or raw dataset text committed.

| Method | k | Mean recall | All evidence /18 | nDCG | MRR | Hits |
|---|---:|---:|---:|---:|---:|---:|
| bm25-all | 5 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |
| bm25-all | 10 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |
| bm25-user | 5 | 0.9444 | 15 | 0.9545 | 1.0000 | 18 |
| bm25-user | 10 | 0.9722 | 17 | 0.9695 | 1.0000 | 18 |
| bm25-key | 5 | 0.9167 | 15 | 0.9148 | 0.9722 | 18 |
| bm25-key | 10 | 0.9444 | 15 | 0.9281 | 0.9722 | 18 |
| mini-prefix | 5 | 0.8472 | 13 | 0.8408 | 0.9167 | 17 |
| mini-prefix | 10 | 0.9167 | 15 | 0.8709 | 0.9259 | 18 |
| mini-key | 5 | 0.9722 | 17 | 0.9576 | 0.9722 | 18 |
| mini-key | 10 | 1.0000 | 18 | 0.9684 | 0.9722 | 18 |
| rrf-full | 5 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |
| rrf-full | 10 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |
| cascade12 | 5 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |
| cascade12 | 10 | 0.9722 | 17 | 0.9785 | 1.0000 | 18 |

## Cost

| Method | Retrieval s excluding common source prep | Cold attributed s | Median per-question retrieval s |
|---|---:|---:|---:|
| bm25-all | 0.6225 | 4.9368 | 0.03245 |
| bm25-user | 0.1484 | 4.4627 | 0.00700 |
| bm25-key | 0.1629 | 4.4772 | 0.00764 |
| mini-prefix | 4.4727 | 8.7870 | 0.25128 |
| mini-key | 21.5331 | 25.8474 | 1.13634 |
| rrf-full | 22.1563 | 26.4706 | 1.16681 |
| cascade12 | 6.9420 | 11.2563 | 0.38772 |

Common 277 MB source hash/load/prepare 4.314s charged once to each cold alternative; shared MiniLM setup 0.139s (23,026,053 checkpoint bytes) charged to each neural alternative. Full RRF includes full lexical and dense paths; cascade measured fresh 1,376 keys vs 4,817 full. Full key vector payload 7,398,912 B; cascade 2,113,536 B; prefix 1,356,288 B. BM25-all lower-bound index payload 4,148,181 summed bytes (Python object overhead excluded). MiniLM full keys: 249,964 input tokens, 125 truncated keys; cascade 83,135 tokens, 46 truncated; prefix 106,959 tokens, 270 truncated. Whole candidate 37.922s shell, peak 2,478,176 KiB (full source parse contributes). Audit 7.516s, repeat two questions 9.494s shell. No measured physical watts.

## Verification and boundaries

Independent auditor reconstructed 18 question IDs, all 883 occurrences/882 unique IDs, 4,817 full keys and 1,376 cascade keys, recomputed 14,757 scored values including BM25, raw vector dot products and fusion, ranked 126 method-question combinations, verified all retrieval metrics and rejected six deliberate corruptions. Repeat first two questions: full receipt rows, ranks, metrics and all eight embedding arrays bit-identical. No raw text, question or answer text, vectors or per-question ID list published.

The primary gate +.05 was unreachable at the achieved .9722 lexical recall on this small preselected public sample; retain the failure, do not retune threshold or sample. Official evidence sessions are retrieval labels, not proof that every session suffices or final answer is correct; there may be additional useful sessions beyond qrels. No abstention cases and no timestamp interpretation. Time-aware indexing and derived fact/version checking are separate next steps. No current-state or perfect memory claim; no Gemini/EmbeddingGemma2.

## Reproduce

Pinned [LongMemEval cleaned dataset](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/tree/98d7416c24c778c2fee6e6f3006e7a073259d48f) and X99 MiniLM asset manifest; Python 3.12, ONNX Runtime 1.24.3, tokenizers 0.22.2, NumPy 2.3.5, 4 ORT threads/1 BLAS. Verify SHA256 before running.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/longmemeval_evidence_retrieval.py LONGMEMEVAL_JSON ENCODER_ASSETS LOCAL_OUT
OPENBLAS_NUM_THREADS=1 python tools/longmemeval_evidence_retrieval_audit.py LONGMEMEVAL_JSON ENCODER_ASSETS LOCAL_OUT
```

Source paper [Wu et al., ICLR 2025](https://arxiv.org/abs/2410.10813), §5.3/Table 3 and §5.4, reviewed via alphaXiv primary text. They evaluate richer fact-derived keys and temporal queries; our compact non-learned keys and different cleaned subset are not direct replication.
