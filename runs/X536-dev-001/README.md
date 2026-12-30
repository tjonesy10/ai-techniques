# X536 — Durable conversational calculation handoffs

Six correctness gates passed; the economic gate did not. Actual annotated financial dialogues now exercise the same source-bound, transactional calculation worker used by X523. Even where previous answers provide exact reusable computation, rechecking a short calculation is cheaper than retrieving and verifying its prior receipt.

[Protocol](../../docs/conversational-dag-handoff-protocol.md) frozen at [e246be2](https://github.com/tjonesy10/ai-techniques/commit/e246be2bf515d352cee5ec85a8ee2ffe1ae216f0). [ConvFinQA author source](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), pinned archive SHA256 in protocol and result. The development set was previously used in this repository, so this is retrospective downstream execution qualification, not held-out language inference. Source labels determine candidate programs; neither arm interprets the questions. All values are formal numbers, not validated financial units. No raw source text is published.

421 actual dialogues screened, 48 distinct selected report filenames. 196 dialogues held for ambiguous or missing table-cell operands, 69 for no adjacent strict prefix, 14 dead/unbound intermediates, six invalid cell banks, four operand syntax, seven unsupported operations/syntax, three binding failures, 39 duplicate report filenames and 35 over cap. Selection is source/program-only before answer equality; 52 literal cell turns and 105 arithmetic turns per arm, all independently agree with published answers at the frozen rounding threshold.

| Metric | Direct | Prior receipt reuse |
|---|---:|---:|
| Exact arithmetic receipts and read/replays | 105 | 105 |
| Literal cell observations, no DAG release | 52 | 52 |
| Reference or publisher disagreements | 0 | 0 |
| Strict prefix handoffs reused | 0 | 50 |
| Candidate operations | 166 | 111 |
| Rehashed invalid receipts held | 315 | 315 |
| Wrong receipts accepted by terminal-only control | 265 | 265 |
| Real committed/unacknowledged exits recovered | 12 | 12 |
| Previous receipt held after unchanged-source revision | 48 | 48 |
| Candidate CPU seconds including prefix-read validation | 0.01130 | 0.04672 |
| Full parent + child CPU seconds incl. shared setup per arm | 1.43242 | 1.51091 |
| Wall seconds excluding shared 0.191 s setup | 1.242 | 1.325 |
| Total database bytes across 48 per-dialogue DBs | 3,145,728 | 3,145,728 |

Both modes produced canonical receipt digest `11fedf5fae03b602563fa90d4b37109d12d230f0aca20b7cf8f0a87d48b1c357`. Prior receipts cut candidate operations by 33.1% but raised candidate CPU 4.1x and total CPU by 5.5%. The existing full verifier recomputes the entire program before publication in both modes; this is intentional, not a claim of avoiding verifier work. The extra transactional read dominates short arithmetic. Controls mutate the claimed task, source or initial quantity; even when ending numbers match, a correct receipt must establish computation and scope. A new source version holding identical numeric cells invalidates the last receipt in all 48 dialogues.

Reproduce:
```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 240 python3 -m tools.x536_conversation_dag /tmp/convfinqa.zip runs/X536-dev-001/result.json
python3 -m unittest discover -s tests -p test_x536_conversation_dag.py -v
```

Fixture-supplied HMAC and local SQLite are trusted; not authentic user authorization, actual source integrity, financial dimensional correctness or deployed security. Source snapshot contains parsed numeric cells rather than all document text; unique numeric matches establish an operand binding only within that restricted surface. No claims about understanding or multi-day deployment. No model forward or energy measurement. Keep direct arithmetic; use the admitted real conversation trajectories for explicit source-cell proposal and correction when an actual model backend is available. Outside the admitted family, hold rather than invent a missing cell. 

Verification: all 4,597 corpus records, 61 pinned resources, preregistration, generated findings/frontier/site, internal links and diff checks valid. Full pinned regression 604 tests discovered, 603 passed and one skipped; three targeted tests passed.
