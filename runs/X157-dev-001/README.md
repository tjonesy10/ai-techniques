# X157 — active evidence recovery before asking

**Registered gate passes in a typed synthetic world.** A budgeted decision tree recovers exact effects without asking in 432/576 possible worlds, versus 359 for greedy information gain, with no incorrect effects or unauthorized/obsolete reads. It recognizes an unrecoverable case before wasting a lookup.

[Registered protocol](../../docs/active-argument-evidence-policy-protocol.md) • [audit](audit.json) • [argument evidence contract](../../docs/argument-evidence-contract.md)

48 frozen cases across four families ×12 possible referents, each replayed with both reply and no reply possibilities. A public supplied observation table describes authorized/current read-only sources, effects, and integer read costs; the hidden actual world is only used to respond to requested reads. An effect can be a denial, so independent acceptance includes correct denial rather than falsely counting it as execution. No real tools, user requests or language parsing.

| Policy | Asked /576 | Correct terminal with reply /576 | Correct terminal without reply /576 | Reads | Read units | Hypothetical cost |
|---|---:|---:|---:|---:|---:|---:|
| Immediate ask | 576 | 576 | 0 | 0 | 0 | 18,720 |
| Cheap-first reads | 225 | 576 | 351 | 1,493 | 3,056 | 10,368.5 |
| Greedy information gain / cost | 217 | 576 | 359 | 1,028 | 2,463 | 9,515.5 |
| Finite horizon DP | **144** | 576 | **432** | **868** | **1,934** | **6,614** |

30.49% lower composite cost than greedy (cost assumptions: ask=20, probability no reply=.25, unresolved penalty=50). 73 fewer asks; 21.5% fewer units, 15.6% fewer reads; no-response terminal outcome rises from 62.3% to 75%. Across nine fixed-policy sensitivity combinations DP remains cheaper here, including the low ask-price case. These are hypothetical units, not measured money/time saved. When the user never replies, all 144 unrecoverable worlds remain unresolved; never invent completion.

| Family | Greedy without reply /144 | DP without reply /144 | Greedy read units | DP read units |
|---|---:|---:|---:|---:|
| Partial clues | 144 | 144 | 528 | 516 |
| Complementary clues | 111 | 144 | 727 | 698 |
| Stale/denied decoys | 104 | 144 | 788 | 720 |
| Unrecoverable | 0 | 0 | 420 | 0 |

The planner minimizes uniform expected cost over an explicitly known finite observation model, so the optimality check does not prove that a real agent knows the world or its source reliability. It evaluates 6,013 cached planning states. Measured first runtime for all 48 cases per policy .0015/.0101/.0505/.0368s, repeats .0011/.0055/.0395/.0207s; tiny shared process, peak RSS 13,696 KiB. No expectation of scaling this tree search to large world sets without pruning or approximation. Independent evaluator replayed 4,608 world/reply outcomes, checked DP on reachable choices against an independent recursion, validated baseline policy choices and budget/source/effect contracts, rejected six deliberate receipt corruptions. Two compressed receipt files byte-identical.

**Next:** supply a misspecified/noisy source observation model and exact verification boundary before applying it to text; use a parser that produces candidate evidence, not an oracle compatible-world list. Test missing user reply, changed evidence and real evidence acquisition separately. A useful valid read must be cheaper than human interruption, but an unverifiable effect still cannot be released.

```sh
python -m tools.x157_run runs/X157-dev-001/fixture.json /tmp/x157-a.json.gz
python -m tools.x157_run runs/X157-dev-001/fixture.json /tmp/x157-b.json.gz
python -m tools.x157_audit runs/X157-dev-001/fixture.json /tmp/x157-a.json.gz /tmp/x157-b.json.gz /tmp/x157-audit.json
```
