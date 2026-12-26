# X284: actual small-model missing-premise discrimination

Compare pinned Dory2.0-4B and Inkling 2 Mini on X283 external MPB heldout
source pairs. Source and split pins in X283. This is a fresh backend test
on already-scored lab examples, not fresh benchmark data; no assertion
about pretraining overlap. X283 cheap lexical detector receipt SHA256
a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0
(archive bytes) provides the frozen comparison, not context for the models.

Select two pairs each from the four most common perturbation types
(relationship unquantifiable replacement, relationship removal, numerical
value removal and entity disruption), only X283 heldout pairs, both texts
<=100 words and <=800 UTF8 bytes. Hash rank sha256("x284-mpb-v1:"+pair ID)
within category. No use of X283 scores to select. Keep both full texts
separate in inference; no original counterpart, labels, type or annotation
in prompts. Common whitespace normalization only.

Two arms: direct request for sufficiency decision vs same instruction plus
explicit criterion ("Do not invent missing facts. If multiple different
answers are consistent with the stated information, choose INSUFFICIENT.").
Map A/B to SUFFICIENT and INSUFFICIENT with seeded ordering from first
hex digit of sha256("x284-mpb-order-v1:"+pair ID), then reverse choices.
Full problem then options, answer letter only. Probe standard A-D
restricted token output; C/D invalid since only A/B offered, as are other
raw outputs. No real answer generation or user clarification.

16 texts x2 order x2 arm =64 forwards/backend, same six threads, 512
context as X282, 900s cap each. Report exact per presentation (/32/arm),
both-order correct texts (/16), both-order pair correctness (/8), class
both-order (/8), false answer on insufficient presentations, wrong hold,
raw/forced invalid, order consistency, gains/losses, CPU/wall/RSS.
Frozen lexical detector scored identically across orders, baseline always
hold, always allow, random expectations. Adoption: explicit criterion
improves >=2 both-order correct texts vs direct, <=1 regression, no more
false answers, both-order missing >=7/8 and originals >=6/8, at least as
many both-order complete pairs as frozen lexical baseline. Costs separate
but no power or paid compute. A passing diagnostic would still not justify
autonomous answering, since source annotation and a limited sample cannot
verify true uncertainty or actual response correctness.

Independent audit: recompute source split with separate X283 auditor,
selection, prompt hashes, labels, lexical baseline, all 128 receipts and
metrics. Deliberate altered prompt, choice order, missing receipt, wrong
label and invalid letter detected. Publish hashes and bounded output
receipts only, not raw source prompts. Reproduce
`python -m tools.x284_mpb_model --source /tmp/mpb-pinned/MPB.parquet --workspace /path/to/models --output /tmp/x284`
then `python -m tools.x284_mpb_model_audit --source /tmp/mpb-pinned/MPB.parquet --output /tmp/x284`.
