# X560: bounded recurrent attention reuse with exact fallback

Development-only direct extension of the shared-cache attention studies
and ROLM (arXiv:2612.46794v1, reviewed in today's scan).
Test whether approximate chunk attention can preserve a typed decision
with a checkable numerical bound and cheaper exact fallback. No pretrained
checkpoint, real model hidden states, accuracy benchmark or GPU claim.

Freeze three RNG seeds 61560,61561,61562 (NumPy PCG64), two lengths
512 and 4096, 32 key dimensions and four categorical value channels,
two layouts (contiguous clustered keys, same rows shuffled), three query
drift levels 0.01, 0.15, 1.0. For each seed and length generate 16 class
centers from normal(0,1) with key noise 0.15, contiguous equal-sized
groups, values one-hot index center mod 4. Shuffle via one permutation.
Use an initial normal query plus a fixed normalized-direction displacement
of drift * pass number * sqrt(d), with direction from another normal draw.
16 passes, full refresh at 0,4,8, exact last 16 rows ("near"),
16 equal-as-possible distant chunks via array_split. This deliberately
covers tight and loose within-chunk drift; synthetic, no human intentions.

Arms sequential per trajectory, independent exact dot-product softmax;
frozen reuse of entire output from last full read; routed chunk reuse
with refreshed chunk masses and near tokens and exact top predicted
chunk; guarded same routed method, check error and only return argmax
when top-two gap > 2*bound + 1e-9, else compute exact full attention
without changing refresh schedule. At refresh all arms compute exact
(frozen baseline needs no summary). Each arm includes own summary
construction and per-pass work. Freeze an explicit conservative bound:
for each nonrefreshed chunk anchor q0, r=max norm(k-mean(k)), score
change range <= R=2*r*norm(q-q0)/sqrt(d). Log-mass Taylor residual
in [0,R^2/8] by Hoeffding; coordinate range of all values <=1 so
conditional mean error <= tanh(R/4); group mass redistribution error
<= tanh(max(R)^2/32). Combine maximum over unrecomputed chunks;
bound capped at 1 (coordinate values in [0,1]). A refreshed near/top
chunk has zero error. Add 1e-9 at numerical check (no formal IEEE proof).
No viewing held-out scores before committing this protocol and code.

Record all per-pass exact/approx outputs, bounds, dispositions, row
reads (logical K/V row visits, summary setup/radius work and repeat
reads counted separately as additional key visits, not actual DRAM),
summary scalar bytes (estimate reads/writes, not actual memory traffic),
and CPU/wall for all per-arm construction+execution; fixture generation
and independent audit separately; process peak RSS combined. No batch
execution because queries arrive sequentially in a loop. Use one
BLAS thread. Forward and reversed trajectory order; separate reference
auditor uses explicit elementwise dot product and weighted sum, not
candidate attention code, reconstructs membership, independent bound,
reads/certification. Alter each row's published decision and audit
reject (no external authority). Six integrity gates: all 576 pass IDs
per arm/order, exact baseline equals independent reference within 1e-9,
every routed coordinate error <= bound+1e-9, all guarded argmax equal
reference, numerical receipt/order exact to 1e-9, all wrong-decision
mutations detected. Adoption requires all integrity gates, >=50%
total K/V row visit reduction vs exact including setup/fallback,
<=1.0x CPU/correct on both replays. Report drift/layout strata,
unguarded wrong argmax, fallback and summary costs separately. No
threshold tuning, no energy estimate. Cap 120s per replay.
