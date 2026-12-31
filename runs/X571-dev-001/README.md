# X571: durable atomic source-addressed patch batches

[Preregistered protocol](../../docs/durable-source-address-patch-protocol.md)
and [source pins](../../docs/pointer-recurrent-patch-protocol.md).
Development integration on X570's same 42 eligible cases, not a fresh
generalization benchmark. Two file hashes and row inventory checked
against independent source decoding again. The 2 ambiguous rows are
quarantined; no source snapshots published.

All six conformance gates pass. Each arm/replay: 29 first settlements
and 13 correct source error holds, 54 actual source steps (56 including
a two-step synthetic failure), 129 job histories. Successful batches
advance epoch even if output value unchanged. Every intermediate
checkpoint leaves authoritative document untouched; failed batches
including the synthetic changed prefix expose no receipt/current
change. Staged histories and all current/settlement receipts independently
reconstructed; exact canonical digest for both arms and replay orders:
`d2d63c7ad3fcfc15dceb46d80cd388b03b853f6e4e5b6d9838f2708c82f955c2`.

- 731 malformed mutation holds per arm/replay; 17 per case including
  synthetic failure. Recomputed self-digests do not bypass job binding.
- 43 old settlement holds after equal-content revision; 29 are ready
  jobs and 14 failed jobs already ineligible. The corresponding 43
  terminal stage probes also hold, but do not isolate the revision
  predicate. An additional 43 **working** jobs at cursor zero held
  after authority advanced; no stale staging changes or receipts.
- Four actual abrupt exits per arm/replay (16 final-run exits total,
  codes 71–74): before/after stage commit, before/after final commit.
  Reopen after every exit; recover full staged history and exact
  final document/receipt, one receipt per crash database.
- Historical exact replay after success returns immutable receipt
  without changing current state; no publication on failed batch.

| Final arm CPU seconds, parent + child | Forward (direct first) | Reverse (recurrent first) |
|---|---:|---:|
| Direct | 0.12876 | 0.10806 |
| Recurrent | 0.11095 | 0.13111 |

No robust speed advantage; order reverses the result. Whole replays
wall 0.243/0.235 s, peak parent RSS 26,944/26,936 KiB, independent
audit CPU .0133 s. All stages include SQLite commits and explicit
controls; arm costs include child CPU for abrupt exits. Timing is
descriptive only, not an inference-speed or fresh adoption claim.

Initial observed run ([metrics](initial-metrics.json)) matched all
conformance gates and canonical digest. Before final replays, hardened
the typed ingress to reject empty/unsupported/malformed plans even
outside the trusted source selector, added four focused regression
tests. No cohort, threshold, scorer, or protocol change; final
outcomes/digest identical. Both sets of measurements retained.

Local trusted adapter + SQLite transaction; no real authorization,
cryptographic trust root, external action, arbitrary concurrent writer,
or general JSON Patch/LLM semantics claim. Exact direct decoder is
adequate; retain recurrence only as a replaceable checked proposer.
Next: fresh genuinely model-dependent text task; require competence
before expensive scaffolds or weight edits. For worker integration,
only admitted typed plan has authority; extend to cross-source
dependency receipts and independently established semantic intent.

Reproduce after placing exact source files in /tmp/x571-assets:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x571_durable_patch /tmp/x571-assets /tmp/x571-f.json forward
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x571_durable_patch /tmp/x571-assets /tmp/x571-r.json reverse
python3 -m tools.audit_x571 /tmp/x571-assets /tmp/x571-f.json /tmp/x571-r.json
python3 -m unittest discover -s tests -p test_durable_patch.py
```

Verification: four targeted tests, 694 full-suite tests (693 pass, one
skip) with pinned requirements; corpus, resources, preregistrations,
generated outputs, internal links and whitespace checks passed.
