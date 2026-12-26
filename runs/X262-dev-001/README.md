# X262: bounded global cooperative optimality verification

[Protocol](../../docs/tandembench-va-bfs-protocol.md), freeze `47e63d8906a29bd35e149f7f41a2fdd9e750ce42`. [TandemBench](https://arxiv.org/abs/2611.05827v1), pinned CC BY4.0 English source. Twelve label-blind hash-selected short-horizon contexts from200, 96 presentations (retained/removed × four rotations). Underlying world contexts may overlap prior DA. Author VA key provides condition and meta letter, not a correct concrete letter in retained condition; report binary reference only, not exact retained choice accuracy. Candidate never reads keys.

| Policy | Correct /96 | Coverage | Full pairs all eight |
|---|---:|---:|---:|
| Always meta | 48 | 96 | 0/12 |
| Fastest simulated concrete (meta if none) | 48 | 96 | 0/12 |
| Exact BFS, cap 3,000 expansions/context | 32 | 32 | 4/12 |

All 32 answered agree with the binary reference; 16 removed and 16 retained, no false meta. Eight contexts capped (64 presentations abstained); four solved at shortest times 3,6,5,7 steps. Every parsed concrete plan evaluated (224 reached,64 static deadlock). All 96 metadata meta letters matched text. **5/8 gates passed**: coverage33.3%, overall33.3%, and baseline advantage fail. Four paired successes and conditional correctness are promising, not evidence of superior general performance. Simple constant/shortest baselines 50% on the balanced input.

Candidate work: 27,018 expanded states, 47,150 discovered, 951,811 checked joint action pairs, 749,260 legal; CPU 5.195s, peak RSS 103808 KiB (includes input parse and candidate scripts). Independent mutable physics replay performed all12 searches including caps and all288 concrete plan simulations; every search receipt, plan outcome and decision agreed, all four goal witnesses independently replayed. Audit CPU7.623s, elapsed7.704s, peak RSS107776 KiB. Six synthetic controls pass incl deliberately omitted start, unavailable goal cap and invalid witness. Repeat digest `4eba28d4055c703de944ed5c4bfdc5a23a462e91ec22e033adeb0a98b88733aa`. Shared BFS and syntactic action inventory; proof conditional on implemented world and source parsing. No model, real-world actions or power measured.

Next compare admissible lower bounds and goal-directed search under the same expansion cap, including whether bound-based certificates can avoid reaching a free goal already witnessed by a candidate. Keep all eight capped cases in the denominator; do not silently turn caps into meta predictions.

```sh
python -m tools.x262_tandem_search /tmp/tandem-verification-inputs.jsonl /tmp/x262.json
python -m tools.x262_tandem_audit /tmp/tandem-verification-inputs.jsonl /tmp/tandem-verification-answers.jsonl /tmp/x262.json
```
