# X286: query-aware clarification with possible-world certificates

After X285, distinguish whether a particular query is identified from whether
all hidden state is known, and distinguish asking a useful question from
generic abstention. Synthetic explicit integer-constraint diagnostic, not
an external language benchmark. Variables x,y,z independently range over
inclusive integer intervals 0..5 or smaller. Observations are linear
equalities. Requested quantity q is a linear expression. Allowed actions:
ANSWER (exactly one feasible q), CONFLICT (no feasible world), ASK_X or ASK_Y.
If multiple q remain, choose the single clarification minimizing the maximum
number of distinct q values remaining over every possible response; ties ask
x. An answer action does not supply the numeric value; it only classifies
sufficiency. This criterion is worst-case single-question utility, not
probability/expected value or actual human clarification.

Freeze 8 generators × 8 values of k=0..7, total 64 cases, with deterministic
bounded parameters and query scaled by k+1. These are repeated
family variants, not 64 independent semantic domains. Families: query fixed but hidden state free; boundary
forces fixed q despite rank deficiency; contradictory equalities; q varies
only with x; q varies only with y; different variable domain widths and both
vary; swapped width; correlated variables with linear sum. No label
selection from results. Exact enumerate feasible worlds, compute query
range/witnesses and partitions for x/y; exact action and scores. Baselines:
conflict/answer from exact feasible state count then first x (state-count),
and conflict/answer from exact query count then ask the variable with more
distinct feasible values (ties x). Both use oracle state/projected counts,
so not fair runtime comparisons; report combined census CPU and separate model inference costs. Independent auditor
reconstructs each equation and loops manually over bounds (not shared
enumerator), checks extrema and partition counts and actions; tamper
controls for altered observations, infeasible witness, changed q, wrong
ask and dropped outcome.

Actual Dory1/Inkling3: choose k=1 and 6 from each family (16 cases), same
explicit bounds, equations, q and decision rule. Two arms: plain prompt
vs same prompt plus independently computed extreme feasible assignments
and their q values, or "No feasible assignment" for contradiction. This
exposes solver evidence, not a pure LLM capability improvement. No
partition score or recommended action in prompt. Four letter choices
reordered by seeded hash of case ID then exact reversal, 64 forwards per
backend (16×2×2), same CPU harness six threads 512 context and 900s cap;
raw and restricted. No external effects or actual interactions. Report
exact presentation /32 and both-order /16, false ANSWER on varying/conflict,
false conflict, correct ask actions on ambiguous cases, relative CPU,
tokens, whole RSS and paired gains/losses. Evidence adoption vs direct:
>=3 net both-order gains, <=1 regression, no extra false ANSWER, >=12/16
both-order correct. Regardless of outcome exact solver retains authority.
No power or paid compute. Independent auditor rerenders exact prompt
hashes/order and labels, checks 128 actual receipts, compares both arms
and baselines; rejects altered labels/actions/order/receipt counts. No
claim of real language interpretation or calibrated uncertainty.

Reproduce `python -m tools.x286_clarify --workspace /path/to/models --output /tmp/x286`,
then `python -m tools.x286_clarify_audit --output /tmp/x286`.
