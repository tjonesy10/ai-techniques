# X657 — separate JSON Lines source diagnostic

X656 is retained as a failed array-contract experiment. Its both pinned
downloads matched the publisher Git blobs; strict array parsing stopped
at the second line. Test the distinct format hypothesis that the files
are one JSON object per line. Do not change source IDs, field type,
normalization, cohort assignment or acceptance thresholds from
[X656](timeqa-human-source-admission.md). Reverify both existing local
files before parsing, reject blank/malformed records and duplicate
object keys, require every idx/context/question projection to satisfy
the frozen typed projector, including unique IDs per mode. Census and
repeat the same aggregate projection and document-level partition;
at least 12 groups and 12 rows per mode per cohort. Four new synthetic
checks and the four original checks must pass. Record aggregate evidence
only, no target strings, reserve prompts or scores. At most 120 CPU
seconds per run. Separate failure if any field contract remains invalid;
do not repair or retune based on target values.
