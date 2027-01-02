# X664: actual Dory on fresh SciQ supplied-evidence questions

[Protocol](../../docs/sciq-evidence-routing.md) preregistered at
efce20b9d8c1eea9395fde87a9ea2dfbfad8ea4a; implementation and evaluator
frozen at bda79f2b1856ad7150fb052cb052f83df9641605;
24 prompt hashes bound at 23e0e64407d9eb4edac20e5cb710364f693ea688.
Raw predictions frozen **before label scoring** at
7b40eaf77a1baaa368eb2f5efe33f4f9fa353179. Exact pinned SciQ test Parquet
identity and 1000 rows verified. Initial HF 429 had Retry-After 44 seconds;
waited 50 seconds and retrieved the exact file successfully, no bypass.
Model weights and runtime restored and verified; no external text copied
to the repository. Selected six distinct unique-literal and six other
support rows by target-identity-independent hash order, 24 views,
78–309 input tokens. All 48 actual Dory Q4_K_M constrained forwards
completed at one/two loops, six CPU threads. No retries.

| Arm | Correct both-order tasks /12 | Wrong | Holds | Forward CPU seconds |
|---|---:|---:|---:|---:|
| Unique literal only | 6 | 0 | 6 | not measured |
| Dory one loop | 12 | 0 | 0 | 279.368 |
| Literal then one loop (retrospective selection) | 12 | 0 | 0 | 165.785 estimated |
| Dory two loops | 12 | 0 | 0 | 351.629 |
| Literal then two loops (retrospective selection) | 12 | 0 | 0 | 213.657 estimated |

Both depth-specific routers meet the preregistered narrow qualification:
the literal rule would replace 12 forwards, preserving all source-label
agreements. Counterfactual per-view CPU sums suggest 40.7% and 39.2%
less forward CPU respectively, not measured routed process speedups.
CPU per accepted one-loop result 23.281 direct, 13.815 estimated routed.
Two loops added 25.9% measured forward CPU, zero gains; fail depth
preference gate. Literal answers are not evidence of logical entailment,
scope authority or general correctness. No model release in operation.

Full process CPU/wall/peak child RSS: one loop 281.669s/48.889s/
3,310,904 KiB; two loops 353.213s/60.598s/3,338,508 KiB. Setup:
download/check 108.628 wall s, runtime checkout/build 79.444 wall s,
link 1.149s; setup CPU and literal-only runtime not measured. Reported
per-view CPU excludes model load, startup, router overhead. Independent
[recount](audit.json) matches all outcome counts and literal boundaries.
Five targeted regressions pass (including invalid label and duplicated
raw prediction rejection). No energy claims.

The original paper explicitly omits the correct supporting paragraph
from the standard multiple-choice benchmark because it makes questions
easy. This intentionally supplied-evidence panel is a 12-row
development diagnostic, not standard SciQ accuracy, a random cohort,
causal architecture comparison, or contamination-free evaluation.
Neither answer correctness nor agreement alone is an authorization
decision. Next measure an actual reduced-inference route and Inkling
descriptive transfer, then independently freeze a larger document-
disjoint cohort before any adoption claim.

## Reproduce

Download the pinned source specified in the protocol to a local
file; reproduce without distributing its text.

    python -m tools.x664_sciq prepare /local/sciq.parquet /tmp/x664
    python -m tools.rehydrate_cpu_models --workspace /path/to/disk/models --backend dory
    python -m tools.x664_sciq execute /tmp/x664 /path/to/disk/models
    python -m tools.x664_sciq score /local/sciq.parquet /tmp/x664
    python -m tools.audit_x664 /local/sciq.parquet /tmp/x664
    python -m unittest discover -s tests -p 'test_x664_sciq.py'
