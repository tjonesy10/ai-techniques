# X263: recipe-guided cooperative A* at matched search cap

[Protocol](../../docs/tandembench-va-astar-protocol.md), freeze `662522cdf798457beef14fbc9f4205043ebb3583`. Same twelve development contexts as [X262](../X262-dev-001/README.md), 96 presentations. No fresh contexts, neural inference, or answer keys supplied to candidate. Source key determines binary retained/removed correctness, not exact retained answer choice.

| Policy | Correct /96 | Answered | Complete pairs | Expanded states | Candidate CPU |
|---|---:|---:|---:|---:|---:|
| BFS (3,000/context) | 32 | 32 | 4/12 | 27,018 | 5.195 s |
| A* (same cap) | 96 | 96 | 12/12 | 4,560 | 1.563 s |

All registered gates pass on the development repeat. A* retains all32 previously correct answers and all four previously established optima. Both removed and retained 48/48, no false meta. All twelve contexts solved; goal lengths 13,7,12,7,7,3,6,7,5,10,7,7 in hash order; no reopenings. Candidate: 10,389 states discovered, 166,277 joint action pairs checked, 126,394 legal; 103680 KiB peak RSS. Expansions fall 83.1%, checked pairs 82.5%, candidate CPU 69.9%. Combined candidate+audit CPU 3.699 s vs12.818 s. Memory essentially unchanged.

Independent mutable physical kernel reran all12 search receipts and all288 plan timings, replayed every goal witness, and agreed across every search and binary decision. Audit CPU2.136 s, wall2.202 s, peak107408 KiB. Five synthetic controls prior to run, including exact BFS lower-bound comparison on tiny reachable states. Identical repeat receipt SHA256 `7af0067740451764939e0d27cc083e10af6073d0597c129529e149d16c87c138`. Both kernels share the heuristic, scheduler, action inventory, and parser; neither independent agreement nor this development result establishes general admissibility/optimality beyond the modeled assumptions.

Next freeze this implementation unchanged on fresh hash-selected contexts under the same cap, including matched BFS and independent physical replay. No model inference, real-world action, or power measured.

```sh
python -m tools.x263_tandem_astar /tmp/tandem-verification-inputs.jsonl /tmp/x263-receipts.json
python -m tools.x263_tandem_audit /tmp/tandem-verification-inputs.jsonl /tmp/tandem-verification-answers.jsonl /tmp/x263-receipts.json /tmp/x262-receipts.json
```
