# X681: raw crowd judgments on matched eQASC gold chains

Use only the four retrieved exact chains from three questions in the
[X680 audit](../runs/X680-dev-001/README.md), pinned audit SHA256
4e02292baf1f0803ae96d4bbafa7214c9510cf0e6e74e3471f2a1e6bba4d4cd2.
Replay source identity and score pins before accessing labels.
The [pinned author reader](https://github.com/harsh19/Reasoning-Chains-MultihopQA/blob/65e25d0f7b6f547f1694358d1cded40636b676e7/code/allennlp_reasoning_explainqa/data/dataset_reader/qasc_chains_reader.py#L170-L178)
defines yes, no, fact1, fact2, ?, fact12, not-quite, unsure, bad-answer.
Its gold-chain branch overrides crowd labels with positive. Read the
raw aggregate label field only; report yes as support, no as rejection,
the remaining known labels as insufficient/ambiguous for full-chain
support, null as missing, unknown schema as HOLD. Do not infer
individual votes or independent annotator counts from the aggregate.
Group by question and count agreement only if every matched record
has the same support/rejection class; mixed/other/missing means hold.
Record direction of fact ordering, duplicate dependence, and match
to frozen X677 judgment; nine missing chains remain unassessed.
No raw source text or worker IDs published, no other crowd fields read,
no reserve content inspected, no new model runs. 
Gate: pins and exact identities verified, precisely four records on
three questions, six corruption classes rejected, prior numeric adapter
regressions, two byte-identical replays. No general validation or
adoption even if all four positive; report diagnostic only.
120 CPU seconds, offline, no paid compute.
