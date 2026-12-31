# X564: native LastKV matched training on associative recall

Use X563's pinned MIT native CPU architecture and PyTorch 2.8.0+cpu.
Preserve native source, configuration and default projection. Compare three
arms initialized identically: native shared donor, native force_full_kv
(full), and independently implemented layer-major sliding window of eight
positions in every layer (local). The local arm is not native LastKV.
Same 164,432 parameters, three seeds 56401–56403, one thread, AdamW .002,
128 updates, batch16, length32, one supervised next-token target (32,768
input tokens per 64 updates; 65,536 total per seed). No other tuning.
Identical training inputs and initial state hashes required per seed.

Generated task: four distinct keys (4–7) randomly associated with four
distinct values (16–31), at offsets 0,8,n−16,n−8, distractors 64–127.
The penultimate token asks one key; the last token is its mapped value.
Cycle queried slot equally, independently randomize mappings every example.
Only the final answer token contributes loss. Evaluate unrestricted
vocabulary argmax without showing answer; 128 fresh examples per length32
and transfer length64 per seed with seed+100000. Near means last two slots,
far first two. Same evaluation inputs across arms; check train/evaluation
disjoint by construction and digest, not external natural language.
Exact independent dictionary lookup is the 100% task baseline; fixed
uniform guess among 16 values expected 6.25%. No claim on natural text.

Six integrity gates: identical initial/train input hashes/parameter
counts; full and local independent oracle parity <=1e-5; 128 finite
losses/gradients each; independently decode all input receipts and verify
target mapping, slot balance, disjoint within heldout and across arms
identical inputs; two processes per arm with reverse length order yield
identical weights/losses/prediction/logit digests; all six runs complete.
Record accuracy, NLL, training/evaluation CPU, full-process CPU and peak
RSS by arm, near/far and length, with all seed outcomes. Train token/step
matching is not FLOP matching. Adoption gate: full baseline >=50% at
length32 far and >=25% length64 far pooled; shared at most five percentage
points worse than full in each of four strata, and at least ten points
better than local length64 far; lower CPU per correct across both
processes and actual X563 native shared cache saving at length65. If
baseline undercompetent or any gate fails, do not adopt or retune this
cohort. Record results even if negative. Stop at 180s per process,
no paid compute. Raw outputs and audit kept; no upstream checkpoint
download or GPU/energy assertion.
