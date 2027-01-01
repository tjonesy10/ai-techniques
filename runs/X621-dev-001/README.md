# X621 — exact source rejection isolated to timestamp grammar

[Protocol](../../docs/order-log-parser-diagnostic.md) frozen in `0c2c90a32771906daceba48a392990b481c423a9` before source access. [Aggregate receipt](receipt.json).

All six diagnostic gates pass. Exact pinned CSV identity, all 63,836 records rectangular, no blank case or unrecognized activity errors. Every start and end timestamp (127,672 fields) is rejected by the X620 ISO-only parser; every field belongs to the **day-or-month-first date/time shape**. The original failure reproduced at the first record. This is a format incompatibility, not evidence of invalid calendar values. No timestamp values were published, parsed with an alternative grammar, or used as observations. No source admission, model score or partition.

Measured 1.090 CPU s, 8.771 wall s and 54,684 KiB peak RSS. Four diagnostic tests passed; same-code aggregate replay exact. No independence or power claim.

## Next

A timestamp adapter must not silently choose day-first or month-first. Freeze exact allowed date separators, time syntax and candidate calendar interpretations; count invalid and ambiguous cases under each; require unique support across the source or documented source convention. Prefer an independent representation check against the publisher's same-source XES version (metadata and exact file identity first; not a separate benchmark). Verify matching case/activity/start/end projected multiset without emitting records, timezone semantics, projected duplicates and completion ties. If ordering is not uniquely justified, retain HOLD. Do not recategorize X620 as successful or expose any BPI assessment.
