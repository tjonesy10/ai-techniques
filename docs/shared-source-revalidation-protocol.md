# X553: affected-set revalidation on dialogue timelines

Use publisher MultiWOZ 2.2 dev/dialogues_002.json at commit
fe0c8e65cfcd8462bd33c86e35f21addc84ca82b, Git blob
90e368c50db6bb8d6fbec2fa396e71396ca5a3f7 (10,708,830 bytes).
Exclude any dialogue ID or exact complete utterance sequence overlapping
X551's pinned dev/dialogues_001.json and test/dialogues_001.json and
test/dialogues_002.json, and within-cohort duplicates (exclude all members
of duplicate groups). No selective exclusion by outcome. Process all
remaining dialogues, preserving user-turn order within each.

Use prior publisher-annotated service state to locate annotated taxi
copy_from targets (departure, destination, arriveby, leaveat). A fixture
confirmation is eligible only when the prior source slot has exactly one
nonempty string and it matches one of the annotation's values and current
target state. Otherwise hold; literal annotations never authorize copy.
No inference of intent; no real tool action. Maintain shared source slots
within a dialogue. A changed or removed slot creates a new revision; an
unchanged observation does not. Record only identities and digests. Each
eligible copy creates two separately scoped tasks in snapshot and refresh
mode; prior source value is explicitly selected in each. Source revisions
occur *after* the turn's copy confirmations. Do not silently reconfirm
later. Duplicated modes are fixture obligations, not two actual user requests.

Compare full revalidation of all active obligations within each dialogue
after each user turn (including newly confirmed tasks) versus a reverse
source-to-task index selecting only new tasks and tasks referencing changed
slots. Compare all task dispositions, including unchanged cached values.
Snapshot holds historical value; refresh holds on any later revision.
At the end of each dialogue revoke and restore the first confirmed source,
then revoke and restore the first confirmed target with a different source
if one exists, otherwise before source revocation; restoring does not revive
approval. Every lookup is checked with X552 exact eligibility, not a
permission decision from the index. The index is a process-local scheduling
hint; under single-writer event ordering, restart or unknown event requires
full reconstruction. Test recovery by dropping index/cache midway through
each eligible dialogue (after first confirmation) and rebuilding from exact
SQLite approval/offer records. This is process-local state loss, not an OS
exit or concurrent-writer test.

Run both arms in fresh SQLite databases, both dialogue orders. Use an
independent pure-state replay from original annotations, not runtime
outputs, to check source identities, revisions, literal/missing holds,
snapshot/current/historical/held dispositions on every event and final
counts. Six integrity gates: pins/exclusions accounted; all annotations
accounted without copy authorization on unsupported/literal cases; all
confirmed identities and current/historical states match independent replay;
all refresh/source/target invalidations and restorations match; both arms
and both orders match; forced volatile-state recovery matches direct scan.
Record natural shared-source fanout separately from duplicated modes and
synthetic revocations; no power, intent inference or production autonomy
claim. Separate economic gate: indexed arm must reduce total measured CPU
by >=20% in both orders and preserve all exact decisions, not merely reduce
eligibility calls. Count setup, confirmation, rendering of every disposition,
index maintenance and SQLite bytes. If no natural shared-source fanout or
no natural revisions after approval, report limitation rather than
manufacturing a positive result.
