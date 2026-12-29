# X481: active counterexamples and revision-bound text skills

[Preregistered protocol](../../docs/wsp-active-skill-protocol.md). Fresh synthetic public [PROSE task subset](https://github.com/microsoft/prose-benchmarks/tree/8e3349ae8575c2615926b76170b287b6dddb5a73) under CC BY-SA 4.0, copyright Microsoft 2018. 16 metadata-eligible tasks, four shape and two size exclusions, ten included, 30 initial demonstrations, 62 candidate query inputs, 136 untouched distinct input tuples. This is an observation-budget comparison with simulated corrections from the published labels, not an interactive user study. No raw rows, fitted programs, database or per-row receipts committed.

| Policy | Labels added | Top correct / wrong / held | Top exact tasks | Consensus correct / wrong / held | Candidate ceiling |
|---|---:|---:|---:|---:|---:|
| Initial | 0 | 102 / 34 / 0 | 8/10 | 86 / 0 / 50 | 114 |
| Active disagreement | 20 | 113 / 23 / 0 | 8/10 | 110 / 22 / 4 | 114 |
| Hash order | 20 | 96 / 1 / 39 | 8/10 | 82 / 0 / 54 | 97 |
| Shortest input | 20 | 113 / 23 / 0 | 8/10 | 102 / 22 / 12 | 114 |
| Full query pool | 62 | 96 / 1 / 39 | 8/10 | 93 / 0 / 43 | 97 |

Four of six gates pass. Active improved top-ranked row exactness over initial and hash but tied shortest input and made 22 additional wrong predictions compared with hash. Its consensus precision fell to 110/132 (83.33%) despite 97.06% coverage; initial consensus was 86/86 correct. Both primary quality gates fail. Full-query consensus 93/93 correct, 68.38% coverage, with 42 more simulated labels than two-query policies. This narrow result does not establish broad safety or optimal cost. More labels may reduce coverage; they do not guarantee improved semantic generalization.

## Error analysis (post-score, no adaptation)

The 39-row UserAgent task accounts for 22 wrong consensus predictions in both active and shortest-input policies. Initially only four of those 39 consensus predictions were released, all correct; after two labels both arms made 17 correct and 22 incorrect unanimous predictions. Hash encountered a conflicting observation that left the fitted pool empty after its second query; every subsequent full-pool revision also produced no candidate, and both held all 39 untouched rows. Finite search pruning and missing language constructs may both explain emptiness; it does not prove the transformation is out of the entire DSL. An unknown hypothesis must remain possible even when all fitted candidates agree. On a different UserAgent task (24 rows), active disambiguation improved consensus from 16 correct/8 held to 24 correct; shortest-input and hash remained 16/8. The useful signal is task-dependent. Active kept 532/592 pre-query candidate instances consistent compared with 560/592 hash or 544/592 short, but eliminating more candidates did not improve top-ranked quality. There are only ten tasks; 39 rows dominate the failure.

## Durable version boundary

All 122 actual observation updates satisfy five checks: current token accepted, old token rejected, corrupt token rejected, stale CAS rejected, and current token recognized after close/reopen. 162 SQLite history rows (40 initial plus 122 updates) independently re-bound to evidence and program bytes; 610 check receipts; all 40 corrupted receipts rejected. Database 69,632 bytes. Neither this identity guard nor a compiled bank fingerprint can prove a fitted candidate implements intended semantics. No neural forward or external side effect was executed. No claim of crash recovery beyond orderly reopening, no cryptographic signer/authentication policy, no untrusted database mutation guarantee.

## Cost and next decision

CPU primary 17.905 s, repeat 17.744 s, independent audit 3.735 s; main RSS 31,596 KiB. Initial fit 1.096 s. Incremental refit (from scratch with all observed labels) active 2.311 s, hash 2.983 s, short 2.491 s, full 8.277 s; selection active 0.141 s, passive clocks below resolution. Total registry bookkeeping 0.290 s (all policies). Repeat exact receipt digest `69181587c8ab8c08c7a7c32606f93cc147865e57ee271bb0bb9a246c475ae5e0`. No measured energy, user review time or claimed economic advantage.

Do not promote the active or fitted consensus policy. Keep exact observation history, version-bound artifacts and a distinct abstention decision. Next test explicit misspecification probes: distinguish queries that split current candidates from novel input shapes that test the family itself. Compare disagreement, feature/shape diversity and mixed suspect-family inspection at matched label budget on a new disjoint external program-by-example corpus or fresh authored systematic held-out operator families; no further tuning on X481. Need an independent guard for scope/semantic adequacy before integrating the registry into the persistent worker. The X480 numerical execution contract does not fix this discovery bottleneck.

## Reproduce

All raw receipts and DBs remain transient. [Aggregate score](score.json).

```sh
git clone --no-checkout https://github.com/microsoft/prose-benchmarks.git /tmp/prose481
git -C /tmp/prose481 checkout --detach 8e3349ae8575c2615926b76170b287b6dddb5a73
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python3 tools/x481_skill.py /tmp/prose481 test /tmp/x481-test.json /tmp/x481-test.db)
python3 tools/audit_x481_skill.py /tmp/prose481 test /tmp/x481-test.json /tmp/x481-test.db
(ulimit -t 240; python3 tools/x481_skill.py /tmp/prose481 test /tmp/x481-repeat.json /tmp/x481-repeat.db)
cmp /tmp/x481-test.json /tmp/x481-repeat.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

51 targeted WSP regression tests passed. Source checkout not included in CPU times; no upstream executable code run.
