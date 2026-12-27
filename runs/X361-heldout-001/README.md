# X361: Frozen formal language adaptation transfer

[Protocol](../../docs/frozen-language-semantics-transfer-protocol.md) · [Source hashes and frozen module hash](source-manifest.json) · [Report](report.json) · [Audit](audit.json) · [Posthoc reference discrepancies](posthoc-reference-disagreement.json)

No changes to the X360 interpreter, mappings, grammar or resource bounds. Evaluate all 165 translated and 165 fuzzer-generated source filenames, three regimes each, alongside paired conventional-syntax baseline. No cross-cohort exact program or filename overlap with X360 or each other; translated has 158 distinct program byte sequences under 165 filenames, fuzzed 165 distinct. Predictions never read source labels or original program.

| Cohort | Regime | Arm | Exact full store | Emitted | Wrong emitted | Abstained | Interpreter CPU s |
|---|---|---|---:|---:|---:|---:|---:|
| fuzzer | KeywordObf | adapted | 3/165 | 3 | 0 | 162 | 0.0718 |
| fuzzer | KeywordObf | fixed | 0/165 | 0 | 0 | 165 | 0.0056 |
| fuzzer | KeywordSwap | adapted | 3/165 | 3 | 0 | 162 | 0.0657 |
| fuzzer | KeywordSwap | fixed | 0/165 | 0 | 0 | 165 | 0.0624 |
| fuzzer | Standard | adapted | 3/165 | 3 | 0 | 162 | 0.0683 |
| fuzzer | Standard | fixed | 3/165 | 3 | 0 | 162 | 0.0641 |
| translated | KeywordObf | adapted | 155/165 | 155 | 0 | 10 | 0.2568 |
| translated | KeywordObf | fixed | 1/165 | 1 | 0 | 164 | 0.0219 |
| translated | KeywordSwap | adapted | 155/165 | 155 | 0 | 10 | 0.2186 |
| translated | KeywordSwap | fixed | 5/165 | 154 | 149 | 11 | 0.1307 |
| translated | Standard | adapted | 153/165 | 155 | 2 | 10 | 0.3114 |
| translated | Standard | fixed | 153/165 | 155 | 2 | 10 | 0.2662 |

Overall 8/17 gates passed; coverage is not sufficient on large fuzzed programs. Translated adaptive correct 463/495 vs fixed 159/495, with 30 abstentions (integer magnitude) and two wrong reference matches. On swapped/obfuscated translated inputs, adaptive 155/165 each vs fixed 5/165 and 1/165, respectively. In all three fuzzer regimes only 3/165 were emitted: 130 programs exceeded the frozen character bound and 32 exceeded token bound. These 9 outputs matched source, but support is too low to pass gates. No limits changed post-reveal.

Posthoc audit found two translated standard reference stores (pgm_400.imp and pgm_420.imp) differ from both corresponding altered-regime reference stores, despite matching canonical program tokens across those variants. The frozen interpreter returned the same store across all three variants for each; both changed reference stores agreed with it. This is evidence of reference inconsistency, not sufficient proof that a particular label is wrong. Keep both standard disagreements in primary scoring. All 990 K/SOS paired labels and program strings agreed (the source may share labels), while normalized source tokens were equal for 504 rows and abstained for 486 because of length/token bounds; no unequal normalized sequences in admitted rows. Receipt replay and corrupt row rejection verified. Score CPU 2.5895s excluding Parquet load and audit. Extraction CPU 0.000965s.

The full row receipts are in 15 contiguous compact JSON chunks, rows-01.json through rows-15.json, in original order. To reproduce the frozen audit, concatenate arrays in order and write sorted-key UTF-8 JSON with indent=2 and trailing newline as rows.json; copy report.json and source-audit.json to that directory. No external source code execution, training, paid compute or energy measurement.

**Interpretation:** An explicit formal rule adapter transfers over familiar grammar even under arbitrary symbol replacement, but its operating envelope must be measured: correct abstention can dominate. Three reused formal specifications, source-generated programs, paired transformations, unknown model exposure. These are not arbitrary natural-language rule-learning or thought experiments.
