# X668: actual Dory inference on X667 reserved cohort

Use the 48 source-question/support-disjoint X667 frozen assessment rows,
42 literal-eligible and six other; no replacement or re-ranking. No tuning
on X667 diagnostic or reserved labels; unmodified X664 normalization and
prompt templates, sorted and reversed views. Same Dory Q4_K_M checkpoint,
six threads, one loop and 1024 context; no inference retries. Compare
(A) hold-all, (B) literal-only, (C) direct two-view Dory, (D) actual
literal-first route, (E) conservative agreement-only where both literal
and direct two-view Dory agree on literal rows; other rows use direct
two-view agreement. All outputs are proposals, not operational releases;
agreement is not independent verification.

The X668 native probe is the X666 probe with only the allowed batch
size changed from 24 to 96; the 12-view mode is unchanged.

Run direct 96 views then routed 12 views in separate fresh processes,
both include source reconstruction and model load. Record parent/child
CPU/wall, RSS, forward counts, setup separately (shared restoration).
No counterbalanced timing or speedup adoption inference from one pair.
Freeze all raw logits, receipt hashes and route/direct views before
reading reserved target identity. Report correct/wrong/hold, literal
wrong cases resolved/damaged by Dory, shared errors, agreement coverage,
matched choices and full CPU per correct. Direct and routed actual neural
outputs must match on the 12 overlapping views for comparison. Report
all failure/overflow; no retries, retuning, or dropping. Qualification
of proposal efficiency only: route at least as many correct, no more
wrong, >=25% lower actual parent+child CPU, 96/12 forwards and exact
overlap. Unconditional route remains disqualified by X667 independently
of this panel. Same-author separate algorithmic recount only. 1200s
setup, 600s wall / 3600s CPU per arm; local CPU, no paid compute or power.
