# X657 — TimeQA human-paraphrased context groups qualified

[Frozen protocol](../../docs/timeqa-jsonl-admission.md) at
29ffb4bac9b8c109e590dec829978986fea85713; original X656 array failure
retained. The publisher's BigBird/main.py confirms line-wise JSON load.
Both pinned files match and strict JSON Lines projection passes all five
gates. [Aggregate receipt](receipt.json), [timing](timing.json).

| Census | Easy | Hard |
| --- | ---: | ---: |
| Unique row IDs | 989 | 989 |
| Distinct normalized documents | 257 | 257 |
| Distinct document/question pairs | 987 | 988 |
| Four-digit year literal | 983 | 906 |
| Qualification rows | 532 | 532 |
| Reserve rows | 457 | 457 |

The two modes share all 257 normalized documents and 104 exact
document/question pairs. They must not be regarded as independent
samples. The hash partition keeps 138 context groups in qualification
and 119 in reserve, with no exact normalized context overlap; this is
not an entity or semantic deduplication guarantee. Contexts reach 10,855
whitespace words, so truncation or oracle evidence extraction must not
be silently equated with full-context performance.

Eight synthetic tests passed, including duplicate/malformed records,
source mutations, wrong shape, target perturbation and context grouping.
Two actual process runs give byte-identical receipts, 1.499 and 1.157
CPU s, 1.500 and 1.158 wall s, 148,632 KiB child high-water RSS. Replay
uses the same implementation, not independent semantic verification.
Targets were present in parsed source objects but not used in projection
or selection; no reserve prompts, inference, or target strings published.
The public source may be in model pretraining.

Next freeze a qualification-only panel with one question per document
and a fixed length budget, explicitly handling duplicate questions and
unanswerable cases. Independently check temporal evidence and label
alignment before running pinned Dory depths, with exact date/context
baseline and both answer orders if using a separate multiple-choice
diagnostic. Do not tune on the 119 reserve groups.
