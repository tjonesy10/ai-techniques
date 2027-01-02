# X677: qualification-only blind evidence-support audit

Audit the 12 untouched X676 qualification representatives, not its 13
reserve representatives. This is a source diagnostic, not a new model,
routing rule, or independent semantic benchmark. Freeze these criteria
before displaying the qualification text. No answerKey or combinedfact,
no model calls, no assessment labels, no reserve text displayed.

For each question, a reviewer may identify one canonical choice and a
bridge concept that connects the two supplied facts. Record exact
character spans in both facts supporting the bridge, using Unicode
code-point offsets; save only offsets and hashes. A bridge may be a
paraphrase rather than an identical string. Assign one of:

- supported: both facts together support a unique choice, including
  ordinary linguistic paraphrase but no additional substantive factual
  premise. Include spans in both facts and a canonical choice index.
- ambiguous: more than one choice or interpretation remains reasonable.
- insufficient: facts do not establish the required relation or condition.
- single_fact: one fact alone resolves the question; do not count as
  evidence of two-hop composition.

Only supported records may carry a proposed answer and two spans.
A strict wire validator binds each decision to the frozen source identity,
selected qualification roster, evidence span digests and canonical
choice index. It cannot verify the reviewer's semantic judgment.
No safety or operational release, and no independent entailment claim.
A later separate evaluator can compare frozen proposals with publisher
answers and independently re-assess the cited relation; neither is done here.

Gate: all 12 qualification rows accounted for, no reserve rows, all
spans in bounds and exact digests, six corruptions rejected (wrong row,
wrong source, invalid span, wrong digest, out-of-range choice, answer on
hold). Preserve all holds and ambiguity. No minimum supported count.
Budget 120 CPU seconds for source replay and validation, no paid compute;
human-style review time is not measured as model inference.
