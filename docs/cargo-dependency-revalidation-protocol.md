# X554: real lockfile dependency reports with durable revision receipts

Follow X553's sparse-fanout null result with a different public workload.
This is an incremental exact graph/revision experiment, not a build system,
a vulnerability scanner or LLM result. Cargo's
[resolver reference](https://doc.rust-lang.org/cargo/reference/resolver.html)
describes the lockfile as the resolved package versions (features/platforms
can affect actual builds). Use only the declared lockfile graph, not an
assertion about runtime, active features or which files really rebuild.

Freeze the following published releases in chronological tag order, pinned
commit, Cargo.lock Git blob, bytes. No code or dependency execution.

| Repository | Release | Commit | Git blob | Bytes |
|---|---|---|---|---:|
| BurntSushi/ripgrep | 14.1.0 | e50df40a1967708b9781486b1c017e48040bceb0 | cb1065d461720d237fe2fecf912967f58063fb5b | 12259 |
| BurntSushi/ripgrep | 14.1.1 | 4649aa9700619f94cf9c66876e9549d83420e16c | 5ca69a0a595e8f8855cd5f29fc9f5dc580d03c08 | 13119 |
| BurntSushi/ripgrep | 15.0.0 | 3a612f88b805e14aef45bfa43e25a54abc6297fc | 37912e10ce4638029b7d2fd1663e327b667f897c | 13178 |
| BurntSushi/ripgrep | 15.1.0 | af60c2de9d85e7f3d81c78601669468cf02dabab | 7f7ef84de5abb1eb3c9a7fb2e1729812bd17b790 | 13178 |
| BurntSushi/ripgrep | 15.2.0 | e89fff89ac9af12e8d4ce9d5fd07beb408ca730f | 55893348fd8d6ce440e2451df9ca8edd1ec0d7ce | 12745 |
| BurntSushi/ripgrep | 16.0.0 | 669cb4c755db20b26c3af3d923c042ae224c7496 | 1d0b148bed55de993402f4bb6631a78a69d74e65 | 13808 |
| astral-sh/ruff | 0.11.0 | 2cd25ef6410fb5fca96af1578728a3d828d2d53a | 772b55efafcf26ba86bc62b8d0078b95e6efa9f1 | 116507 |
| astral-sh/ruff | 0.11.1 | c1971fdde24b37e64baa70386d933715aeec13c6 | d87ceb959080b3c98e3938f707171e7c6e64a750 | 117741 |
| astral-sh/ruff | 0.11.2 | 4773878ee70ea9b700d3d57c3ca4a917c7d8ea38 | 8fafc8eba2242009f0d9300df080d89f11530989 | 117741 |
| astral-sh/ruff | 0.11.3 | 755ece0c36ea0f1064b496f2daf4c5fd97565667 | a9360eb8f5423946bd8555468a1bfcfe42c68993 | 118276 |
| astral-sh/ruff | 0.11.4 | 95d6ed40cc096f09f62b5f01d392f83646ad84c3 | de92196a4513be050c2736ee0a5509ece3cfadc3 | 118503 |
| astral-sh/ruff | 0.11.5 | 7186d5e9add868037df5bb9a42c43d5340c7ea44 | d492d50ec4d87d54ef69d52bae2f00cde5f9cdf5 | 118557 |

All package identities are (name, version, source including empty local
source), not name alone. Resolve each dependency string uniquely to a
package by its provided name and optional version/source. If any ambiguity,
missing source, duplicate identity or unsupported syntax, stop and report
the source admission failure, not drop the package. Package row digest
binds full parsed row (including checksum and dependency strings), resolved
direct edges; graph report for every package is root-inclusive reachable
identity/row-digest set, canonical sorted list, count and SHA256. Cycles
are permitted; do not assume a DAG. Source identity is the full lockfile
SHA256. A report for a new revision always gets a fresh receipt binding repo,
revision, manifest digest, root, closure digest and count, even if the
closure was unchanged.

Three arms: complete per-root exact DFS; complete graph integer-bitset
fixed-point closure; reverse affected-set with exact DFS only for affected
roots. Compare old/new normalized rows by exact identities/digests and
edges, including removed/added nodes. Traverse union old/new reverse edges
from changed nodes. Any surviving root not reached can reuse its prior
closure count/digest from committed predecessor. Affected roots recompute;
no reliance on package name, old source revision, or model judgment.
Store entire normalized graph and all receipts in one SQLite transaction
per revision, immutable, monotone. On duplicate retry verify current
source revision and manifest, return existing receipts without new writes.
Current reads must reject old revision, wrong root, changed closure hash
and changed manifest (fixture trusted writer/DB, not cryptographic
authorization). No true user authority, package build or external effects.

Process all twelve source pins, both chronological series. Repeat entire
comparison with repository order reversed (not revision order). Include
source parse, normalization, graph/receipt construction, index maintenance,
SQLite persistence, exact current receipt comparison/rendering and retries
in timed CPU/wall cost. Separate recovery trial on each repo middle
(revision 3) using actual process exits before and after commit for all
three arms. Restart reads durable predecessor/no stale process cache;
reconcile duplicates, compare final traces with normal run. Include child
CPU/wall separately, exclude from normal economic comparison. Independent
oracle resolves raw dependencies by exact token matching and traverses
reachability per root independently, compares every receipt and row count
on both normal repeats and recovery. Keep full hash-only outputs and
pin/accounting, no raw upstream files republished.

Six integrity gates: all pins resolved without ambiguity; exact complete
receipt lists agree with oracle; arms and repeated orders agree; no stale
or mutated receipt accepted; same-revision retry idempotent and source
identity mismatch refused; all abrupt exits recover with no partial
revision or duplicate result. Economic gate: affected-set total CPU at
least 20% lower than faster complete baseline on **each** repository and
both repeats, all integrity gates pass. Report cold and later revisions,
natural changes, fanout, reused roots, graph/root counts, SQLite bytes.
No generalization beyond this source, no power claims.
