# X450: correction-aware signed intent, actual live reports

**Six of six gates passed.** [Frozen protocol](../../docs/persistent-worker-confirmed-intent.md), freeze 9752089981c597033f0305b19be7e053451ecea0. The persistent worker now has an optional typed confirmation facade: candidate shortlists do not become executable requirements until the separate fixture signer explicitly selects or corrects them. A corrected plan outside the offered list is supported without guessing. No actual user, LLM inference, external effects, or production authorization service.

| Policy on the first request | Correct supported intent /48 | Wrong intent if acted on | Held unsupported-by-shortlist |
|---|---:|---:|---:|
| Naive first listed (diagnostic, not executed) |24|24|0|
| Listed-only fixture confirmation (diagnostic) |24|0|24|
| Typed selection or explicit correction (executed) |48|0|0|

The 48 histories (eight fixed seeds, six plan pairs) intentionally include 24 targets absent from both proposed choices. A signed typed correction recovers all 24 misses; this is not a natural-language prediction accuracy result. Each of the 96 none replies leaves state unchanged and prevents execution when no accepted current intent exists. The four accepted revisions per task are written as actual immutable approval and W0 requirement evidence within the same SQLite transaction.

| Integrated outcome | Count |
|---|---:|
| Independently correct live SQL reports |240/240|
| Exact report replay without duplicate rows |240/240|
| Approval/offer replay with no mutation |48 each|
| Equal-valued historical report held after source-only revision |48/48|
| Stale approval / stale offered revision held |48 each|
| Same-revision conflicting offer held |48/48|
| Current grant revocation / old epoch after restoration held |48 each|
| Historical report checks after final authorization |192/192 held|
| Unsigned tamper, signed wrong task, wrong digest, untrusted signer, invalid in-list correction, invalid plan, reordered options, wrong epoch |48 each held|
| Conflicting signed alternate after acceptance |48/48 held|
| Corrupted live source without revision / wrong output value |48 each held|
| Abrupt approval child exits before commit |8/8 rolled back|
| Abrupt report child exits after commit |8/8 exact retry|
| Corrupt independent trace field controls |3/3 rejected|

The important separation is **intent freshness vs data freshness**. A source-only change preserves authorized intent, while invalidating every old current numerical receipt (including all 48 whose numeric results happen to be identical). A newer request or conflicting same-revision prompt holds previous output until explicitly resolved. Grant revocation advances a local epoch; restoration does not resurrect old signatures. Four approved requirement events, five report rows, two sources and five offer records per history reconstruct from the independent raw-fixture arithmetic and trace audit.

First full run 2.815s wall / 1.951s parent CPU + 0.863s child CPU; repeat 2.549s wall / 1.807s parent + 0.739s child CPU. Peak parent RSS 23,332 KiB first, 24,948 KiB repeat; child peak is a maximum per child, not summed or whole-host memory. Exact trace digest 3aec3ccabe2b89d8a45fed8505433c96128a4acd3889596b890be1fc9500c983, repeat matched all receipts and counts. Setup, all local controls and crash subprocesses inside each run; no external training or energy estimate.

Scope: the local fixture signer deliberately knows the intended typed answer, not an independent evaluation of natural language. Public HMAC keys and trusted local database/worker functions are not a real authentication service, privilege boundary, or full formal proof. Direct W0 fixture entrypoints remain trusted and are not protected against an arbitrary caller bypassing the facade; real integration must constrain tool access at the gateway. The interface accepts typed correction only; free-text corrections require separate interpretation and confirmation. Source full-digest checks have not been tested at production scale. No claim of just-in-time human understanding or broader model capability.

Next: connect text suggestions to this facade using actual independent text/structured tasks and typed report proposals, with unknown/out-of-catalog intent requiring a question rather than an arbitrary typed correction. Make authority/read gating part of the registered single runtime ingress, then prove the abstract conjunction and trace correspondence in Rust/Lean. Compare against a simple exact baseline under matched access; no broader autonomy claim.

## Reproduce

```sh
python -m tools.x450_confirmed_intent --out /tmp/x450-result
python -m unittest discover -s tests -p 'test_x450*' -v
```

[Metrics](metrics.json), [receipts](receipts.json), [preregistration](preregistration.json).

Publication checks: four targeted tests pass; full suite 443 passing and one skipped (444 total). An earlier concurrent validation read the old generated scoreboard while ledgers were being updated; reran after regenerating, all checks pass. Corpus 3,813 records; preregistration, resources (55 datasets), links, regenerated findings/frontier/site and diff checks pass.
