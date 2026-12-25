# X41: first Kev-0.8B team-dispatch quality diagnostic

Protocol frozen at commit cfa7d6f5f7328452ca0cad7730b4b2156edc73cc.
Pinned publisher CPU runtime, local FP32, 4 threads, 96 inference calls.
All 96 logged rows matched the independent eligibility oracle and five
deliberately corrupted logs were rejected. No third-party service or
actual dispatch was invoked.

| Policy | Result |
|---|---:|
| First worker | 6/24 correct |
| Exact structured eligibility | 24/24 correct |
| Kev forward order | 21/24, 3 ineligible selections |
| Kev reverse order | 16/24, 8 ineligible selections |
| Kev cross-order agreements | 17/24 |
| Kev binary acceptance of valid candidates | 16/18 |
| Kev binary rejection of invalid candidates | 14/30 |

The model accepted 16/30 known-invalid proposals in direct judging;
reversing the list changed seven decisions. The no-worker choice was
correct in four of six forward cases, two of six reversed. A counterfactual
exact gate would retain 17/18 eligible dispatches forward and 14/18
reversed, rejecting all ineligible workers by definition (no execution
test). The exact baseline finds all 18 eligible dispatches, and all six
none cases without model calls. Standalone acceptance fails.

62.565 seconds total forward time (0.652s/call mean), 2.829s model load;
peak RSS 5,106,764 KiB (~4.87 GiB). The published CPU path used reference
PyTorch kernels. This is not a power result.

Use deterministic eligibility for structured state; a small decision
model might still help interpret ambiguous requests, rank multiple
eligible candidates or propose assignments in a mixed architecture.
Test this separately against sparse/heuristic baselines and an independent
task-outcome checker before adopting it. The 24 worlds are correlated
authored templates, not a broad model result. The comparison changes
question formulation and option count, not exclusively reasoning mode;
no claim that this replicates the decision-judge paper or that these
results generalize to all decision models.

Reproduce with:
```sh
PYTHONPATH=/tmp/kev-runtime:/tmp/kev-src HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 \
python3 benchmarks/kev_decisions/evaluate.py \
  --manifest docs/kev-cpu-readiness-manifest.json --base /path/to/base \
  --adapter /path/to/adapter --source /tmp/kev-src --out /tmp/x41-new
python3 benchmarks/kev_decisions/verify.py /tmp/x41-new
```
Asset preparation and pinned dependencies are in docs/kev-cpu-readiness.md.
Raw outputs, metrics and runtime are retained in this directory.
