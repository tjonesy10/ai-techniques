# X498: actual Dory model routing at one and two recurrent passes

**4/6 frozen gates; no adoption.** On 32 distinct held-out text instructions with external operands, two passes generated more eligible proposals, but did not improve exact route accuracy and incurred more unnecessary confirmation requests. Independent typed verification plus simulated explicit approval is required; do not authorize a model's choice merely because its calculation is right.

Frozen before any model measurement in [b4c3622](https://github.com/tjonesy10/ai-techniques/commit/b4c3622813b6a73f80beaaa891d2e2aca2b4bcbb), [protocol](../../docs/dory-mixed-router-protocol.md). 32/32 BBH external references matched both independent parsers, source operands disjoint from X496/X497 selected operands. Individual authored commands (16 affirmative, 16 negative/ambiguous controls) are not an independently authored intent dataset. Each proposal executed only as a read-only diagnostic across two policy revisions (64 requests, 24 eligible), with no model access to payloads or gold answers.

| Router | Exact route / 32 | Correct release / 24 | Wrong applicable proposals | Confirmations | Wrong releases | CPU per correct |
|---|---:|---:|---:|---:|---:|---:|
| Canonical-only | 16 | 0 | 0 | 0 | 0 | n/a |
| Char n-gram | 16 | 17 | 16 | 33 | 0 | 0.001351 s |
| Lexical guard + char n-gram | 27 | 15 | 0 | 15 | 0 | 0.001508 s |
| Dory 1 pass | 20 | 12 | 4 | 16 | 0 | 45.944 s |
| Dory 2 passes | 20 | 18 | 9 | 27 | 0 | 30.551 s |

Both depths produced 32/32 valid constrained JSON responses, same 2,596 prompt tokens each and 223/224 generated tokens. Dory 2 accepts 6 more than one pass and 3 more than guarded lexical, but trades off 11 additional confirmations versus one pass and 12 versus guarded lexical. Exact route accuracy stays 20/32. One pass held every affirmative Boolean command; two passes retrieved two but proposed Boolean evaluation for three held controls. Guarded lexical has the best exact route accuracy and least unnecessary requests, but misses nine eligible cases. No wrong releases under simulated consent, which is a constructed oracle, not actual human consent. 186 output/revision/consent mutants rejected; independent recount of 320 receipts against raw generation and policy.

Actual pinned Dory2 GGUF verified SHA-256 ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c; reviewed CPU-only runtime fork c7a2009584dce855eb7dece379010e89f1ceb521 and upstream 616c931e4b6ea7dc8d3f59e2e056d056ffcbd8af, 77 reviewed compile commands, official CMake archive verified. Runtime log confirms override 1/2, virtual n_layer 52/76, KV buffer 24/36 MiB, graph nodes 2,981/4,526. One pass 551.328 CPU seconds including load, 96.857 elapsed, peak RSS 3,305,600 KiB; two passes 549.908 CPU seconds, 95.913 elapsed, peak RSS 3,291,892 KiB. Similar CPU observed in one ordered run; not evidence that more recurrence is intrinsically cheaper. Two passes ~20,264x guarded lexical CPU per accepted observation, no economic adoption. Model load and process CPU included; one shared untimed source/prompt preparation, import overhead and toolchain setup separate, human latency not measured. Model per-release cost amortizes a proposal across two replayed policy revisions (as for baselines); live policy runs may differ. No power readings, no paid compute.

Reproduction: use [runtime review](../../docs/dory-runtime-review.md) to build and verify the exact checkpoint and probe. Source JSONs as in [X497](../X497-heldout-001/README.md). From repository root:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x498_dory_routing prepare /tmp/x498
# run each depth once in isolated minimal environment, timeout 480s
env -i PATH=/usr/bin:/bin:/usr/local/bin HOME=/tmp/dory-isolated/home TMPDIR=/tmp/dory-isolated/tmp LANG=C.UTF-8 /tmp/dory-isolated/probe /tmp/dory.gguf 1 < runs/X498-heldout-001/inputs.tsv > runs/X498-heldout-001/dory-1.tsv
env -i PATH=/usr/bin:/bin:/usr/local/bin HOME=/tmp/dory-isolated/home TMPDIR=/tmp/dory-isolated/tmp LANG=C.UTF-8 /tmp/dory-isolated/probe /tmp/dory.gguf 2 < runs/X498-heldout-001/inputs.tsv > runs/X498-heldout-001/dory-2.tsv
# process-1/2.json obtained using subprocess.run(timeout=480), time.monotonic, getrusage(RUSAGE_CHILDREN) in independent Python processes per depth.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x498_dory_routing score /tmp/x498
python3 tools/audit_x498.py runs/X498-heldout-001
```

Next: stop sweeping loop counts on authored routing controls. Test automatic disambiguation that asks a single targeted question only when multiple materially different typed actions remain feasible, with genuinely independently authored requests, no oracle grants, and error-led analysis. A lightweight conservative local guard is a stronger default than blindly routing every request to a recurrent model. Explore a model's role in uncertain semantic proposals, never in authority.
