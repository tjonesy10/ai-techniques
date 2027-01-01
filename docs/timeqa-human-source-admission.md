# X656 — independent human-paraphrased temporal questions

X655's authored SPDX diagnostic is not external language evidence. Qualify
the publisher's TimeQA human test easy and hard files before evaluating
a looped model. [Paper](https://arxiv.org/abs/2108.06314), section 4.4 and
Human-Paraphrased Complement; original [repository](https://github.com/wenhuchen/Time-Sensitive-QA)
states BSD-3-Clause. Crowd workers paraphrase templated questions over
time-evolving facts (not wholly independent data collection). The 2021
public dataset may be present in model training. This is separate from
SPDX and LongMemEval, not a contamination-free benchmark.

Freeze commit, size and Git blob IDs for both files from the publisher
API before downloading. Read JSON with duplicate-key rejection; require
nonempty array, unique typed idx within mode, nonempty string context
and question, as used in publisher BigBird/main.py. Project only hashed
ID, normalized context/question hashes, word counts and four-digit year
presence. Never select based on target labels, publish source strings,
or score any model. Full JSON parsing necessarily loads target fields
into memory but projection ignores them. Count overlap across modes
and deduplicate exact normalized context groups across both. Interpret the
first eight hex digits of the SHA-256 context digest modulo two to
assign qualification vs reserve; no tuning, labels or reserve prompts.
Exact-normalized contexts do not establish semantic/entity disjointness.

Gates: both publisher byte identities, strict parse and typed inputs,
unique IDs, exact context-group disjointness, and at least 12 document
groups and 12 rows per mode in each cohort. Independent repeat must
match all projected counts/digests exactly. Preserve mismatches or
schema failure without silently fixing them. Test changed byte, duplicate
ID/key, missing/empty inputs, answer perturbation and shared-context
assignment. At most 60 seconds per fetch and 120 CPU seconds for census.
No inference or benchmark claim; follow-up only after admission, with a
small fixed external panel and independently checked temporal evidence.
