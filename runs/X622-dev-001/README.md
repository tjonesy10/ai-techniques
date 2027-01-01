# X622 — one calendar candidate, timezone still unqualified

[Protocol](../../docs/order-log-calendar-ambiguity.md) frozen in `ee63e9105f3a6b80d08adf7b5ab0fda561629caa` before measurement. [Aggregate receipt](receipt.json).

All six diagnostic gates pass. Exact pinned bytes, 63,836 rows, 10,000 cases, eight activities. The predeclared month-first grammar parses all 127,672 timestamps and has zero reversed intervals, whereas day-first parses only 50,536 timestamps (25,267 complete intervals). There are 77,136 month-only fields, 46,309 ambiguous-but-different fields and 4,227 coincident fields. No day-only or unsupported values. This identifies one globally consistent candidate, not proof of publisher intent: no individual date was guessed, and timezone is still unqualified. Source remains **HOLD**; X620's failed ISO admission remains unchanged. BPI reserve untouched; no labels, scores, inference, or raw fields published.

Measured 1.657 CPU s, 11.823 wall s, 55,104 KiB peak RSS. Five synthetic regressions passed, exact aggregate replay; same implementation, not independent verification. No power claim.

Next: inspect publisher XES file metadata only, pin size/checksum and explicitly freeze projection/time semantics before fetching it. Compare the exact same-log representation, not an independent outcome benchmark. Confirm calendar, timezone semantics, case/activity/interval identity and duplicates/ties before source admission; if XES cannot resolve timezone, avoid UTC or cross-log time claims.
