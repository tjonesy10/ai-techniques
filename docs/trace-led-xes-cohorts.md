# X611 — document-disjoint chronological admission

X610 verified the official BPI 2019 archive shape and explicit purchase-document field. Before any next-event label generation or prediction, freeze a conservative partition solely from timestamps and purchase-document membership, using the same licensed source and pinned compressed/expanded identities as X608 and X610. No source rows or IDs are published.

For each document, aggregate the minimum and maximum UTC event instants across **all** its traces, count traces and events, and mark the document if any trace has a repeated instant or adjacent decrease. Whole-document quarantine rather than choosing an arbitrary order preserves label integrity; ties across distinct traces do not by themselves imply within-trace ambiguity. A missing/invalid timestamp, empty trace, invalid document ID or inconsistent census aborts. No activity labels are inspected beyond the existing X610 structural checks.

Compute two cuts before quarantine: UTC midnight of the day containing the document start at zero-based sorted index floor(0.6*N) and floor(0.8*N). Require distinct increasing cuts. Use half-open windows: fit (<first), repair ([first, second)), assessment (>=second); a document is eligible only if its full inclusive time range fits the same window. Quarantine whole documents with a tie or crossing, with tie reason taking precedence. Do not move cuts after seeing counts. No labels, fitting, predictions, thresholds tuned to recovery counts, or claims of hidden evaluation.

Six gates:
1. Exact pinned archive and full replay byte identity.
2. Strict X610 shape, exact prior census, complete document coverage.
3. All documents assigned once, exact trace/event conservation.
4. Every admitted document interval is entirely inside its window, no marked tie; independent interval classification agrees and every group has exactly one disposition.
5. Each admitted cohort has at least 1,000 documents; otherwise HOLD without adjusting cuts.
6. Canonical SHA-256 per cohort over sorted document fingerprints (32-byte each, no raw IDs exported), and second independently ordered accumulation agrees. Temporary archive removed. Report aggregate counts, UTC cut days and digests only; no label or source values exported.

Run dedicated synthetic regression tests for same-day boundary, cross-window document, same-instant offsets, reason precedence, accounting and deterministic order. One bounded HTTPS request, same host, 20 MB compressed/730 MB expanded, 180 CPU seconds/480 wall seconds. Stop on any failure. Assessment remains public development, no score; next fit/repair-only prefix acquisition must reproduce the membership hashes before any labels are generated.
