# X290: versioned justification ledger and incremental updates

Frozen commit `69b53206c1152db9b276162cf1c4e5ba1e661ad0`. [Protocol](../../docs/justification-ledger-proving-ground.md).
Independent synthetic extension of the Dec11 justification-ledger research; no SGD-RA data or model calls. Explicit provenance semantics: equal fresh version is not the previous observation. 36 worlds, 648 after-event states and 1,944 policy outcomes, each full map audited.

| Policy | Wrong states /648 | Unjustified live nodes | Missing valid nodes | Key visits | CPU s | Wall s | Retained nodes (summed) |
|---|---:|---:|---:|---:|---:|---:|---:|
| full | 0 | 0 | 0 | 102,144 | 0.16703 | 0.16708 | 5,808 |
| incremental | 0 | 0 | 0 | 16,904 | 0.07217 | 0.07218 | 5,808 |
| value | 122 | 3,614 | 0 | 102,144 | 0.18820 | 0.18827 | 5,808 |

Incremental visits 83.5% lower; CPU speedup 2.31×. Adoption gate True ({'exact': True, 'visits': True, 'cpu': True}).

| Topology | Visit reduction | CPU speedup | Equality wrong states |
|---|---:|---:|---:|
| chain | 89.0% | 5.31× | 0 |
| sparse_tree | 70.4% | 1.89× | 54 |
| fanout | 84.1% | 2.07× | 54 |
| multi_support | 90.3% | 2.49× | 14 |

Independent recursive replay matches all expected policy receipts (including deliberate value-equality failures). Nine corruption controls and twelve candidate malformed event/graph controls. Source versions and event ordering supplied; no inference of semantic relationships, cyclic reasoning, language extraction, or effects. All policies retain same version nodes; logical count not storage bytes. CPU includes setup and receipt materialization. No power measured.

Restore synthetic report with `base64 -d report.json.gz.b64 | gzip -d >report.json` and rerun auditor. Uncompressed SHA256 `b64cb1f5f6c43b586a30f31e00b35d47d5aac461af0cd3a628950d4659655122`. Next X291 known-span mutation routing.
