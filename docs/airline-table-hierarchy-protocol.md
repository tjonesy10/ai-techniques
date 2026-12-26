# X193: independently labeled airline lookup and structural retrieval

Source: Katsis et al., [AIT-QA](https://arxiv.org/abs/2106.12944v1), [author dataset](https://github.com/IBM/AITQA/tree/0efa4da837884479754f76c31202bd27142c2406) (CDLA-Sharing-1.0; local analysis, aggregate results only). Paper reports 515 questions, 116 tables; released files have 515 questions, 113 unique tables. No model training, parameter selection, or prior prediction on these questions. Published paper §3–4 reports 51.84% best row-column intersection answer accuracy with a partial transpose, chosen among three table transforms; do not directly compare our narrower coordinate metrics to that number. Authors describe annotator cell selection; released questions supply answer strings rather than coordinates, so unique cell mappings remain inferred.

## Census and source eligibility

Use all source rows. Validate ID uniqueness and known table references. Header-shape preflight found 18 of 113 tables have no row headers (valid absent field: treat all row paths as empty); 3 have nonempty row/header or column/header dimension mismatches. Abstain on mismatched tables, include their questions in all-census accuracy; do not infer missing alignments. Treat supplied lists of header strings as ordered paths, original body coordinates fixed, nonempty body cells only as candidates. No answer strings, metadata, or hierarchy-needed label in features. Use NFKC Unicode normalization, casefold and collapsed whitespace for answer/evidence matching only, no punctuation/numeric rewriting. For single answer with exactly one matching candidate define inferred source coordinate; absent, multiple matching cells, multi-answer, empty answer, or shape error separate. For answer retrieval, all distinct nonempty normalized answer strings must be represented among selected cells (top1,3,5); duplicate locations can match answer values but not uniquely establish provenance. All-census denominator 515 with malformed tables and unmappable answers counted as failures. Report unique eligible coordinate metrics separately, not answer or source truth for ambiguous cases.

## Fixed ranking arms

All rank the same nonempty body coordinates in each valid table; deterministic row/column tie-break, no calibration. Same stopwords/tokenizer and BM25 k1=1.5, b=.75 as X174. Each representation is a UTF-8 source evidence string constructed from the body cell and header(s), separated with ' | ' (including blank paths as empty fields). Count actual encoded evidence bytes in each top1/3/5 selection; no model tokens/watts claim.

- Leaf: last row and last column header components plus value; missing row path empty.
- Full: entire row and column paths joined by spaces plus value.
- Axis: separately BM25 score full row, full column and value against their respective per-cell corpora; normalize each by its maximum score across the table (zero if all zero); sum row + column + 0.25 * value. Return the same full evidence as full arm.
- Row context: full evidence plus all other cells in the same row with their complete column labels, in original order. (No external table metadata.) Return the expanded evidence.
- Adaptive: use row context iff the row_header array is empty; full path otherwise (no gold). This is a policy choice not trained on test.

Primary adaptive vs leaf at top1: at least +5pp exact inferred coordinate coverage and <=1.5x selected UTF-8 bytes across the **same full question census**. Secondary full vs leaf on declared hierarchy-required subset; adaptive vs leaf all-census complete answer retrieval top3 at least +5pp; compare all arms and all k, but no substitution into primary. Report malformed/absent/ambiguous/multi-answer census, question type and hierarchy subgroups, paraphrase group all/any consistency. Report rank times, per-arm including construction/score, shared parse, and cost per matched outcome; actual local wall/RSS only, no human/API costs, no inference runtime claims. 240s/3GiB per run.

## Audit

Independent adapter rebuilds candidate coordinates, evidence strings, token scores, rank/ties and byte costs, independently matches raw answer strings, and checks full test census and all top k results. Six deliberate corrupted receipt controls (wrong ID, rank coordinate/order, altered score, evidence byte count, selected answer/coordinate metric) must be rejected; second run byte-identical. No raw source examples/answer strings or individual receipts in published repo. Source data and license hashes pinned. Negative results retained. No power measurement.
