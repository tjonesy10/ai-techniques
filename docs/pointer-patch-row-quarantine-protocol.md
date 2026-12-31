# X570: explicit quarantine and compiled pointer workflow

Development recovery from [X569](../runs/X569-dev-001/README.md). Both
pinned sources contain duplicate op keys; no row outcomes opened or
scored at X569. Retain the entire X569
[protocol](pointer-recurrent-patch-protocol.md) except source admission:
instead of rejecting both files globally, independently decode each
top-level row with object pairs preserved and quarantine the entire row
if any object at any nested position has duplicate members. Count
quarantine separately before checking disabled/eligible flags; do not
interpret a duplicate's first or last value. The raw files remain pinned
and unchanged; use every remaining row satisfying X569's predeclared
eligibility. This is retrospective development, not blind heldout
transfer. Source labels do not control selection except presence of
expected or error. No other changes to gates, budgets, control
construction or decision policies. Independent audit must score row
inventory as well as all eligible outcomes. If both source label types
occur, evaluate error and exact expected cases independently. Record
source discrepancies unchanged, including enabled cases using undefined
or conflicting semantics. Keep direct dictionary/interpreter when it
wins full cost.
