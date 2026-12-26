# X287: exact query projection without enumerating every hidden world

X286 models possible worlds and only asks about x or y when the requested
quantity q is not fixed. This scales poorly if all hidden assignments are
explicitly enumerated. Test whether exact state merging preserves query
partitions and feasible-world multiplicity while saving compute. This is a
typed finite linear-integer workload; no language interpretation or actual
model call in this follow-up.

Freeze 24 synthetic cases: four families × six seeds 0..5. n=8+seed%3,
each integer variable in 0..3 for n=8/9 and 0..2 for n=10. Two clarification
candidates x0,x1; fixed query coefficient vector. Generate using Python
random.Random(28700+100*family_index+seed); draw a feasibility witness and
dense signed coefficients from -3..3. Symmetric: one sum equality with
RHS from witness, query all-variable sum for even seeds or first-half sum
for odd. Sparse: one equality involving first three variables, q=x0+x2,
all later variables irrelevant. Dense: two signed equality rows and signed
query, RHSs from witness. Conflict: same sum row twice with RHSs differing
by one. Retain duplicates or negative results, no selection based on
outcome. These are controlled families, not independent real-world tasks.

All solvers use exact integer arithmetic and the same safe bound pruning:
a prefix whose residual equality target lies outside min/max achievable
by unassigned suffix cannot be feasible. Compare:
1. Pruned recursive depth-first exhaustive enumeration in original variable
order, streaming exact feasible-world count and projected q/clarification
sets (no materializing entire worlds).
2. DP merging equal partial state keys (all equality sums, q sum, x0 and
x1 value or unassigned sentinel), accumulating multiplicities, original order.
3. Same DP but hidden variables x2..x(n-1) first, then x0,x1 to postpone
clarification state branching. No outcome-adaptive order.

All produce feasible world count; sorted exact q set; for each x0/x1
response, set of possible q; worst residual distinct q counts; action:
CONFLICT if no worlds, ANSWER if exactly one q, else ask x0 or x1 minimizing
worst residual q count (ties x0). Independent third implementation uses
unpruned Cartesian product and independently aggregates projections.
Compare all 72 solver outcomes and deliberately corrupted counts,
partitions, actions, omitted receipts and source fixture. No model calls,
power or paid compute.

Metrics: exact outcomes, total attempted variable transitions (including
pruned failures), retained states/transitions, CPU/wall per solver including
setup, whole process RSS if available, peak logical live records (not bytes,
DFS stack and projection vs DP frontier plus next frontier and projection;
report separately). For DP compare output against DFS and independent oracle.
Acceptance per DP arm: zero output discrepancy; >=80% fewer total
variable transitions and >=2x aggregate CPU speedup vs pruned DFS; report
family-specific costs and where DP loses. Hidden-first versus original DP
comparison descriptive (not an adoption threshold). Resource results use
this implementation and workload only, not wall power or proof of general
superiority. No extrapolation to general constraints or NLP.

Run `python -m tools.x287_projection --output /tmp/x287`
then `python -m tools.x287_projection_audit --output /tmp/x287`.
