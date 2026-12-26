# X293: actual small-model proposals with and without a current-state ledger

X291's Inkling gate passed with a supplied gold span; X292's learned span
and slot proposer covered 288/351 supported mutations, but no confidence
threshold qualified. Test whether actual Dory2.0-4B and Inkling 2 Mini can
turn **automatically proposed** source-grounded candidates into selective
memory mutation proposals, and whether prior typed state reduces mistakes.
No actual writes, tools, or authority.

Original SGD publisher pin e852981ae34990f4358979625854259302feaa78, CC BY-SA
4.0; use untouched test shards 007–009 (file hashes pinned in code), disjoint
from X291/X292 test shards. Unchanged X292 train/cal split and implementation;
refit on training only, require serialized scorer SHA256
fe87aed188dd5f9e95b9d6ea1f8054543950fd74f713674236c2e4e4e2164c25.
Do not tune on X292 test. Use X292 label definition and known active
service/intent. "HOLD" is every case outside the one literal noncategorical
change contract, not proof of no state change.

Pre-admit cases with at least three structural slot-span candidates, and
bounded text such that prompt upper bound (UTF-8 bytes) fits:
user + preceding assistant + prior state render + comma-separated intent
field names + 3*(user + max noncategorical field+description bytes + 20)
+420 < 1800. No model score or gold option membership enters admission.
Choose eight supported, four unchanged and four unsupported changing cases,
in that order, by ascending SHA256("x293-case:"+dialogueID+"|"+turnIndex),
at most one turn per dialogue across all strata. Abort if insufficient.
This stratified development subset is not the natural distribution.

For each case produce exactly three different slot/span candidates: X292
factorized top proposal plus next two distinct pairs ranked by descending
rounded joint score, stable offsets and field name. No gold injection.
Add HOLD as fourth. All models receive identical candidate descriptors
and values rendered from exact source slices, known service/intent and
all intent field names, preceding assistant and latest user utterance.
The state arm additionally receives publisher-annotated previous user state
for that service (oracle correct prior ledger, not a learned state).
Missing prior entries are unknown, not false. Control arm has no prior
state. No model sees gold state diff. Fixed deterministic prompt order by
hash ("x293-order:"+key+":"+JSON candidate) and exact reversal. 16 cases
× 2 arms × 2 orders = 64 actual forwards/model, pinned Dory1, Inkling3,
512 context, six threads, 900s/model. First-token restricted choices A–D;
retain raw token compliance, all model receipts and resource totals.

Compare always HOLD, factorized always propose, deterministic
same-value rejection (hold if proposed value casefold equals any previous
value for that slot), model per-order exact, and model agreement policy.
Agreement releases a mutation only when both restricted choices match
the same non-HOLD candidate; otherwise holds. A non-supported case
requires hold; a supported case needs exact slot and span. A model agreement
is not independent authority. Primary state-arm gate per model: at least
6/8 supported correct releases, zero wrong releases on all 16, >=2 net
correct decisions over no-state with <=1 regression, and >=2 more correct
decisions than best zero-wrong among the three non-model controls.
Report explicit both-order HOLD, disagreements, source candidate ceiling,
paired gains/losses, per-stratum correct/wrong/hold, raw invalid, CPU/wall,
tokens, process RSS; no general inference or paid/power claim.

Independent audit joins source history backwards, checks fresh dialogue
disjointness, repeat refit/pool and source prompt hashes, verifies source
label and option permutations, reconstruction of all receipts and exact
agreement decisions, malformed controls. No raw source text, exact values
or trained weights published. Source-derived metadata follows CC BY-SA 4.0.
