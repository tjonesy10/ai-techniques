# X610 — strict streaming BPI trace shape census

The prior [archive identity receipt](../runs/X608-dev-001/identity.json) admits bytes, not event shape or evaluation labels. The next step is to inspect only aggregate structure in the official publisher's BPI Challenge 2019 XES archive. No learned proposer or case-level outcome is scored.

Source: van Dongen, BPI Challenge 2019 (CC BY 4.0), [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1). Reuse the X607/X608 URL and exact compressed/expanded identities, including MD5 and SHA-256. One bounded HTTPS request; same-host redirects only; 20 MB compressed, 730 MB expanded, 180 CPU seconds and 480 seconds wall. Temporary archive deleted; no raw event values, IDs, timestamps, or labels published. The parser verifies the expanded identity before interpreting the XML, then independently hashes bytes during its streaming pass.

Use the frozen Expat parser. Reject DTDs, entities, processing instructions, unexpected namespaces, unexpected elements/parents, duplicate direct record attributes, malformed attributes and non-whitespace text. Cap depth at 12, traces at 300,000, events at 2 million, attributes at 20 million, direct record attributes at 128, events per trace at 20,000, attribute values at 65,536 characters, distinct event activities at 1,000. Count only recognized trace/event identity, timestamp and purchasing-document field coverage; hash values locally to count distinct IDs and activities. Require timezone-aware parsed timestamps; count repeated instants within traces and adjacent timestamp decreases as aggregate diagnostics, not label definitions or chronology repairs.

Six admission gates:
1. Exact compressed identity matches X608.
2. Exact expanded identity matches X608 before parsing.
3. Complete strict parse and replay byte count/hash match.
4. Publisher counts match 251,734 traces, 1,595,923 events, and 42 distinct activities.
5. All traces have distinct valid identities and are nonempty; all events have valid activity names and timezone-aware timestamps.
6. Scoped pass completed and temporary archive removed, only aggregates published; CPU within cap.

Separate group-readiness gate: all trace records explicitly contain a nonempty Purchasing Document string/int and there are exactly 76,349 distinct documents. Otherwise no train/evaluation split and no guessed document identifiers from trace names. If all six admission gates pass, mark ADMIT_SHAPE; otherwise HOLD. Even ADMIT_SHAPE confers no authority, label validity or generalization claim. A separate group-disjoint split and independent evaluation contract require new preregistration. Stop after any unknown shape, cap or failure; do not retrofit this parser or re-download during this frozen test.

Run four synthetic parser tests first; then `timeout 480s python3 tools/x610_xes_census.py`. Publish aggregate receipt and resource usage only. Record negative results unchanged.
