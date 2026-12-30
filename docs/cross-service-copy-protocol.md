# X551: explicit reference handoffs between dialogue obligations

X549/X550 found that a grammar-constrained generator can select one label
consistently while binding the wrong entity. This next W1 slice changes the
task: a taxi request may refer to the result of an earlier restaurant, hotel,
attraction, or train obligation. Preserve the source slot identity rather
than copying a bare value. The [MultiWOZ 2.2 paper](https://aclanthology.org/2020.nlp4convai-1.13/)
and [publisher data format](https://github.com/budzianowski/multiwoz/blob/fe0c8e65cfcd8462bd33c86e35f21addc84ca82b/data/MultiWOZ_2.2/README.md)
explicitly annotate cross-slot `copy_from` references and literal spans.
The publisher derives these annotations on human role-play dialogues; these
are not actual booking permissions, perfect semantic labels or live feedback.

Freeze the original Git commit fe0c8e65cfcd8462bd33c86e35f21addc84ca82b
(MIT repository license), dev dialogues_001.json SHA256
e7ddb563e4da5766ea820cc826dead77e7ca219c19b761e218d62d9c999a252e.
Dev has 512 dialogues and 95 taxi copy annotations all with at least one
matching prior state value under a permissive cumulative map. Do not use
any heldout dialogue to change grammar, priority or thresholds. Heldout is
both official test shards, Git blob identifiers
fd420005cc9dc259892f541b001d9d48608bd38d and
8ce97bc17acc3d1105d92d8d936520b8c93892ba respectively. Verify raw Git blob
hashes; exclude any test dialogue ID or exact utterance-sequence digest
present in the one dev shard; fail the split gate on overlap or duplicates.

Conditional task: evaluation supplies only which taxi slot (departure,
destination, arriveby, leaveat) is being updated at this turn. The proposer
receives prior publisher-labeled states and current user utterance, not the
current state, span, copy flag or correct source identity. This is a
source-reference qualification with oracle previous state, not end-to-end
dialogue state tracking. All annotated taxi copies and literal spans in
these four slots are scored. Exclude unrecognized annotation forms with
counts; validate literal offsets and copy values against current labeled
state separately. Do not silently drop inconsistent records.

Candidate catalog: last prior user frame per service, taking all its
nonempty list-valued slots except the exact target. Keep target type fixed:
place slots accept restaurant/hotel/attraction name and train/bus/taxi
departure/destination; time slots accept restaurant-booktime,
train-arriveby/leaveat, bus-leaveat, taxi-arriveby/leaveat. Candidate identity
includes slot, latest confirming user turn and sorted distinct value strings.
Recency ranking: descending last confirming turn, lexical slot tie-break.
Cue ranking: same catalog, put candidates with a domain-specific directional
cue in the current utterance first, then same recency. For departure:
from/leave/leaving/pick up (from)/depart (from); destination: to/for/head to/
go to/back to/arrive at; allow up to three intervening words. Alias tokens:
hotel/guest house/guesthouse; restaurant; attraction/museum/college/park;
train/station; bus; taxi. For time: any such domain alias, no directional
test. Do not match actual value text or score by current slot content.
Use first two distinct slot candidates for each short clarification menu,
always include a new-value/other option. Also compare full catalog plus
other, and recency top-one as a forced-copy diagnostic. Never automatically
authorize even if singleton; a literal-span reference must choose other.
For copy cases a menu is adequate only if it includes annotated source
slot and at least one identical value in prior state. Missing or conflicting
source values are separate unresolved cases, not successful oracle choices.
No actual clarification replies exist for this task; oracle choice is
simulated, not a user decision. Wrong first candidates are proposal errors.

Metrics: exact copy source+value recall top1/top2/full, mean exposed slots,
literal cases with nonempty candidate menus, equal-value wrong-source
collisions, missing source and value conflicts, end-to-end receipt hashes,
full elapsed/CPU per arm including build/rank and serialization. Record
all labels, hashes, slots, typed addresses and decisions, not raw utterances
or personal details. Independent auditor loads pinned sources and computes
latest prior service state by reverse scan, checks all candidate identities,
gold compatibility and exact menu membership; replays reversed dialogue
order with identical sorted trace digest. No model generation, booking,
network action, or energy measurement. This establishes candidate acquisition
for a later revision-bound explicit confirmation adapter.

Six integrity gates: both file pins and dev identity disjoint; every
recognized annotation from all test dialogues recorded exactly once; literal
offset checks/no hidden exclusions and copy-state consistency; independent
candidate catalog/rank/gold agreement (every case); ordered and reversed
replay match; actual nonempty copy and literal cohorts with both arms and
resource accounting. A failed annotation check is a failed gate, not a
reason to change the source. Separate adoption for a *proposal menu only*:
full correct-copy coverage >=95%, cue top2 >=85% and >=5 percentage points
over recency top2, average <=2 exposed source slots, no autonomous releases.
Report all gates even if adoption false; candidate coverage does not
establish user intent or semantic authority.
