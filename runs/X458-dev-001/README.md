# X458 — Evidence-constrained recurrent program induction

[Preregistered protocol](../../docs/wsp-induction-protocol.md), [freeze](freeze), [score](score.json), [independent audit](audit.json), [selection audit](selection-audit.json), [fixtures](fixtures.json), [full receipts (gzip)](receipts.jsonl.gz). Development simulation of typed finite-state rules with known state/event vocabulary; no learned language model or real-world evidence.

All six frozen gates pass. At the same four authority queries/table, targeting the first blocked transition of development sequences yields 117/288 correct full test traces versus 69/288 from passive probes, a 69.6% relative improvement; both have no wrong releases under the assumptions. Full coverage still requires 234 total queries. No-query defaults incorrectly release most cases.

| Policy | Correct released / 288 | Wrong released | Holds | Correct prefix steps / 3816 | Queries |
|---|---:|---:|---:|---:|---:|
| Latest/default | 51 | 237 | 0 | 412 | 0 |
| Majority/default | 58 | 230 | 0 | 331 | 0 |
| Partial | 43 | 0 | 245 | 223 | 0 |
| Passive | 69 | 0 | 219 | 613 | 96 |
| Active | 117 | 0 | 171 | 1107 | 96 |
| Complete | 288 | 0 | 0 | 3816 | 234 |

Independent checker reconstitutes 1,728 decisions and 3,456 full neural traces (all four conservative policies x 24 tables x 12 sequences x three dtypes), including absorbing unknown, EOS and excess loops. It checks actual array byte digests, not just argmax; corrupted digest rejected. After measurement an additional read-only audit independently replays all 144 policy/table query choices and confirms constant query receipts, not a new score. Two focused unit tests cover contradictions, immutability, malformed/range/duplicate queries and the limitation of a false singleton. Full repeat has byte-identical fixtures and receipt rows. Unknown is an absorbing state represented in weights, not an output claim about the original machine; no external solver participates in forward execution.

The active direct method costs 0.01516 s induction and 0.00080 s direct walk across 288 cases; compilation adds 0.00710 s and three-precision rollouts 1.29210 s (~80x induction + direct combined, or ~1,607x direct walk alone; these compare three dtypes with one lookup, not matched single-dtype speed). Total weight storage across 72 active numerical artifacts 3,685,234 bytes (all dense arrays, not simultaneous resident storage). Full measurement 5.80 CPU/wall seconds, peak RSS 42,072 KiB. Verification and deterministic repeat are extra local work; simulated queries have no real source latency. A correct exact program is still the economical default. No actual power measurement or paid compute.

**Boundary:** nonconflicting observations are assumed accurate. A wrong singleton can silently encode a wrong transition; neither numerical agreement nor consensus on one source proves truth. Query answers are trusted synthetic ground truth; this excludes misidentified states and changing world dynamics. Active policy uses biased development sequences, not test sequences; 24 synthetic tables are not external validation. Next investigate state identification with only observable outputs, conflicting histories and required counterexamples; do not expand the compiler before demonstrating a hybrid advantage.

Reproduce on CPU:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x458_wsp_induction.py /tmp/x458-repeat
python3 tools/audit_x458_wsp_induction.py /tmp/x458-repeat
gzip -dc runs/X458-dev-001/receipts.jsonl.gz | cmp - /tmp/x458-repeat/receipts.jsonl
cmp runs/X458-dev-001/fixtures.json /tmp/x458-repeat/fixtures.json
python3 tools/audit_x458_selection.py runs/X458-dev-001
python3 -m unittest discover -s tests -p test_wsp_induction.py
```
Receipt uncompressed SHA-256: eec370ac6f672e42e69595c3ca60bb145e11b3f0abdd40956fbf4c9919731773. Gzip is lossless, stored instead of the 1.5 MB text duplicate.
