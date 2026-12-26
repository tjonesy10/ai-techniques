# X133: source-grounded dependency repair

**Result:** all five preregistered gates pass on 216 advisory repair goals. Real package metadata plus a finite symbolic planner gave exact minimum-change repairs, independently checked against actual wheel metadata. This is a bounded maintenance task, not general software compatibility, a security recommendation, or a tested installation.

## Source and procedure

The [protocol](../../docs/dependency-repair-protocol.md) and [preregistration](preregistration.json) are frozen before retrieval/evaluation; [source manifest](source-manifest.json) identifies 29 version-specific API JSON documents and 29 selected wheel-metadata objects (601,076 and 297,711 bytes respectively). Captured December 26, 2026 UTC from the [PyPI JSON API](https://docs.pypi.org/api/json/); dependency semantics follow the [PyPA dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/) and [core metadata](https://packaging.python.org/en/latest/specifications/core-metadata/). Package data are source-reported declarations; actual artifacts were not installed or run. Selected artifact may not represent every distribution. No extras, platform tags, installation hashes or vulnerabilities included. Python 3.10/3.11/3.12, Linux CPython, fixed 12-package inventory with eight seeded synthetic scenarios, all nine target root pairs.

Reproduce from a saved byte-identical snapshot (fresh API responses can change; compare manifest before evaluating):

```bash
python -m tools.x133_fetch /tmp/x133-assets
cmp /tmp/x133-assets/manifest.json runs/X133-heldout-001/source-manifest.json
python -m tools.x133_run /tmp/x133-assets /tmp/x133-out
python -m tools.x133_audit /tmp/x133-assets /tmp/x133-out/receipt.json /tmp/x133-out/audit.json
python -m tools.x133_run /tmp/x133-assets /tmp/x133-repeat
cmp /tmp/x133-out/receipt.json /tmp/x133-repeat/receipt.json
```

Python 3.12.16 and packaging 26.4. Candidate reads version-specific JSON, checks source hashes/identities and compiles requirement markers and version constraints into allowed domains. Branch-and-bound minimizes changed versions, including fixed roots, with fixed deterministic tie rule. Independent evaluator reads wheel header metadata (email parser) and exhaustively enumerates all root-pinned portfolios once per environment and target pair. Both use the same packaging grammar implementation, so this is independent search/data extraction, not independent specifier semantics.

## Results

| Policy | Valid declared plans | Changes when newest plan is valid (96 goals) |
|---|---:|---:|
| Change target roots only | 54/216 | not recorded |
| Set newest catalog version for all other packages | 96/216 | 642 |
| Minimum-change planner | 216/216 | 174 |
| Independently enumerated optimum | 216/216 | 174 |

Every optimal assignment and citation matched; API and selected wheel constraint semantics matched in all three environments. Candidate proposed 540 total changes (2.5 per goal); on the 96 valid newest-plan goals it reduced changes by 72.9%. All goals feasible, so this external workload does **not** exercise catalog-unsatisfiable results. A separate post-run narrow unit regression tests infeasibility. No claim about actually deployed packages, downgrade safety or recommended versions.

Candidate traversed 5,904 partial nodes and 288 complete leaves versus 52,488 full assignments in amortized exhaustive evaluation (88.75% fewer nodes than full assignments, unlike equal operation types; leaves 99.45% fewer). Candidate elapsed 0.0604 s, repeat 0.0584 s; independent audit 0.4156 s including validation and scoring. Candidate peak RSS 21,872 KiB; audit 22,800 KiB. Network setup was not timed; these are local execution diagnostics, not full-system costs or watts.

One example (synthetic existing inventory, Python 3.10): fixed root versions Requests 2.27.1 and HTTPX 0.24.1 require changing root versions plus charset-normalizer to 2.0.12, urllib3 to 1.26.18, httpcore to 0.17.3, and h11 to 0.14.0. Both blind baselines fail. This is a demonstration of historical declared compatibility, **not advice to install the historical versions**; security and other requirements are deliberately outside this test.

## Verification and implications

Seven candidate negative controls held (mutated API/wheel, missing wheel, swapped identity despite changed manifest digest, wrong goal, forged citation, invalid version). Actual repeat receipts byte-identical. The independent audit is the release gate; the candidate output is only a draft. No actual action was taken. See [summary](summary.json) and report hashes in the run record.

Next useful work: connect this kind of independently checkable draft to versioned evidence board and proactive review inbox; when a real source revision or desired goal changes, avoid acting on old plans even when the text appears identical. Compare full replay versus selective revalidation, and include explicit source-unavailable and impossible-plan cases. Do not treat this finite catalog as a general resolver or security checker.
