# X566: independent trajectory exposure in LongMemEval-V2

[Preregistered source-admission protocol](../../docs/longmemeval-v2-metadata-protocol.md).
The public [dataset card](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2)
and [schema](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/blob/f152293e235517d504809563c833d7190b8c713b/SCHEMA.md)
describe synthetic benchmark web and enterprise histories. The Dataset
Viewer exposes 29 image rows, not the 451 question records. Acquired
only the pinned question manifest and two haystack mappings (5,163,062
bytes total) directly, verified all three publisher SHA256s and sizes.
Question answers, answer text, evaluator strings, trajectories and
images are not consumed by the analysis. No source scripts executed.

| Scope | Tier | Questions | Distinct ordered lists / sets | Unique trajectories | Connected group sizes | Train / test questions | Test questions sharing train trajectories | Shared distinct trajectories |
|---|---|---:|---:|---:|---|---|---:|---:|
| All | Small | 451 | 2 / 2 | 200 | 240, 211 | 224 / 227 | 227/227 | 200 |
| All | Medium | 451 | 447 / 433 | 1,473 | 240, 211 | 224 / 227 | 227/227 | 1,444 |
| Text-question enterprise dynamic | Small | 55 | 1 / 1 | 100 | 55 | 29 / 26 | 26/26 | 100 |
| Text-question enterprise dynamic | Medium | 55 | 55 / 55 | 799 | 55 | 29 / 26 | 26/26 | 733 |

Parity split is fixed hash of question ID; any shared trajectory creates
an edge. Each domain is a complete overlap graph in both tiers
(50,835 edges overall; 1,485 in the dynamic enterprise subset), with zero
cross-domain overlap. Medium lists differ, but all the enterprise
dynamic questions have **one connected exposure group**. Disjoint
environment generalization cannot be established by splitting its 55
questions; only two total domain-separated components exist. This is a
strong exposure warning, not proof of answer leakage: gold evidence
locations are absent from the public schema. Two questions can share
an irrelevant trajectory without sharing supporting evidence. A fixed
public shared-haystack benchmark can still be used descriptively for
same-context retrieval comparisons; do not portray it as independent
future-organization transfer, and do not tune on the scored questions.

All six metadata gates passed, including six malformed controls per
replay. Inverted-index union and independent pairwise graph/BFS yielded
exact group sizes, overlap counts and canonical member digests in both
replay orders. CPU 4.947/5.274 s, wall 4.952/5.278 s, peak process RSS
50,472/50,596 KiB; independent verification CPU 0.672 s. No model,
memory quality, energy or model-system efficiency result. The simple
pairwise audit happened to be faster on this scale, but the current
design is not a matched performance benchmark.

## Admission and next action

There are 35 regular and 20 abstention-labeled enterprise dynamic
questions without a question image. All WorkArena. This indicates
candidate interest, not confirmed text answerability. A null
question image does not imply screenshot-independent evidence; trajectory
accessibility text may omit decisive state. Within-history state order
is documented, but no common global clock or public gold evidence pointers
are supplied. Before scoring, use a separate reviewed development group
to establish exact relevant observation coordinates and chronology,
hold ungradable or screenshot-dependent cases, and prove the same reader
can answer from oracle evidence. Compare stateless lexical retrieval to
revision-aware evidence packs on a separately frozen descriptive cohort
at matched caps and full cold/warm cost. For independent transfer use a
different genuinely independent source environment or newly qualified
data. Keep synthetic mutation and revocation checks separate.

The trajectory JSONL is 1,195,604,539 bytes, SHA256
`363cec9a8e87aa8d9101ce4e600aadbf7031d674056ebe4f969e8424abc5f3c6`.
Do not bulk-download it or screenshot archives merely to test reader
competence. Optional next preflight: bounded text extraction with verified
source and independent evidence annotation; not yet acquired or scored.
No third-party evaluator execution. No paid compute.

```sh
revision=f152293e235517d504809563c833d7190b8c713b
mkdir -p /tmp/lme566/haystacks
for f in questions.jsonl haystacks/lme_v2_small.json haystacks/lme_v2_medium.json; do
  curl -fsSL "https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/resolve/$revision/$f" -o "/tmp/lme566/$f"
done
python3 tools/x566_haystacks.py /tmp/lme566 forward >/tmp/x566-forward.json
python3 tools/x566_haystacks.py /tmp/lme566 reverse >/tmp/x566-reverse.json
python3 tools/audit_x566.py /tmp/lme566 /tmp/x566-forward.json /tmp/x566-reverse.json
python3 -m unittest discover -s tests -p 'test_x566_haystacks.py'
```

Repository checks: 3 targeted tests passed; full pinned dependency suite
682 tests (681 passed, one skipped); corpus 4,699 records, 62 pinned
resources, preregistrations, regenerated findings/frontier/site, links
and diff checks all passed.
