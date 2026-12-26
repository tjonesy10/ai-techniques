# X142: frozen context search and constrained tool proposals

Actual local immutable SmolLM2-135M-Instruct checkpoint, native chat template, four fixed prompt variants, constrained one-token choice. Development from historical X136 calibration, 48 cases; fresh 96 BFCL cases disjoint from X136–X139, 48 relevant and 48 irrelevant. Development winner P2 (explicit relevance plus argument names) fixed in [selection.json](selection.json) **before** any fresh test. Models did not call tools, generate arguments, or execute anything.

| Development prompt | Both orders correct / 48 | Relevant / 24 | Irrelevant / 24 | Forward prompts tokens |
|---|---:|---:|---:|---:|
| Short P0 | 1 | 0 | 1 | 14,844 |
| Explicit relevance P1 | 23 | 0 | 23 | 15,900 |
| Schema clues P2 | 24 | 0 | 24 | 19,304 |
| Abbreviated P3 | 20 | 0 | 20 | 13,618 |

| Held-out prompt | Both orders exact /96 | Relevant /48 | Irrelevant /48 | Order flips | Agreed correct / drafts | Total prompt tokens |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 5 | 3 | 2 | 58 | 3/36 (33 wrong) | 29,908 |
| Frozen winner P2 | 48 | 0 | 48 | 1 | 0/0 (undefined precision) | 38,940 |
| Fixed lexical cosine | 48 single-order | 28 | 20 rejected | n/a | n/a | n/a |

P2 improves nominal both-order accuracy by 43/96 and meets irrelevant-rejection gate, but does so by almost always choosing none (95 agreed none, 1 order flip). It fails relevant utility and agreement gates; no actionable gain. The agreement-only P0 drafts have 8.3% precision and 6.25% correct relevant coverage. **Reject prompt optimization as a route to reliable tool routing for this checkpoint and selection objective.** Optimization on accuracy with balanced negatives can still reward all-none rather than task utility; require separate class-specific coverage floors during selection in a future experiment. Do not repair the registered objective after seeing test outcomes. Lexical baseline remains more useful at proposing relevant tools, but still fails reliability requirements. This is a tiny model and one prompt grid, not a general claim about prompt optimization.

Dev 82.408s, test 104.995s, peak 1,253,216 KiB on test; development repeat 80.840s; test repeat 92.272s. Both repeated non-time receipts match byte-for-byte. Independent source, tokenizer/hash, argmax, order, metrics and winner/gate audit covers 768 original prompt receipts (six controls rejected in each split); no independent model inference in auditor. Full receipts contain only IDs, hashes and allowed-choice logits and remain in temporary storage; summary aggregates here. All original checkpoint asset hashes verified before and weights again after scoring. Zero overlength holds. No base or external training; energy not measured.

Reproduction in local pinned X106 Python environment from repository root:
```sh
args=(/tmp/x136-assets /tmp/x136-out/receipt.json /tmp/x137-out/receipt.json /tmp/x138-general/receipt.json /tmp/x139-out/receipt.json /tmp/x106-model)
python -m tools.x142_run "${args[@]}" dev runs/X142-heldout-001/selection.json /tmp/x142-dev
python -m tools.x142_audit "${args[@]}" dev runs/X142-heldout-001/selection.json /tmp/x142-dev/receipt.json
python -m tools.x142_run "${args[@]}" test runs/X142-heldout-001/selection.json /tmp/x142-test
python -m tools.x142_audit "${args[@]}" test runs/X142-heldout-001/selection.json /tmp/x142-test/receipt.json
```
Selection record pins dev receipt; reproduce with the same input hashes, software, four threads and batch eight, without updating the winner. Repeat in distinct output directories. See [protocol](../../docs/frozen-prompt-selection-protocol.md).
