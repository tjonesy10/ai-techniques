# X672 — QASC fact-component cohort freeze: HOLD

[Protocol](../../docs/qasc-cohort-freeze.md) and implementation
were committed at ea6f60a1c89e55ef3c2bdaa1476937fc818ba703 before
running the partition. Pinned-source reconstruction matches X671's
756 eligible validation IDs exactly. Union-find and separate key-graph
traversal agree on 85 components (largest 45 rows). Manifest contains
12 qualification and 48 reserve representatives from distinct components,
696 unused rows, 480 unique prompt hashes and no source text or labels.
Maximum UTF-8 prompt size is 528 bytes; actual tokenizer length untested.
Eight of 12 qualification rows have unique literal proposals (ungraded).
No reserve decisions evaluated.

**Admission HOLD:** frozen verifier exited 1 with
`ValueError: manifest mismatch` on the persisted JSON. Independent
diagnostic regenerated identical file bytes; the only unequal in-memory
field after JSON deserialization is `group_sizes`, whose integer keys
serialize to strings. Canonical serialized comparison is identical.
Preserve the failed gate and do not proceed to model inference from this
unadmitted manifest. The six original synthetic regressions and five
source-admission regressions passed but missed the serialization boundary.

[Manifest](manifest.json), [timing](timing.json) (3.830 CPU s, 2.997 wall s,
155,088 KiB RSS excluding replay), [replay diagnostic](replay-diagnostic.json).
Next make a separately frozen correction of the receipt's key type,
add a disk round-trip and corruption regression, re-admit the unchanged
manifest with no new selection, and only then run actual model comparisons.
No labels, model scores, or releases.
