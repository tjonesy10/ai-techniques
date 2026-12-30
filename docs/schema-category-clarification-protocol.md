# X559: explicit schema category versus full catalog

A continuation of X558, with new one-keyword source groups in the same
MIT [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite/tree/e050c44b63a01999cc42380509f89b8c7f7e96cf).
Compare full catalog, two-stage category clarification, and prebound category
metadata. The last is a conditional cost lower bound for a source that
already supplies the intended keyword; it is not an inference result.
Category is NOT the instance's JSON type. A string may be legitimately
validated against an object-only keyword. The reviewer sees all categories
in the two-stage arm, chooses the publisher's annotated keyword, then sees
all groups within it; the prebound arm already has that keyword as explicit
fixture metadata. Include an other/unknown option in every catalog or
category menu, even if not exercised by the exact fixture reviewer.
Source pins (validation/tests/):
- const.json c74c1278e3de9fd50a4b912ac880b03ee65f1043
- enum.json f573711601f59d442a5d436fa4850ad2a11eb7d9
- required.json 99de42ebbb20bf318c4f1647bc86d7066114bcee
- type.json 047df63b16e6b1947b306235af3bd3bb39af8622
- uniqueItems.json 9ec9e85fbb57c893278bb96a1ea0396685809adf
- LICENSE c28adbadd9114a30a302fef37c3d14f490645c1c

Include every boolean-labeled test in each exactly one-keyword schema
group with valid type specification (one of seven JSON types or nonempty
distinct list), required distinct strings, enum nonempty array, const any
JSON value, uniqueItems boolean. No raw data examined before freeze.
Handwritten exact JSON equality must distinguish booleans from numbers,
treat numeric 1 and 1.0 equally, recurse into arrays/objects. Number type
is finite int/float not bool; integer includes integral float. Required
and uniqueItems ignore other JSON types, const and enum apply universally.
Compare independent jsonschema 4.26.0 to publisher labels. No source
test text or raw row copied into the repository, no upstream code executed.
Retain positional group IDs, schema and instance digests.

Reuse X558's durable transaction, source/target/revision/instance binding
and local fixture reviewer. A category hint never signs or selects a group:
unknown/missing category returns no narrowed menu; every final choice,
including singleton menus, requires independently signed exact identity.
For each case install the complete source catalog. Before approval verify
no release even with valid hint. In narrowed arms attempt a signed outside-
category group against the offered menu (must hold); in all arms attempt
wrong source, altered instance, revoked/restored target, and stale source
revision even with same content. Publish initially and after each renewal,
verify exact retry. First two cases per arm real process exits before/after
commit. Repeat in reverse order, independently reconstruct exact menus,
receipts, and counts from source. Compute user-facing choices including
other/unknown for initial workflow, rounds, and separate maintenance
rounds/options; complete CPU incl source ingestion, ranking/menu assembly,
SQLite and child exits; parent RSS, disk bytes, wall. No actual human
effort measurement. Source metadata assumed correct only in prebound arm;
test wrong/unknown metadata cannot authorize publication, but cannot infer
genuine intent from a wrong signed fixture. Report equal-digest sibling
groups and instance-type vs keyword distinction descriptively. Six gates:
pins/membership, exact publisher verdict, all invalid controls held, replay
equality, process exits recover, independently reconstructed approval receipts
and menu counts. Adoption gates: full coverage, >=25% fewer initial workflow
choices, <=1.25 rounds per case, <=2x full CPU/correct across both repeats.
Prebound result is conditional, not a deployment recommendation. Stop at
300s per replay, no paid compute.
