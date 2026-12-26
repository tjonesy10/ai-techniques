# X324: Selective world-state invalidation under counterfactual changes

A useful long-running agent must not repeat safe read work after unrelated state changes, but must not trust outdated evidence after a relevant change. X319 verified 63 later read actions on public oracle trajectories; X321 persisted state/receipts across actual process exits. Here test the narrower contract of a read-result certificate: same named tool and normalized parameters, exact current scope identity (root/cwd), and an operation-specific dependency projection. No actual tools, mutable external data, model inference, or authorization.

Use all 63 previously verified later read operations, preserving the exact source pre-call world-state and oracle action. Create eight fixed synthetic counterfactual variants for each: unchanged, add visible file, add hidden file, append first local file, append/create named target if applicable, change working scope if possible, append first file outside scope if possible, rewrite first local file to equal byte length. No-op variants remain; no outcome-dependent eligibility. Construct separate original reference tree on each perturbed state and compare read result with independent flat path-map implementation. Ground truth for safe reuse is exact same output **and** identical root/cwd; equal values from another scope are not sufficient. This is explicitly a read-result equivalence test, not correctness of user-request interpretation or true-world authorization.

Baseline full snapshot digest rejects if any state changed. Scoped dependency:
- cwd + root identity always, same call digest;
- pwd: scope only;
- ls: ordered visible/allowed names;
- find: ordered matching relative paths (computing projection may itself scan the tree);
- du: exact recursive byte size;
- file operations: name, existence/type and exact contents for every referenced file, including both for diff. This conservatively holds if content changed even when count or filtered output did not.
Compare safe release, false release, needless holds and correctly held unsafe cases. Six gates: all 63 later reads, all 504 variants, zero false releases, >=75 additional safe releases over full snapshot, recover at least half baseline needless holds, cumulative projection-check CPU <=2x full-snapshot digest checks. Timing microbench includes both before and after projections in each policy but excludes source load/perturb and independent verification; on tiny states timing noisy, repeat independently and record cost-gate stability. It is a bounded certificate, not permission to auto-execute. No claim about outside concurrent writers or unseen dependencies.

Audit reconstructs both original and perturbed mock state from pinned source; compare two distinct state representations' results and exact candidate policy receipts on rerun. Independently tally decisions from archived rows and reject copied altered decision. Preserve all variants including no-ops. No raw state contents archived. Only synthetic one-file smoke seen before registration.

```sh
python -m tools.x324_bfcl_dependency_invalidation --source /tmp/bfcl-multi --output /tmp/x324
python -m tools.x324_bfcl_dependency_invalidation --source /tmp/bfcl-multi --output /tmp/x324 --audit
```
