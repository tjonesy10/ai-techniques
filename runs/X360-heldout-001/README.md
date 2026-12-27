# X360: Explicit formal language adaptation

[Protocol](../../docs/explicit-language-semantics-adapter-protocol.md) · [Pinned source hashes](source-manifest.json) · [Report](report.json) · [Audit](audit.json) · [Pre-score correction](preflight-correction.md)

The same bounded C* interpreter evaluates 162 human-written source programs in three paired regimes from PLSemanticsBench. The adaptive arm reads only the changed program and its supplied formal K rule specification; a fixed arm ignores changes and uses conventional syntax/semantics. The original program and reference answer are used only for audit and scoring. Rules map directly into explicit typed operations; no model, source execution, general K solver or learned mapping.

| Regime | Arm | Exact full store | Emitted | Wrong emitted | Abstained | Interpreter CPU (s) |
|---|---|---:|---:|---:|---:|---:|
| KeywordObf | adapted | 162/162 | 162 | 0 | 0 | 0.04738 |
| KeywordObf | fixed | 0/162 | 0 | 0 | 162 | 0.00615 |
| KeywordSwap | adapted | 162/162 | 162 | 0 | 0 | 0.04590 |
| KeywordSwap | fixed | 4/162 | 158 | 154 | 4 | 0.04226 |
| Standard | adapted | 162/162 | 162 | 0 | 0 | 0.04551 |
| Standard | fixed | 162/162 | 162 | 0 | 0 | 0.04566 |

All 7/7 threshold checks passed (the paired per-regime coverage and gain conditions are listed separately). Extraction of the three shared specifications required 0.000638 CPU seconds; combined predicted interpreter CPU 0.138793s. Total measured score process excluding Parquet load and audit 0.3662s. Fixed semantics produced 154 wrong emitted stores when arithmetic/comparison/logical operators had changed, despite familiar spelling; explicit semantics reproduced all 486 source stores. Cross-formalism K/SOS reference and changed source programs agree on all 486 rows, and normalized token sequences matched original source programs 486/486. Replay verified full row/store/mapping receipts and rejected separately corrupted mapping and row records.

**Scope:** only 162 underlying programs, three shared specifications and hand-selected formal rule patterns for a limited grammar, not 486 independent programs or arbitrary language learning. Mutations deliberately preserve behavior under a corresponding token substitution; full-source match measures rule-following, not discovery of hidden causal structure. Training exposure unknown. Neither runtime nor source labels are independently a universal correctness proof. No LLM inference, no authorization to execute arbitrary code, no paid compute, no energy measurement.
