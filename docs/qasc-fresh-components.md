# X676: freeze the remaining QASC components

The X675 reserve is closed. Before designing an explicit intermediate-binding
candidate, freeze the remaining 25 of the same 85 eligible normalized
question/fact components, preserving the original 60 representatives and
their complete component membership. This is source qualification only,
not an answer or entailment evaluation.

Use the original X672 deterministic group and representative ranking,
unchanged prompt builder, literal proposal, source pins and strict X673
wire re-admission. Ranks 60–71 (zero-based) are new qualification; ranks
72–84 are reserve. No answerKey, combinedfact, test facts or raw text in
committed artifacts. No scores, model forwards, threshold selection or
training. Store IDs, hashes, options' canonical indices and prompt byte
counts only. Confirm the component partitions cover all 756 eligible rows,
with disjoint normalized keys across old and new groups. Require 25
distinct components and 200 distinct novel prompt digests; exact persisted
wire replay; reject reuse, changed content hash, prompt hash, order,
cohort swap, duplicate JSON keys and boolean-as-count mutations. Compare
independent group traversal in the original generator and a separate
full-group key intersection check. Budget 120 CPU seconds, no paid compute.

A later preregistration must freeze bridge proposal and assessment rules on
qualification only before any reserve labels are accessed. Publisher
answer accuracy and independent source entailment are separate outcomes:
matching a choice or substring, or agreement across orders, cannot by
itself certify that both facts entail the answer. Record unsupported and
ambiguous links, and no operational release based on this cohort.
