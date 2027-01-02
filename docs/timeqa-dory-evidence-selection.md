# X662 — Dory evidence packet selection

On the fixed X658 qualification panel, retain the seven X661 nonaligned
rows as holds. Re-run X661 source/support bindings. For each of the five
aligned rows construct four options: the frozen blind support sentence
packet and three contiguous windows of the same sentence count, disjoint
from the support, ranked by descending unique question word overlap
then year overlap then ascending start index. Distractor windows may
overlap each other; no publisher target text is consulted in construction.
This is an oracle-assisted evidence discrimination diagnostic, not open
answer accuracy or retrieval of support from a full document. Distractors
are not independently certified semantically wrong. Score exact support
packet identity only. Compare lexical ranking (year overlap second; ties
hold), first choice, and actual Dory Q4_K_M at one and two recurrent loops.
Two options orders (rotate by row index, then two extra positions), explicit
A–D restricted logits. No search, generated answers or weight tuning.
Freeze packet/prompt digests before inference; no raw source text in repo.
Actual tokenizer precheck logs each view; hold entire pair if either
exceeds 1024 tokens. No truncation or replacement. Whole panel denominator
five; require all ten forwards per depth, both-order support selection
at least 4/5 and strictly better than lexical for an accuracy qualification,
with separate cost comparison (CPU per both-correct). No adoption claim.
Six CPU threads; 600 wall seconds per arm, 6000 cumulative inference CPU
seconds, setup separately measured. No paid resources or power measurement.
Report all holds, failures, exact token counts and costs. Reserve untouched.
