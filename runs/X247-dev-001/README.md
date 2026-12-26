# X247: persistent, attested current and historical world-model state

**6/6 gates passed.** Integrated prior mechanisms into an actual durable local lifecycle: public structured source → independent scope and as-of census → attested complete-inventory projections → atomic current authority → independently verified publication receipt → historical retrieval. This is a deliberately bounded world-model component, not a general-purpose agent. Same X243–X246 source snapshots and actual reported filing observations; development reuse, no untouched quality split. No live SEC update or external action.

A stable economic task key (entity + fiscal period + requested roles + query mode) is separate from the exact source evidence revision. A new cutoff can verify the same leaf or select a different accession; a changed valid scope must be reattested and published, a missing scope holds. Current receipt must be tied to the active complete source digest; historical receipts remain immutable.

| Clean three-horizon schedule (32 tasks ×3) | Count |
|---|---:|
| Independently attested cutoff scopes / history rows | 96 |
| Final verified at their own cutoff | 68 |
| Final held for incomplete scope | 28 |
| Intermediate pending new valid publication | 60 |
| Intermediate verified unchanged leaf | 8 |
| Unique published revision receipts | 60 |
| Old verified candidates usable as current after transition | 8 |
| Old candidates retained as historical only, not current | 55 |

The final cutoff contains 5 verified and 27 held tasks. A cache-first counterfactual produces 35 valid, 58 invalid, 2 correct holds and one false hold across the 96 cutoffs. Overwrite-only latest state would preserve just the five final valid revision receipts, losing 55 distinct historical valid revisions. These are explicit counterfactuals, not executed external actions. This protocol can return historical receipts without claiming present validity or re-executing effects.

## Actual persistence and independent evidence

Clean plus ten fault schedules: six actual child exits before/after each stage's root transaction, four before/after new publication in stages 1/2. 11 separate SQLite databases, all reached identical exact current/history state; 1,056 final cutoff/history checkpoints, 748 verified and 308 held, 660 distinct publication receipts across schedules, 605 old historical-only calls and 88 current reuse calls, 33 root transitions. Replayed transition IDs and old evidence cannot duplicate rows; stale generation and forged-root attempts rejected. Independent raw-source SQL attested all 96 scope sets and registry roots **before** candidate publication. Independent state oracle compared before/intermediate/after snapshots at 99 stage boundaries (32 task slots each after apply), checked cut states, actual final DBs and all historical receipt availability. Six deliberately corrupted state/audit records rejected; repeat receipt digest identical. [Aggregate summary](summary.json).

Prepare full source and projections 1.100 s, independently attest 0.925 s, run 11 schedules ~0.802 s wall (0.761 parent CPU +0.040 exited-child CPU; parent peak RSS 29,720 KiB). 1,216,512 bytes across 11 SQLite DBs. Envelope content 270,005 serialized bytes across cutoffs and 245,182 bytes for 88 unique projections: logical dedup saves 9.19%, not a measured physical DB compression ratio. Download, final independent history audit and repeat excluded from candidate timing; whole-system power not measured.

## Limits and next question

No natural-language intent interpretation, real-world financial advice, live publisher authenticity or proof of external effects. Root authority is explicitly simulated trusted local registry, revalidated from raw snapshots; cutoff filtering is retrospective. The data is already structured, and a true unknown field or changing request must be resolved outside this exact subsystem. Next connect the contract to an independent text/structured request selection benchmark, with scope ambiguity and revision alternatives, while preserving the verified exact subsystem. See [protocol](../../docs/sec-persistent-current-history-protocol.md) and [X246](../X246-dev-001/README.md).
