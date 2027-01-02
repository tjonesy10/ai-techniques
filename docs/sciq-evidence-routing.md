# X664: Dory loop depth versus a source-literal routing baseline on SciQ

Fresh external development panel, not a contamination-free or whole-test
benchmark. [Welbl et al.](https://aclanthology.org/W17-4413/) explain that
the multiple-choice exam setting ordinarily omits the reference passage
because it makes many questions trivial. Here deliberately supply that
passage to study **when not to run a model**, not science knowledge.
Use only the [pinned test split](https://huggingface.co/datasets/allenai/sciq/tree/2c94ad3e1aafab77146f384e23536f97a4849815)
(CC BY-NC 3.0 declared; no raw texts redistributed). Exact
342808-byte Parquet file SHA256 3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667,
independently obtained LFS metadata; expect 1000 rows.

Before scoring, select six unique-literal and six other rows by
ascending SHA256 of normalized question, support and sorted options;
require four distinct nonempty answer strings, nonempty support,
question and support <= 1800 combined characters and total options <= 300;
deduplicate normalized question and support globally across both groups,
no replacement for overlength model tokens. Normalize Unicode NFKC,
casefold and tokenize into alphanumeric words. Unique-literal means
exactly one complete option word sequence occurs in the supplied
paragraph. Select and render using unordered options, not the target
identity; two counterbalanced views are sorted options and reversal.
Do not inspect source labels or score until raw predictions are frozen.
Keep the source-local inputs; publish only row indexes, content digests,
counts, selected option indexes and raw logits, not source text.

Use existing x655_revision_probe.cpp, pinned Dory model/runtime six CPU
threads, same 24 prompts per arm, one and two loops, same 1024-token
capacity; one restricted next-token decision per view. No retries.
Compare exact both-order source-label agreement on 12 tasks, per-group
scores on 6 tasks, CPU/wall/RSS and CPU per correct task. Literal
baseline answers unique-literal rows and withholds others; score its
false release count. A retrospective deterministic router uses the
literal choice on its eligible rows, otherwise the model choice only
when both orders agree; measure released correct tasks, incorrect
releases and holds across all 12 for both depths. The complete model
runs are measured; routed per-row forward CPU sums are counterfactual
estimates, excluding separately reported model load, not actual
reduced-run time. Compare direct model under the same agreement
criterion. No interpretation of correctness as provenance or authority.

Qualification: all 48 forwards; router >= 10/12 correct releases,
zero incorrect releases, and less estimated forward CPU than same-depth
direct (including both views). Deeper depth earns preference only if it
adds >=2 correct releases with no added incorrect releases and lower CPU
per correct release against one loop. Retain all failures and ties, all
12 rows. Independent audit reconstructs inputs from exact source and
recomputes label agreement from raw logits; test unique-match boundary,
order independence, duplicate/invalid input and score corruption before
execution. Hold incomplete or corrupt runs; no tuning on panel. Limit
download/setup to 1200 wall seconds and inference each depth to 300
wall/1800 CPU seconds, no paid compute or power measurements. No actual
external actions or operational release. Next test Inkling on this same
frozen panel only as a descriptive cross-backend comparison, then test a
larger source-disjoint cohort if eligible.
