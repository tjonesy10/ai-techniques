# X565: revision-bound affine adapters in fitted head weights

Bounded continuation of [X494](../runs/X494-replay-001/README.md) and the
[JEPA review](research-scans/2026-12-31-0200.md). Known affine coordinate
conversion is algebra, not learning. Test whether compiling a declared
coordinate revision into two existing real fitted Dory output heads can
save repeated work relative to ordinary coordinate conversion. No Dory
backbone access, no real embedding schema change, no new semantic labels.
This is synthetic interface conformance, not an external heldout task.

Pin the two existing NPZ head artifacts by SHA256:
depth1 e3e4416e8080da1e0c99e0330f7797039e45725c5292443f7fd4e520263d3ea4;
depth2 741d1496c4871df1088e5470e69802d1c94bd01a6b6d7b85c6513e6574e16e77.
For each 3072-coordinate head, use four declared revisions with legacy
x[i] = scale[i]*y[perm[i]] + shift[i]. perm[i]=(a*i+b)%3072
for (a,b)=(1,0),(5,13),(7,71),(11,115). For revision r=0..3,
scale[i]=2**(((i+r)%5)-2), shift[i]=((i+3*r)%7-3)/64.
All inputs are FP64 with coordinates n/256 for integer n in [-16,16],
so conversions are exact binary values; no unit-ball semantic assertion.
Use Python Random(56501+r) with 256 independent vectors per revision.
The same vectors are evaluated by both original heads (2,048 scores).

Compare explicit NumPy preprocessing plus original dot, fused weights
w'[perm[i]]=w[i]*scale[i], b'=b+sum(w[i]*shift[i]); and stale head
without adapter (negative control, not an eligible baseline).
The exact independent oracle converts the original binary coefficients to
integer numerators over a common power-of-two denominator, applies the
legacy affine formula in integer arithmetic, and checks each computed
score within 1e-9*(1+abs(exact score)). Both eligible paths hold
scores with absolute computed margin <=1e-8; count any wrong released
sign relative to exact oracle. These tolerances are empirical gates,
not a machine-checked universal bound. Also include 16 generated
near-boundary vectors per revision/depth by moving one largest-weight
coordinate to the nearest dyadic grid point only if within allowed
range; these are additional diagnostics, not guaranteed near-zero.
No threshold tuning; report their actual margins.

Revision fixture authorizes only exact canonical manifest and expected
artifact hash, plus matching head depth and current source epoch.
All input vectors must have correct shape, finite grid coordinates
and declared bounds; reject mutated revision, wrong head, stale epoch,
nonaffine transform, rehashed manifest with changed shift, rehashed
weight artifact, out-of-bounds input, non-grid input, NaN, wrong shape.
No real authorization claim; all contracts are authored fixture authority.
Verify complete fused coefficient mapping and original-head identity
before compiling. Use current fixture plus exact trusted digest;
do not accept self-signed manifests.

Six gates: pinned heads/finite shape; all 2,048 valid cases per replay
match oracle within tolerance and zero wrong released signs; both
eligible release decisions equal; all listed corruption classes held
for each head/revision; exact receipt repeat in reverse case order;
all runs complete including diagnostics. Record stale-head disagreement
and how many controls hold. Separate economic gate: same released
coverage and >=20% lower total measured CPU (including load,
contract verification, compile, validation and evaluation; exclude
shared independent audit reported separately) across two counterbalanced
replays. CPU measurements are head path only; no full model inference
or worker-level speedup. Track peak process RSS (not per-arm),
compiler and runtime CPU, release count. No paid compute or power.
Stop at 120 seconds per replay. If economic gate fails, retain explicit
preprocessing; do not tune on these cases. Integrate as a documented
specialist interface contract only if conformance passes.
