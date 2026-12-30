# X548: bounded versus full-source compact reader

Use pinned public QuAC train v0.2 (same hash as X546). Exclude exact normalized
titles from X546 and X547 selection routines; prior whole-file annotation
audit, so newly unscored document groups, not pristine test data.
Use pinned tinyRoBERTa SQuAD2 int8 ONNX weights/tokenizer/config and hashes
from X347, no model training or tuning. CPU two intra-op threads, one inter-op.
For each remaining title, first paragraph with sentinel, >=768 characters
without sentinel, >=3 questions and at least two later questions whose
full-source paired encoding <=512 tokens. Choose first two eligible later
questions by original order, first 48 titles by SHA256("X548:"+title).
Selection never uses gold answers except exclusion of prior cohorts.

Compare full context, current-question BM25 best 384-character window from
X547, and best three such windows independently forwarded. Ties earliest
window. No prior question/answer input or source-label information.
Same exact source-offset span decoding as X347 (max 30 tokens, trim
whitespace). Multi-window selection uses maximum span-minus-CLS-null margin,
ties earlier source offset; this is a heuristic rather than calibrated
cross-window probability. Report best candidate even if held; native
margin >=0 marks an answer proposal; never authorizes an action.
Report exact publisher coordinate candidate, correct native proposal,
incorrect native proposal including no-answer, and hold; no normalized
text equivalence. Coverage requires a full annotated interval in a single
forward's source slice. No-answer and unsupported cases separately.
Score after all outputs are collected. Save redacted records with digest,
coordinates, actual per-forward logits and audit by independent enumeration
from encoding offsets (published result retains digests, audited counts).
Replay all proposals in reverse order, same CPU configuration.
Six integrity gates: 48 distinct excluded-title-disjoint groups/96 questions;
exact pin and <=512 token sequences; every source span reconstructs exactly;
independent enumeration of 480 forward logits agrees with decoder coordinates
and native margin; all labels qualify and count partitions agree; repeat
candidate/hold/coordinate digests and counts match, <=180s per replay.
Separate adoption gate: best-one bounded arm preserves >=90% full-context
native correct proposals, no additional incorrect proposals, and <=0.75x
CPU per correct of full, both directions. Zero full correct means no
adoption. Best-three diagnostic only. Account per-arm index, encoding,
inference, selection; shared setup separately, include scoring and audit
in whole replay time, record RSS and weight size. No token/watt inference,
semantic authority, or claim about Dory/Inkling.
