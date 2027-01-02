# X674: actual Dory paired-evidence and recurrent-depth qualification

**Two loops qualify on this development panel.** All 96 actual forwards
completed on 12 original X672 qualification cases, never the 48 reserve.
The preregistration and implementation were committed at
`3c5c5f916582679ebb709d1f36580b780b438bb5`; complete raw prediction
receipts were committed at `8261cc82ca9e62e9ce15851a32c81f6b27ed4f3b`
before reading the 12 publisher answer labels.

| Arm | Correct | Wrong | Hold |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 12 |
| Literal | 8 | 0 | 4 |
| One loop, question only | 2 | 1 | 9 |
| One loop, both facts | 3 | 0 | 9 |
| Two loops, question only | 5 | 1 | 6 |
| Two loops, both facts | 11 | 0 | 1 |

Both-order agreement is necessary for a model proposal; it is not an
independent evidence check. Paired facts gain six correct decisions at
two loops with no lost correct or new wrong answers; one loop gains
one. Against the one-loop conditions, two loops increase process CPU
from 334.60 to 455.78 s (36.2%) while decreasing shared-preparation
plus process CPU per correct full-facts decision from 113.18 to 41.88 s
(63.0%). Cost includes all full/no-facts forwards at that depth and
model loading, not just successful cases. Wall 57.85 vs 78.30 s, plus
shared 4.15 s source reconstruction; cumulative child peak RSS
3,250,340 vs 3,276,660 KiB. Shared checkpoint restore 101.61 s,
runtime build 64.75 s, verification/link/preparation 7.49 s.
Shared setup CPU was not instrumented and is not included in the
per-correct calculation; no repeatable end-to-end deployment claim.

Pinned Q4_K_M CPU checkpoint, runtime, all eight label maxima, raw
greedy tokens, and process receipts are recorded. Six parser/order
regressions, seven repository checks, separate label recount and exact
score replay pass; same author, not independent reviewer. No raw
source text in artifacts; original prompts reproduced by frozen hash.
No training, no power measurement, no operational release.
The supplied facts are answer-conditioned, so this is not evidence
of general retrieval success or causal necessity of both facts.
The qualification is small and selected for source-component
disjointness; not a population estimate. No reserve choice or score
was accessed. Next run the unchanged two depths on the 48 disjoint
reserve, preregister the transfer and literal baseline, and freeze
predictions before scoring. Preserve failures, do not tune on X674.
