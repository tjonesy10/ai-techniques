# X558: advisory schema routing to durable verified work

Extend X557's separation of ranking from authority into an actual local
read-only validation workflow. Use different source task family from
the intent classification studies, [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite/tree/e050c44b63a01999cc42380509f89b8c7f7e96cf)
(MIT), same repository pin as X525 but disjoint files; fixture group
descriptions are catalog metadata and individual test descriptions are
request text. Both are public benchmark artifacts, not actual operators'
requests. No upstream code executed, no redistribution of source texts.
Source Git blob pins (validation/tests/):
- maxItems.json 61ae8fa20805320f00376b519450748992049f50
- maxLength.json 7edec23b5dc04cdfb2c442a51b23d6b42e0f3a82
- maxProperties.json 3d44c62b68eca3fe62b89b1313e76aa58c4b8cf0
- maximum.json 13ba8ab14514fec664398745064732370ae3059c
- minItems.json 34aab8cbec249dc58c5cf537577d0eeb3969669e
- minLength.json da44396da8cf43b8dab47dfb6b912140495090aa
- minProperties.json 84262cd488644aa5ebb87ccd74a74b689467c09a
- minimum.json b328c48628c2db3d56d773148a1bee4ad6743517
- LICENSE c28adbadd9114a30a302fef37c3d14f490645c1c

All groups where schema is exactly one matching keyword, nonnegative
integer count/length or finite numeric bound, no extra keywords. Use
all boolean-labeled test rows from those groups, no exclusions after
observing labels. Draft 2020-12 semantics; out-of-type values do not
trigger the constraint. Catalog group IDs include file keyword and index,
and schema digests. Each request consists of test description only for
ranking, plus exact JSON instance from same source for eventual work.
Compare bag-of-word overlap (lowercase alphanumeric tokens with camel
case split) and char-trigram multiset cosine (same catalog group title
+ split keyword), ties by group ID. No training, no labels used by ranker.
Report top1/top2, wrong top1 whose verdict coincidentally agrees,
and test whether two-item menu reduces the number of fixture choices
displayed for actual complete tasks: if gold absent, fixture reviewer
requests full catalog at a new offer revision; report both initial and
total choices, reviewer rounds (not measured human labor). Ranker
never signs; independent fixture reviewer picks source group identity,
not label correctness. Full-menu baseline signs once. A short menu
does not confer authority; no autonomous release.

Reuse X552 dependency transaction, schema source digest/revision and
target identity bound to instance digest. Add atomic report adapter
that checks eligible dependency, source identity, digest and exact
instance binding, computes independent handwritten scalar validator
and installed jsonschema 4.26.0, publishes only on agreement. Return
receipt with approval, source/target revision, instance digest, verdict
and digest; exact prior receipt means reuse. Local fixture HMAC only,
trusted source writer/database and reviewer, no production trust claim.
No report before approval. For each approved task test wrong sibling
schema/source (choose next group), altered instance (replace by unique
object marker), malformed revision, and replay. Per case after initial
publication revoke target then restore (no revival), and install same
schema at revision 2 (stale refresh holds); repeat valid fresh approval
on same data. First two selected cases in sorted order each arm use real
process exits before/after commit and verify retry, not simulated crash.
Freeze cohort before running; repeat in reverse case order. Independent
auditor loads raw fixtures, checks both original and renewed receipts
against publisher labels/identities, validates counts and normalized
trace equality; independently reconstruct ranking by arithmetic. Record
full parent+child CPU, wall, SQLite bytes per arm, peak RSS shared;
no energy or dollars inferred. Six integrity gates: pins/eligible
source membership, every published verdict matches source labels,
zero unauthorized controls/revoked or stale releases, exact replay,
real process exit recovery, independent recount. Menu adoption requires
same complete coverage, >=25% fewer options displayed across both
passes, <=1.25 mean reviewer rounds, <=2x CPU/correct versus full menu.
No claim that fixture review is free or learned correctness. Stop 300s
per full replay and no paid compute.
