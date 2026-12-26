# X276: bitemporal memory, state projection and exact-tool rendering

Test actual frozen Dory and Inkling use of compact symbolic state instead of
flat chronological text, advancing text-first trustworthy memory and tool
composition. This is a bounded new synthetic diagnostic, not an external
dataset or evidence of language-to-state extraction.

Eight fixed cases from deterministic seed 276041, frozen in
`benchmarks/x276/cases.json`. Each has 11 records, with separate receipt
number and effective day, late older-effective updates, same-day revisions,
a retraction and a future-effective event. Four query single current
quantity and four query the sum of two quantities (one or both may be
unknown); four shuffled answer options include the exact answer. The typed
query supplies both cutoffs and one or two requested identifiers. For each
identifier select most recent effective day <= effective cutoff among
records <= receipt cutoff; tie highest receipt number; null means unknown,
not zero. Sum is unknown if any requested value is unknown. No external effects.

Compare three arms on same question and options:
- History: all 11 records in receipt order and explicit memory rules.
- Projection: state at both cutoffs for requested keys, from a deterministic
  Python filter without computing the requested sum.
- Tool: same query plus exact computed tool result (not answer letter),
  testing answer rendering only. This is an oracle-like typed tool
  interface, not free-form model tool invocation.

Both community quantized CPU models, Dory1 and Inkling3, use the same existing
X271/X272 raw text model probe. Fresh 512 context, six threads, same logits
raw first greedy versus restricted A-D. Rotate arm order by case. One token,
no free-form chain of thought, no training or energy measurement. Model
answer choice is merely a candidate; an independent exact SQL verifier can
reject any wrong label. If typed inputs are supplied, direct exact tool
release is a separate zero-model baseline, not a claim that models are unnecessary
for language interpretation.

Record full process resource receipts, per-prompt tokens/CPU/wall, raw and
restricted exact counts /8, invalid raw, exact-verifier rejects, paired gains
and regressions. Charge projection/tool compute separately measured once per
case and add the appropriate amount to model case CPU for adjusted cost;
deterministic generation/setup and independent auditor excluded, whole model
process costs retained. Direct exact tool cost is sum of measured Python
projection and answer evaluation, with tiny-operation timer noise, not
end-to-end production cost. No comparison beyond this toy workload.
Adopt projection or tool renderer versus history only if all 24 forwards
complete for that backend, >=2 more restricted exact answers, <=1 regression
and nonincreasing adjusted CPU/correct. Tool renderer is not recommended
over exact result release even if it beats history where request is typed.
Missing cases are failures. No retries or paid compute; 900 s per backend.

Independent SQLite selection by ORDER BY day DESC, record DESC independently
derives all eight actual states, sums and labels. Reconstruct and hash all 24
prompts independently, verify 48 model output receipts, costs, and five
controls for missing, late receipt, stale effective date, tombstone, and
prior effective day. No separate model replication. Run:
`python -m tools.x276_memory_probe --output /tmp/x276 --workspace /path/to/models`
then `python -m tools.x276_memory_audit --output /tmp/x276`.
