# X680: strict numeric-label source replay

Preserve the failed [X679](../runs/X679-dev-001/README.md) and unchanged
43,165,604-byte archives, SHA256
515a34a92c4e69d54939d4b1c3c07fd17eb319d42b7cd0daf7fcfe81f372df8b.
Only adapt the known representation: eight distinct strings 1–8,
answerKey in the same alphabet, mapped bijectively to A–H. No coercion,
mixed labels or duplicate labels. Copy only selected fields; leave text,
fact pairs and chain content unchanged. Reuse the frozen strict JSON,
ID-roster, source and score pins, exact and normalized comparison, and
crowd annotation metadata-presence logic from X679. No crowd label
values, combinedfact, reserved content, train/test files or model requests.

Gate: both pinned downloads agree, exact 926-ID roster, 12 previously
graded qualification IDs accounted for, six focused tests and unchanged
X679 regression tests pass, two identical output replays. No minimum
match count; exact versus normalized correspondence is diagnostic.
A schema failure remains HOLD and must not be patched within this run.
A matching author gold chain is not independent crowd validation;
annotation presence alone is not a positive label. No source text
published. 120 CPU seconds, no network/model calls or paid compute.
