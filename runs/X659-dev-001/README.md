# X659: source-bound blind temporal-evidence review

[Protocol](../../docs/timeqa-blind-evidence.md) frozen in
987cef119ddf7ac662d505fa892eba25155d7053. Both exact source files verified;
all twelve fixed IDs and normalized document/question hashes matched.
Two label-excluding extraction processes returned identical bytes. Four
new and four previous regressions passed. A single reviewer inspected
date-bearing clauses, expanding to full context when needed, without
reading publisher target fields or offsets. Seven proposed spans and five
holds are frozen in [blind decisions](blind-decisions.json). Holds include
missing temporal support, ambiguous terminus, an intervening change of
operator, employment/residence confusion, and missing enrollment dates.
Proposed spans remain provisional: date resolution, implied continuation,
and role interpretation are not proved. All seven are normalized substrings
of their cited source sentences. Sentence indices are one-based under
`re.split(r"(?<=[.!?])\\s+", context)`; all documents have one source line.
Each support sentence is hashed verbatim. No imported text or answer
strings, and no reserve labels or model scores. Source-specific judgments
are not independent reviewer agreement.

Extraction only: 2.067 CPU s, 2.069 wall s, 173988 KiB peak child RSS;
download and reviewer time not included, not an end-to-end model efficiency
claim. Next freeze a separate comparison of publisher target sets and
character offsets against these exact frozen decisions, with no replacement
or reinterpretation. Then establish token budgets for actual loop inference.

    python3 -m tools.x659_timeqa_blind /tmp/x656 > /tmp/x656/blind.json
    python3 -m unittest tests.test_x659_timeqa_blind -v

Keep the local extraction outside the repository.
