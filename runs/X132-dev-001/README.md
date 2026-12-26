# X132: local scope-safe evidence workbench

**Decision:** keep the read-only CLI. Exact source and authority scope checks worked, but direct SQL did not meet the preregistered twofold speed improvement against an already decoded small in-memory journal-scan comparator on the first run. It met that ratio on repeat; retain both. No new inference or human review.

[Protocol](../../docs/evidence-workbench-protocol.md) · [Registration](preregistration.json) · [Runtime](../../runtime/evidence_workbench.py) · [Independent summary](summary.json).

All 933 scoped current/historical source lookups, 311 history listings and current inbox independently matched the X131 source byte archive and authoritative state. The actual CLI summary, inbox, case, history, source and opt-in UTF-8 text commands succeeded. Current board: 67 published, 155 unreviewed, 10 reviewed-insufficient, 79 unavailable. 79 current source requests and 16 stale historical tickets displayed separately. Historical releases are explicitly historical; missing current evidence never inherits historical bytes. Unknown and wrong scopes held; deletion and byte mutation of currently published source held with no publication or evidence text. Original database SHA-256 unchanged.

| Query batch | First | Repeat |
|---|---:|---:|
| Direct scope SQL, includes byte checks | .01435s | .01127s |
| Scan decoded journal observations, includes byte checks | .02295s | .02481s |
| Scan setup, separately | .00898s | .00699s |

727,740 observation checks in comparator; direct indexed row lookup avoids broad scan but the short in-memory list remains cheap. Direct / scan .625 first vs .454 repeat; primary .5 gate fails, even though including setup makes direct faster than factor two. Candidate .430s wall / 21,988KiB parent peak, repeat .348s / 21,936KiB, audit .115s / 33,292KiB. All five correctness/operational gates pass; time gate fails; 132 tests. Exact deterministic repeat. Receipt SHA-256 `011e5f9f7fd5177605ccf90875cdca762269955fcc23d88bbb8281619c51b408`.

## Try the workbench

Regenerate [X131 archive](../X131-dev-001/README.md), then:

```sh
python -m runtime.evidence_workbench OUT/archive.db summary
python -m runtime.evidence_workbench OUT/archive.db inbox
python -m runtime.evidence_workbench OUT/archive.db case CASE_ID
python -m runtime.evidence_workbench OUT/archive.db history CASE_ID
python -m runtime.evidence_workbench OUT/archive.db source CASE_ID --goal 1 --revision 1 --text
```

Default source output contains only scope/digests; explicit `--text` displays validated UTF-8 bytes locally. Read-only interface, not an authentication boundary, no remote calls. Test with `tools/evidence_workbench_test.py` and `tools/evidence_workbench_audit.py` using protocol inputs. Next: test larger changing datasets and practical decision-specific reviewer tasks, with external factual verification and cost-accounted query/index choices.
