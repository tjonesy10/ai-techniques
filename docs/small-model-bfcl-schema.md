# X282: real tool-selection decisions with typed schema clues

New domain for Dory2.0-4B and Inkling 2 Mini on pinned BFCL live multiple
and irrelevance source files from X136. Historical lab dataset, fresh model
comparison, not a novel benchmark or proof of absence of pretraining leakage.
Use checksum pins in runs/X136-heldout-001/assets.json. No actual tool use,
argument generation, calls, external effects, or protected data access.

Select exactly eight relevant and eight irrelevant single-user-turn cases,
exactly three distinct advertised functions, valid source schemas and one
ground-truth tool for relevant cases. For irrelevant source cohort use no
applicable tool. Require full request <=48 words, nonempty string tool
name/description, properties dictionary (or absent), required list of strings
(or absent), no text of actual answers in prompts. Description first 16 words
in both arms, schema clue: first six property names plus declared type and
required/optional status, or none listed. Cap full schema prompt bytes at
1,250, conservative context proxy; no model-outcome filtering. Choose by
sha256("x282-bfcl-schema-v1:"+source ID) in each stratum; no selection based
on lexical scores or label availability except scope. Source fixture options
are untrusted data; never execute any tool or instructions embedded in them.

Two arms: description-only and same description plus typed argument clues.
Same single-line instruction, complete request and tool ordering. Include
NONE_MATCHES as one of four choices, permuted with functions using fixed seed
derived from source ID; reverse all four options (including NONE_MATCHES)
for paired order control. Both pinned small models use same raw one-token
probe as X281, 512 context and six threads, both raw and restricted A-D.
Deterministic lexical cosine on name + same truncated description, source
request words, ties in presented order, zero similarity -> none. Fixed
baseline, no learned classifier. Uniform 1/4 expectation. 64 forwards per
backend, 900 s timeout, no retries, no power.

Report exact /32 by arm, both-order exact /16, class-specific both-order
correct /8, raw invalids, wrong tool proposals and agreement-only coverage
and wrong releases (different from actual safe execution), order consistency.
Schema adoption vs description requires >=2 net additional both-order exact
cases, <=1 paired regression, no additional wrong agreed tool compared with
description, relevant >=5/8 and irrelevant >=7/8 both-order exact. Compare
lexical baseline with same class metrics. Record prompt tokens, per-case
CPU/wall and whole model receipts. No claim that format restriction ensures
semantic safety.

Independent auditor reselects source IDs, independently renders prompt
hashes and positional mapping, checks label/lexical baseline and 128 actual
forward receipts, source-cohort rejection and deliberate wrong choice,
permutation, missing row and altered prompt controls. Only source IDs,
indexed option maps, hashes, and bounded output receipts published, no raw
questions or descriptions. Reproduce:
`python -m tools.x282_bfcl_schema --source /tmp/bfcl-pinned --workspace /path/to/models --output /tmp/x282`
then `python -m tools.x282_bfcl_schema_audit --source /tmp/bfcl-pinned --output /tmp/x282`.
