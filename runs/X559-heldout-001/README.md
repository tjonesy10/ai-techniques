# X559: explicit categories narrow verified schema work

**Finding:** explicit, already supplied source categories are useful;
asking for a category first costs an additional round. Neither is a
learned intent classifier. The prior X558 lexical shortlist failed both
review burden gates; do not treat source file identity as model accuracy.

[Protocol](../../docs/schema-category-clarification-protocol.md) frozen in
remote main eecd1dd52ee338b875f012f8bfad2b8ea8137299 before downloading
five new test files. 47 eligible one-keyword groups and 234 source
rows. JSON Schema Test Suite MIT pin and exact Git blob hashes in protocol.
The source's keyword is supplied by a fixture reviewer, never derived
from the test's instance type. Both the handwritten checker and
jsonschema 4.26.0 agree with every publisher label. No human participant,
production authorization, or model inference.

| Arm | Initial choices (incl. other) | Rounds | CPU s/correct forward / reverse |
|---|---:|---:|---:|
| Full menu | 11,232 | 234 | .02913 / .03091 |
| Clarify keyword then exact group | 4,178 | 468 | .02684 / .02851 |
| Already supplied keyword then exact group | 2,774 | 234 | .02707 / .03227 |

Two-stage saves 62.8% choices but doubles rounds, failing one adoption
gate. Prebound saves 75.3% choices, passing all four conditional gates.
Both provide 234 correct initial outputs per arm per replay. Maintenance
adds 468 rounds per arm and 22,464 (full) or 5,548 (narrowed) choices.
These are item/round counts, not human review times or acquisition cost.
The category is assumed correct in the prebound fixture. Out-of-catalog
keywords return no menu; a signed outside-menu identity is rejected;
no inference of intent from a category hint or even a singleton menu.

Both replays: 4,212 exact durable validation receipts (three source/target
revisions per case per arm); 10,296 held control attempts; 12 actual
before/after transaction process exits, recovered on retry. All six
integrity gates pass. Two source groups have identical schema digests;
three rows exercise non-applicable instance types for required/uniqueItems.
Same schema digest or same verdict does not imply intended source identity.
Actual forward/reverse combined parent+child CPU and wall in logs; parent
peak 24,000/24,084 KiB; arm DB sizes and timing in audit. Power unknown.
Audit initially failed from Python local variable shadowing before
examining any receipt; renamed loader, no change to protocol, outcomes,
worker, or thresholds; both implementation manifests retained. An
earlier launcher lacked /usr/bin/time and never ran candidate code.
No test-time tuning. Exact data/order replay, not independent new cohort.

Reproduce with Python and pinned requirements plus jsonschema==4.26.0.
Fetch only files listed in protocol and verify Git blob hashes in both tools.

```sh
python3 -m tools.x559_category_work ASSET_ROOT /tmp/x559-forward
python3 -m tools.x559_category_work ASSET_ROOT /tmp/x559-reverse --reverse
python3 -m tools.audit_x559 ASSET_ROOT /tmp/x559-forward/trace.json /tmp/x559-reverse/trace.json
python3 -m unittest discover -s tests -p 'test_x559_category.py'
```

Next: reduce actual upfront acquisition cost by testing a real structured
request interface where category and exact schema address arrive as part
of the typed payload, not as benchmark-derived extra evidence; retain
explicit confirmation for ambiguous prose. Generalize to a different
long-duration workload with multiple dependent verified artifacts rather
than continuing narrow schema-menu optimization.

Verification: 665 unit tests (664 passed, one skipped) after rebuilding
derived artifacts; corpus 4,669 records; 61 pinned resources; preregistration,
findings, frontier, site and internal-link checks pass. The first unit
suite was started before regenerating the scoreboard and failed only that
generated-file check; the final full suite passed after regeneration.
