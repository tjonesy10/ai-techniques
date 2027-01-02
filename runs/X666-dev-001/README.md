# X666: actual Dory literal-first request execution

**The registered timing gate passed on the previously scored X664 panel.**
This is a fixed development-panel timing reproduction, not a new accuracy
assessment. Use scientific question plus supplied evidence, not the standard
SciQ no-support task.

| Order | Strategy | Actual forwards | Correct paired tasks | Full process CPU (s) | Wall (s) | CPU/correct (s) |
|---|---|---:|---:|---:|---:|---:|
| 0 | Direct | 24 | 12/12 | 245.775 | 42.822 | 20.481 |
| 1 | Literal-first | 12 | 12/12 | 166.288 | 28.918 | 13.857 |
| 2 | Literal-first | 12 | 12/12 | 178.717 | 31.427 | 14.893 |
| 3 | Direct | 24 | 12/12 | 290.693 | 50.245 | 24.224 |

Both paired comparisons exceed the 25% CPU reduction gate: **32.34%
and 38.52%**, with 32.47% and 37.45% lower wall time. All 72 actual
forwards individually match the corresponding X664 view's decision.
Every arm released 12 correct labels, zero wrong, zero held. This is an
actual route process, not a sum of saved forward estimates. Dory loads
fresh for every arm; the same source file, downloaded weights and compiled
runtime are shared. Route skips six pairs entirely after literal support
matching, so it does not need 24 model forwards to obtain 12 choices.
Peak child RSS 3,308,444–3,310,800 KiB, not independently measured
whole-system memory. No reduction in the model's weight memory.

## Costs and limitations

Process CPU includes parent source read, identity check, full prompt
reconstruction, route selection, model child including fresh load, and
both-order merge. Raw results frozen before label grading. Separate costs:
source retrieval 5.134 s wall (0.027 parent CPU), model download/check
106.736 s wall, runtime checkout/build 70.714 s wall, model/runtime
re-verification 3.157 s wall/2.730 CPU, probe link 1.281 s wall/1.275 CPU.
Setup overlaps source download; these stage times are not an observed
end-to-end cold wall. Dependency installation timing and restore CPU
unmeasured, so do not claim complete cold CPU savings. Shared setup
allocation is the same in either arm; if allocating measured fixed
setup costs over N requests, add that cost/N to each arm, reducing relative
savings while preserving absolute request savings. Independent label audit
0.350 s wall/0.357 CPU, separate from online decision time; human review
not measured. No power or paid compute.

Independent audit reconstructed the source prompt and selected subset;
checked raw choice logits, identities, receipt hashes, counts, and exact
original predictions. Six focused regressions pass. The probe differs
from the X655 C++ probe only in an explicit 12/24 expected input count.
Source-local input texts are not redistributed; see the
[registered protocol](../../docs/sciq-actual-routing.md) and
[X664 source admission](../../docs/sciq-evidence-routing.md).
Reproduce by restoring Dory with tools.rehydrate_cpu_models, downloading
the pinned source, executing tools.x666_actual_route setup and execute
in order 0,1,2,3, then tools.audit_x666. Tests:
`python -m unittest tests.test_x666_actual_route -v`.
Repository checks: corpus, resources, preregistration, internal links,
findings, frontier and site consistency, and git diff --check.

**Next:** freeze a larger genuinely question/support-disjoint cohort with
natural (not stratified artificial 50%) unique-literal coverage and evaluate
the same one-loop routing rule without tuning; report its incorrect literal
matches. Prefer actual user-like ambiguity and source-bound acceptance,
not just exact answer scoring. The restricted four-option panel does not
establish that a unique literal match is always correct or authorized.
