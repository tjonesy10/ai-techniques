# X576: binary discourse-matching qualification

X575 failed its 32-document quota before reading labels. A new
development-only protocol uses 16 ALLamended document IDs (out of 23),
one unique target lemma and normalized sentence per document. Exact
two-sense menus only, with source WordNet 3.0 order fixed. No 42D
predictions or gold, no learning or adaptation; no claim about
contamination or broader competence. Same pinned noncommercial source
and terms as X575; only hashes and counts published.

Sort by SHA256(document ID), then SHA256(instance ID), skip previously
used lemma/sentence/document, exact full glossary exposure and 42D
sentence overlap. Hash both definition-only prompts, reversing only
answer order (not context). Mark the target by its XML token position.
Freeze the 16 rows and prompts before acquiring ALLamended gold.
Separate XML parsing and full dictionary scan must confirm source
position, two complete candidate offsets, definition-only hashes,
selection and order. No raw text or gold key publication. Gold
acquisition from pinned publisher ALLamended.gold.key.txt only; verify
Git blob and bytes against tree metadata, unique instance IDs,
nonempty valid keys, every selected key from index.sense and belonging
to the exact lemma/POS menu. Multiple allowed offsets are accepted;
report number of ambiguous labels; no exclusion after opening gold.
First-sense and lexical definition overlap (ties first) act as controls.
Check both order views; a concept must be correct both ways. This
phase is cohort and label admission only, not model evaluation.
For subsequent model phase, preregister 1/2 depth Dory restricted A/B,
require at least 12/16 both-order correct and at least two more correct
than best simple control; compare full CPU per correct, not only loops.
No assessment or weight modifications on this development cohort.

Six gates: source pin/version; 16 disjoint documents/lemmas/sentences;
complete binary menus with zero exposure; order-swapped prompt identity
and independent parser/menu reconstruction; valid gold membership and
full coverage; deliberate wrong-source, wrong-target, wrong-menu and
changed-prompt controls rejected. Stop without inference on any failure.
Bounded downloads and local processes 120 seconds each; no paid compute.
