# X81: quota-limited contextual bandit feedback

## Outcome

Fresh lab hash split of the bundled [scikit-learn digits dataset](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html): 900 specialist-fit, 450 policy learn, 447 heldout. It is a subset of the original UCI test set, not original train/test replication. Source byte hash 87ff0c9e40dc7e2c0e34e7257799c2e3f3aec1a016363bb11cad869ec428a826; no identical pixel overlaps excluded. Compare clean and paired artificial 2x2 occlusion, not independent domains.

| Condition | Rich calls / 447 | Random | Uniform feedback | Adaptive feedback | Cheap margin | Full feedback | Hindsight oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| clean | 111 | 377.38 | 408.00 | 408.00 | 408.00 | 408.00 | 444.00 |
| clean | 223 | 399.25 | 436.00 | 436.00 | 436.00 | 436.00 | 444.00 |
| mask | 111 | 347.88 | 371.88 | 374.00 | 374.00 | 374.00 | 431.00 |
| mask | 223 | 374.75 | 405.75 | 407.00 | 407.00 | 407.00 | 431.00 |

Numbers are mean correct across eight seeds for learned/random policies and exact counts for deterministic controls. Always cheap: clean 355, mask 323; always rich: clean 442, mask 425. Both rich and cheap classifiers are separately computed and checked. Oracle uses true test labels to choose upgrades then downgrades as required by quota, not implementable without outcome knowledge.

**Adaptive feedback improves learning-time rewards but not the frozen routing decision versus the simple margin.** At exactly 225 rich calls and 450 observed chosen rewards, uniform gets mean 395.50/357.88 clean/mask and adaptive gets 408.88/371.63, respectively. On heldout, adaptive selects the same ranked contexts as simple smallest margin in all four conditions, equaling full-feedback bin ranking despite the latter using twice the labels. Only the uniform masked condition has minor variation; adaptive at 111 rich calls improves uniform by 2.125 correct on average but the fixed margin does equally well. The registered strict improvement gate **fails**. Prefer margin on this workload; no learned routing overhead justified. Hindsight gap remains 36/8 clean and 57/24 mask at the two budgets; a richer cheap context may be worth testing only on a separate source.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python tools/contextual_bandit_learning.py fit /tmp/x81-frozen.json
cmp /tmp/x81-frozen.json runs/X81-heldout-001/frozen.json
python tools/contextual_bandit_learning.py eval /tmp/x81-frozen.json /tmp/x81-rows.json
python tools/contextual_bandit_learning_audit.py /tmp/x81-frozen.json /tmp/x81-rows.json /tmp/x81-report.json
cmp /tmp/x81-report.json runs/X81-heldout-001/report.json
python -c 'import gzip,base64,sys;sys.stdout.buffer.write(gzip.decompress(base64.b64decode(open("runs/X81-heldout-001/rows.json.gz.b64").read())))' > /tmp/x81-restored.json
cmp /tmp/x81-rows.json /tmp/x81-restored.json
```

Registered db1cc49b083bbbd7fbbf9b521926e2d78e88763d, frozen candidate, policies and source identity c15503e98ddc9215eea82042776dbf714b14f7bc, audit-only import fix and guard negative-control refinement 9965d4e50066429fa2cacb1c59395718f688c9b3; no test policy change. 14,400 selected reward decisions, 1,800 full-feedback observations, 894 paired test input rows / 1,788 classifier predictions, 112 policy evaluations, seven corrupt controls rejected. Independent split and dot-product distance implementation/trace/route checks. Refit and test repeated byte-identically; raw receipt SHA-256 8de8fbd18deca8fab969a3754c448dba1b539932e60ba88ea0ac0a1a70e13de3. Candidate 1.424s wall, audit 1.492s, refit 1.548s; peak cumulative child RSS 143,328 KiB. Measured clean cheap/rich scoring .000687/.04830s, masked .000292/.05870s; one batch, no cold import in scoring sub-timing. Candidate precomputed all arm outputs to simulate partial feedback, so quotas are not actual inference savings; full cost, wall power and deployment remain unknown.

No new neural policy training, real action feedback, external deployment, secret benchmark or general RL conclusion. Next focus a different RL family (policy gradient or constrained/budgeted decision) on a new workload or hierarchical split, rather than tune on this test.
