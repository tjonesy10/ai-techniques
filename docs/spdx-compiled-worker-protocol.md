# X568: source-admitted recurrent identifier specialist

Continue X123's SPDX metadata task on the three later actual releases.
This is a typed exact identifier lookup, not legal advice, license
compliance, natural-language interpretation or a pretrained model.
No raw source redistribution. Source authority means the pinned
publisher's metadata only, not approval of real user actions.
Before opening any release contents, pin commit, independently
retrieved GitHub contents API blob identity and size:

| Tag | Commit | Git blob SHA-1 | Bytes |
|---|---|---|---:|
| v3.27.0 | d46e94e2c78ceede1cfc63cfa0396472d2798d4c | 8970ea00c761a7bd7c9f63a6a9572b2d09b8d930 | 318777 |
| v3.28.0 | c4a7237ec8f4654e867546f9f409749300f1bf4c | 4b7c3d5537191f08dc9771cb0ec5f59fe9c3f9ff | 332451 |
| v3.29.0 | 31ba1a50e5397e00a304dbadc76531740e89ee48 | 79ca1b1f6792d599d4fc680782e1f81f5923b636 | 339359 |

Acquire inert json/licenses.json via pinned raw URLs; check byte length,
Git blob and embedded version; reject duplicate IDs/non-ASCII IDs or
missing name/boolean deprecation. Record SHA256. Use all distinct
identifiers in the three-release union plus each identifier with final
character removed, each suffixed ! and each with the first letter's
case swapped (if no letter, unchanged); deduplicate, sorted UTF-8.
Retrospective test inventory, no prediction or held-out competence.

For each release compare direct dictionary, initial-release-only stale
dictionary, and one shared recurrent sparse linear transition bank.
Compile exact prefix trie over ASCII characters; initial basis vector at
root, for each character a fixed sparse float32 matrix has a unit
entry from known prefix to next prefix; missing edge yields all-zero,
absorbing. Fixed terminal readout returns metadata row index, not lexical
similarity. Explicit version and source SHA bind the derived bank,
including shape, sparse arrays, terminal readout and canonical metadata.
No per-loop state-index transition lookup in recurrent update.
Each answer is absent or (name, deprecation). Verify candidate against
direct source dictionary before binding publication. Reference independent
SQLite json_each source extraction, compare every query and release,
and reconstruct all prefix edges from independent prefix set.
Retain exact historical results, require different source identity on
every actual release even if value unchanged. Run two independent
processes, normal/reversed query order, chronological release order.
Compare whole source acquisition, compilation, query CPU, current
publication, audit cost, RSS and bank bytes; report dictionary-only cost
and stale result errors. Economic eligibility requires compile+query
CPU no greater than direct dict build+query both runs.

Transactional local prototype: current version per single scope
records version, source SHA256 and bank digest; adapter independently
checks proposal's identifier, source metadata answer and all fields
against pinned admitted source/bank. Bind version/source/weights/query
to immutable receipt; compare current binding in BEGIN IMMEDIATE
before insert. Current replay returns exact receipt; old revision cannot
publish after current pointer advance, even identical answer; explicitly
historical lookup uses stored version receipt, does not claim current.
For each later revision take lexicographically first 16 old identifiers
present with unchanged metadata (or all if fewer) and the first 16
actual changed/added/removed identifiers from union (or all if fewer).
Try old checked receipts after advance, compare to isolated value-only
stale policy logically. One stable request per release and per arm
controlled actual child abrupt exit before and after commit (71,72);
retry exact; mutation controls for wrong source bytes with refreshed
SHA, wrong version, bank digest, query, answer, and each current
binding field. Receipt self-digests do not replace independent source
validation; trusted SQLite/adapter only.

Six conformance gates: (1) three exact pins, all rows and cohort; (2)
all recurrent/direct/reference outcomes match and no incorrect current
publication, prefix and transition structure audit exact; (3) all
old current receipts held, historical retained, at least one actual
source-value change; (4) all specified invalid controls rejected;
(5) six actual exits and exact retries, canonical replay digest matches;
(6) wall <=180 seconds per replay. No speed assertion if economics
miss; no model, paid compute, external effect, energy measurement.
