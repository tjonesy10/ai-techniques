# X568: source-admitted recurrent SPDX identifier specialist

[Protocol](../../docs/spdx-compiled-worker-protocol.md), frozen at the
commit recorded in `freeze`, before retrieval. Retrieve the three
`json/licenses.json` blobs from
[SPDX license-list-data](https://github.com/spdx/license-list-data)
by the exact commit IDs in the protocol. Store them locally as
`3.27.0.json` etc. Do not redistribute source snapshots.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x568_spdx_specialist /tmp/x568-assets /tmp/forward.json forward
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x568_spdx_specialist /tmp/x568-assets /tmp/reverse.json reverse
python3 -m tools.audit_x568 /tmp/x568-assets /tmp/forward.json /tmp/reverse.json
```

All six conformance gates pass in both replays. Source rows 699, 727,
740; 2,895 exact identifier strings per release (including generated
negative/near-match queries), 8,685 reference-matched query receipts.
Independent SQLite extraction reconstructs prefix structure, complete
CSR bytes and terminal readout, source hashes, answer hashes and all
receipt hashes. Canonical replay digest
`4e3c8c1d32d3c4b8fbc629098fd98d12bcee3986224435620487ed87bab023a8`.
All 61 old current publications held including 32 unchanged outcomes
and 29 changed (or added/removed) source values. History remains
available by explicit version. Initial-release frozen dictionary
would give 69 incorrect results. 39 invalid controls and six actual
abrupt exits per replay; all retries reconciled. 8,691 durable receipts
including six crash cases.

Economic gate **fails**: sum dictionary build+query CPU 0.00397/0.00208 s
versus recurrent build+query 1.547/1.407 s (~390/678x slower).
Sparse transition bank arrays 1.23–1.33 MB versus 40–43 KB serialized
source metadata, excluding Python overhead; entire replay peak RSS
~58 MiB. Acquisition and publication timings separate; no misleading
claim of isolated path RSS. Independent replay audit 0.367 CPU s. Total
wall 2.44/2.16 s, within 180 s. Full raw per-query receipts are local
and reproducible, not included. See [metrics](metrics.json).

This is exact typed identifier lookup on retrospective known source
data, not pretrained recall, natural-language semantic extraction,
legal advice, or independently granted authority. Trusted local adapter
and SQLite boundary, not adversarial process isolation. The same
provenance/fence discipline is useful with a direct lookup engine; no
reason to deploy the costlier recurrent bank on this workload. Test
next on a genuinely compositional text task only after qualifying the
baseline; stop exact identifier recurrence optimization.

Verification: three targeted tests pass. Initial full suite lacked
optional dependencies (five module import errors); installed the
repository's existing pinned `requirements.txt` in an isolated target
and reran: 687 tests, 686 passed and one skipped. Ledger, resource,
preregistration, generated findings/frontier/site, internal links and
diff-whitespace checks passed. Scored replays used Python 3.12.16,
NumPy 2.3.5 and SciPy 1.17.0; test suite used the repository's pins.
