# X554: dependency reports across real Cargo.lock revisions

[Preregistered protocol](../../docs/cargo-dependency-revalidation-protocol.md),
published as 4694e1e061c2dfb8630e4826a194907b8d11beeb before downloading
the twelve pinned lockfiles. Sources: upstream
[ripgrep releases](https://github.com/BurntSushi/ripgrep/releases) and
[Ruff releases](https://github.com/astral-sh/ruff/releases). The Cargo
[resolver reference](https://doc.rust-lang.org/cargo/reference/resolver.html)
distinguishes resolved lockfile dependencies from actual activated build
features and platform-specific code. These are exact declared graph reports,
not build actions, security audits or LLM outputs.

## Results

All six integrity gates passed. Each of nine normal/recovery arm/order
traces contains 3,218 exact independently checked root-inclusive closure
receipts across twelve real releases, including 363 ripgrep and 2,855
Ruff reports. Across all nine, 28,962 report receipts, 115,848 deliberately
mutated receipts and 24,084 stale receipts checked. Every old receipt held
even if closure digest did not change. All 12 actual child exits
(before/after SQLite commit on revision 3 in each repository/arm)
reconciled to exact final records; retries never duplicated or partially
published a revision, and same-revision source substitution held.
Canonical trace SHA256 in every arm/order:
d07157841886682c9077f707c2dd910d6a0bc92d1990a6d32082aa0bb140c04f.

Unlike the previous dialogue workload, real high fanout exists:
up to 19 root-inclusive dependencies per identity in ripgrep and 201 in
Ruff (number of root reports affected if that identity changes, not
observed source update). The affected-set arm skipped closure recomputation
for 65/363 ripgrep (17.91%) and 1,844/2,855 Ruff (64.59%) root reports,
including initial full build in denominator. Among Ruff 0.11.2's 475
roots, only eight required recomputation; 467 reused the previous checked
body. All received new revision-bound receipts. For this cohort, the
union-graph affected set exactly matched actual changed closure bodies.
Cycles and same-name different-version ambiguity have focused unit checks.

## Economics: no adoption

Final, type-strict implementation measured per-repository parent/child CPU
(seconds). Normal runs do not spawn children.

| Repository/order | Complete DFS | Complete bitset | Affected set | Reduction vs faster complete baseline |
|---|---:|---:|---:|---:|
| ripgrep forward | .0717 | .1423 | .1064 | -48.34% |
| ripgrep reverse | .0936 | .0828 | .0844 | -1.97% |
| Ruff forward | .9778 | .9200 | .6807 | 26.01% |
| Ruff reverse | .6788 | .6194 | .5165 | 16.61% |

The registered >=20% in each repository and replay gate fails. The entire
run (including recovery and timing output) took 8.060 s wall, 7.467 s
user, .572 s system. Source parse, graph normalization, body construction,
receipt creation, SQLite persistence, retries, read validation and
per-repository serialization are included. Final common sorted artifact
write is separately measured per arm in result.json, not allocated among
repositories; the tiny positive common cost cannot rescue the gate.
Exact SQLite sizes and per-revision CPU, per-repository wall time, closure work and child costs
are in result.json / audit.json. No peak RSS or energy measurement.

Initial complete replay passed the registered four mutations but code
review exposed numeric type aliasing in Python (True == 1, 2.0 == 2)
when comparing receipt dictionaries. Added exact integer type checks and
two targeted controls; retained initial implementation's measurements and
five post hoc timing repeats. Same frozen pin, cohort, registered
control set and gates, final implementation rerun above. Initial economic
gate also failed. Five initial diagnostic repeats produced all exact
traces; median affected-set savings vs faster baseline were -6.5%/-10.3%
ripgrep and -4.8%/+8.9% Ruff, demonstrating substantial small-run timing
variation, not a new holdout or a replacement for the final gate.
No timing-driven parameter tuning or selection.

The broader worker should bind every report to its authorized source
revision, but for modest graphs use complete recomputation until repeatable
economics justify indexing. This local runtime assumes a trusted writer,
immutable SQLite records and one serialized writer; a current read snapshot
must be reacquired after any event. It does not authorize effects, establish
source truth or verify actual Cargo compilation. Source changes, exact package
identity, closure edge identity and current receipt identity are distinct.
Next useful step: compose revisioned dependency reports into a typed
multi-source workflow with external task requests and independent acceptance,
rather than another graph scheduler tuning pass.

## Reproduce

Download only the twelve Cargo.lock data files according to the commit/blob
table in the frozen protocol into `/tmp/x554-source/<owner>/<repo>/<tag>/Cargo.lock`.
No execution of upstream code or installation of source dependencies.
From repository root:

```bash
python3 -m tools.x554_cargo_reports /tmp/x554-source /tmp/x554-replay
python3 -m tools.audit_x554 /tmp/x554-source /tmp/x554-replay
sha256sum /tmp/x554-replay/*.jsonl
gzip -dc runs/X554-heldout-001/canonical.jsonl.gz | sha256sum
python3 -m unittest tests.test_x554_dependency_reports -v
```

One compressed canonical trace stored, since all nine byte-identical
streams have the same SHA256. It contains public package identities and
hash-only row/closure evidence, not raw upstream files. All source SHA256
values and pin metadata independently recorded in audit.json. The independent
oracle parses original TOML separately, constructs exact-name/version/source
spellings and traverses with a queue, verifying all receipt content and
affected root counts without importing the runtime.

Validation: all 4,654 ledger records, 61 distinct pinned resources,
preregistration, generated findings/frontier/site, internal links and
whitespace checks passed. Full pinned dependency suite: 651 tests, 650
passed and one skipped. Three focused dependency report tests passed.
