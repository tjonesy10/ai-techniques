# X613 — Blood versus Rust receipt verification loop

**Result: do not migrate the trusted gate on this evidence.** Actual native executions on the same x86-64 CPU cloud environment. The complete finite matrix passed and all defect controls failed the tests in both languages. Blood's warm type check was faster, but its native test and combined edit/verification loop were slower on this tiny component.

| Measurement (median wall seconds) | Rust 1.101.0 | Blood 0.0.30 |
|---|---:|---:|
| Warm unchanged check (5 each) | 0.02275 | 0.00988 |
| Warm unchanged native test (5 each) | 0.02639 | 0.16935 |
| Warm unchanged executable build (5 each) | 0.01903 | 0.04302 |
| Clean project build, isolated home (3 each) | 0.25379 | 1.47151 |
| Edit/check/failing native test/restore/passing native test (12 matched defects) | 0.28696 | 0.56505 |
| Input combinations per native executable run | 12,288 | 12,288 |
| Caught deliberate defects | 12/12 | 12/12 |
| Final executable bytes | 453,928 | 295,072 |
| Workspace plus cache home bytes | 3,868,556 | 8,603,626 |

Every independently compared native output was identical to the frozen categorical oracle, including before edits, five warm reruns, three fresh-project builds and restored code (10 outputs/122,880 labels per language). No mutation was counted as caught merely by a failing type check. All restored tests passed. Rust was faster for all 12 matched mutation cycles; Blood checks the unchanged project 2.3x faster, but median full cycle was 1.97x as long. Blood binary was 35% smaller; local working footprint was 2.22x larger, excluding compiler distribution. Child process CPU totals for measured phases Rust 6.11 s and Blood 17.97 s. These are finite developmental results, not independent third-party reproduction or confidence intervals. RSS collection was unavailable; no peak RAM or power claim.

## Reproduction and boundaries

[Protocol](../../docs/blood-receipt-language-protocol.md), frozen source commit b776f1ab665a9cd1bdf2d7402e593ccd853558b8; independent oracle/runner frozen in e8365079baa4a55f10b3e74e9527f18e61f338f1. Rust gate is byte-identical to the existing reference. Prior-equality defect uses inverted equality rather than deleting the match guard to avoid an unreachable branch; fixed in the runner before timed measurement, with no change to outcome thresholds. An initial non-timed build/type-check and native test confirmed language/toolchain compatibility after protocol freeze.

Verified compiler artifacts: [Blood v0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) Linux x86_64 archive SHA256 634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab; Rust 1.101.0 official component archives via [manifest](https://static.rust-lang.org/dist/channel-rust-1.101.0.toml), hashes checked for rustc, rust-std and cargo. Debian clang 19.1.7 (3+b1) package hashes verified against the distribution index and signed InRelease. No installer scripts run, no package dependencies, no paid jobs or application deployment.

Run with explicitly located pinned tools (see [runner](../../experiments/x613-receipt-language/run.py)):

```sh
python3 experiments/x613-receipt-language/run.py \
  --rust /path/to/cargo --blood /path/to/blood \
  --clang /path/to/clang --clang-lib /path/to/clang/lib \
  --out /tmp/x613-results.json
```

Run tool children with stripped environment, one build job where configurable and dependency-free source; native tests are development/unoptimized, not release performance. Cold means new local workspace/home with the already installed compiler and standard library; no fetch or global toolchain setup cost. Separate Python oracle is same-author and checks only the finite fault matrix. This does not prove arbitrary input correctness, compiler soundness, performance on large codebases, or isolated external-effect recovery. Actual agent repair and durable crash/restart are specifically **not** tested by this pure component. Artifact receipt includes raw commands' durations and exit codes, hashes and summary.

Next: compare a larger durable journal and restart/reconciliation workload, preserve an independent verifier, and then run blinded matched agent edit/repair trials. Keep Rust trusted core in the meantime. Assess Blood for disposable helper modules only if it wins the full loop with independent correctness.
