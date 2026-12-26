# X291: route a verified text span into one typed memory slot

After X289's failed lexical source transfer and the justification-ledger
paper (arXiv:2612.18963v1), isolate language extraction: given a known
service/intent and an annotated source span, choose the slot that the
user set. This intentionally supplies privileged routing and span
information; it does not establish general language-to-world compilation
or safe execution. Primary original [SGD source](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78/test),
CC BY-SA 4.0, first three test shards and test schema pinned by SHA256.
No dialogue text, span values, or learned vocabulary published. No tool
call or external effect.

Eligible: USER turn after first, exactly one frame and one source slot
span; relative to last observed state for same service, exactly one
added/changed slot, none removed; span key agrees with changed slot and
its literal casefolded text appears among current state values. Known
active intent and gold slot among its required/optional properties. At
least four same categorical-status fields from the intent; choose gold
plus 3 distractors by SHA256('x291-slot-option:'+dialogue_id+'|'+turn_index+
'|'+field), independent of outcome. Only services Flights_4, RentalCars_3,
Restaurants_2, Hotels_4 (the eligible services observed in schema preflight).
Report full eligible census lexical matching. The model sample is four
distinct dialogues per service by SHA256('x291-slot-case:'+dialogue_id+
'|'+turn_index), skip later turns from already chosen dialogues. 16 cases.
No measured trial has yet been run. Source span and known operation are
oracle inputs; distractor values are the same exact span, so the task is
slot routing, not value hallucination suppression.

All arms receive same candidate slots and schema descriptions, service,
intent, current user utterance and known span. History adds only preceding
assistant utterance. Dory and Inkling pinned 1/3 loops CPU, fixed 512
context, six threads, two orders by deterministic seeded hash and reverse,
64 forwards/model. Report raw and restricted letter outputs, both-order
exact /16, exact /32, invalid, wrong agreement, CPU/wall/tokens/RSS.
Model gate: history gains >=2 net both-order cases vs target, <=1 regression,
both-order >=12/16 and >=2 more correct than history lexical baseline.
Lexical baseline is max token-set intersection (underscores and CamelCase
split, casefold, fixed stop list) between slot name+description and user
utterance; history adds preceding assistant utterance, tie slot name.
Baseline independent of option order; no learned params. Census full
eligible rows versus same selected sample; per-service counts. Both arms
share source labels; missing span or unavailable service intentionally
outside scope. Independent auditor reconstructs prior state joins,
selection, candidate and prompt hashes, model receipt/scoring; reject
changed source hash/label/order/receipt count/invalid response. No paid
compute or power.

`python -m tools.x291_slot --source /tmp/sgd-pinned/test --workspace /path/to/models --output /tmp/x291`
then `python -m tools.x291_slot_audit --source /tmp/sgd-pinned/test --output /tmp/x291`.
