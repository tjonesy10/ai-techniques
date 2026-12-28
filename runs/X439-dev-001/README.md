# X439 — authenticated current-report settlement over live SQL state

**All six gates passed.** [Protocol](../../docs/persistent-worker-authenticated-reports.md), verified freeze `62222b7a879c312e3bf0e8d6ad71a1e36f1f269a`. Actually integrated X423 persistent SQLite analytics worker, X425 Rust analytics gate, X434 Rust receipt gate and X435 HMAC local settlement, plus X438 trusted semantic callback. Eight accelerated seven-day histories (four original and four new numeric seeds; same known event structure). No artificial gold answers supplied to the report generator: current SQL runs on changing fixture source rows. Independent full-event oracle and exact trace audit, not new model inference.

| Outcome | Count |
|---|---:|
| Task decisions | 168/168 exact |
| Newly published genuine reports / durable settlements | 96/96 |
| W0 reuses | 48/48 |
| Necessary questions | 24/24 |
| Authenticated historical report rechecks held stale | 264/264 |
| Stale report with equal numerical value to current report | 40 |
| Current receipt replay checks | 52/52 (includes four postcommit crash retries) |
| Modified candidate against original receipt | 96/96 rejected |
| Signed wrong result, faulty matching stored report, consistent report hash | 96/96 rejected |
| Signed duplicate top-level key | 96/96 rejected |
| Source corrupted without revision change | 96/96 rejected |
| Current read revocation and restored replay | 8/8 |
| Actual provider writer lock probes | 8/8 SQLITE_BUSY |
| Abrupt worker exits before commit | 8/8 rollback and recovery |
| Abrupt receipt exits after local commit | 4/4 durable recovery |
| Corrupt independent audit trace controls | 3/3 rejected |

A report with the right number is not necessarily the right report: **40 of 264 stale rechecks coincided numerically with the current result**. The gate deliberately withholds all such reports for current delivery, while preserving original durable settlement records. No stale receipt leaked. Recalculating from the current source independently of the producer also rejects a signed wrong value even when the stored report record and internal hash agree with that candidate. Detecting raw-source corruption without revision increment requires recomputation of the current full source snapshot digest.

The provider is the actual W0 SQLite database. Both current-read authority and trusted live-report semantic checks are inside the provider-first write lock through durable local settlement. W0 ingestion requires the same SQLite write lock; the eight real contention probes failed with SQLITE_BUSY. This is local serialization, not distributed authorization. The separate oracle reconstructs expected canonical receipt digests/HMACs and first-read policy revisions from the original fixture, independently verifies the whole 56-day trace and durable identity contents. Exact repeat: trace SHA256 `38d91e0b1e37b834e83f8c6b3c9d7b536472ae124544f10957bd7db57c0e3a37`.

First run 3.234s wall, 1.502s parent CPU + 1.798s child CPU; repeat 3.130s wall. Local synthetic rows, public fixture HMAC keys, no network or external publication; no claim of real-world authentication, formal runtime refinement, model competence, or scaled serving latency. The eight weeks were accelerated, not calendar time. X429 remains separate real elapsed-time measurement.

**Next:** W3 formalize current report semantics/read authority conjunction, including a historical settlement preserved but never released as current after revision change. W2 test fresh external mixed text and structured workflows with actual model proposals under identical available tools, and a general deterministic verification adapter for larger live SQL snapshots; avoid claiming superiority to a larger AI from this narrow deterministic fixture. Full-source digest per release may become costly; test an independently maintained authenticated snapshot/projection only if it retains exact stale/corruption checks.

## Reproduce

With pinned official Rust 1.101.0 (X434):

```sh
mkdir -p /tmp/x439
rustc --edition=2024 -O --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o /tmp/x439/libverified_ir.rlib
for bin in receipt_gate analytics_gate; do
  rustc --edition=2024 -O runtime/verified/src/bin/$bin.rs --extern verified_ir=/tmp/x439/libverified_ir.rlib -o /tmp/x439/$bin
done
python3 -m tools.x439_live_report_audit --gate /tmp/x439/receipt_gate --analytics /tmp/x439/analytics_gate --out /tmp/x439
```

The setup initially attempted the nonexistent name report_gate.rs, then compiled the actual analytics_gate.rs, before the scored freeze. No prior measurement or policy changed.

Verification: 407 passing full-suite tests, 3,717 validated ledger records and 53 pinned resource entries; preregistration, derived site, links and diff checks pass.
