# X675: closed QASC reserve diagnostics

Retrospective analysis only, after X675 labels and aggregate results were
known. No threshold search, no route optimization, no new inference, no
new reserve data access, no revised claims of generalization. Re-admit
X672, pin the eight X675 files, replay its grade exactly, recount all 48
paired outcomes by status; distinguish order disagreement with one correct
view from two wrong views. Measure literal/model overlap and union as
omniscient ceilings, not selectable performance. Read the existing 48
source records for exact option presence in the provided facts. Inspect
noncorrect cases to understand failure hypotheses without exporting text.
Record full-vocabulary probability and top-two candidate margin per view
descriptively; no confidence threshold. No new operational releases.

## Results from the already-closed panel

Exact byte replay of X675 score succeeded after independently pinning the
eight inputs and revalidating the six source files/480 original prompt
hashes. Every altered receipt file was rejected (eight negative
controls). Four focused regression tests and a byte-identical second
diagnostic replay passed. No new model forwards. This is a supplement
to X675, not a prospectively registered experiment.

| Two-order outcome | One loop, facts | Two loops, facts |
|---|---:|---:|
| Both correct | 16 | 29 |
| Both wrong, same choice | 2 | 1 |
| Disagree, exactly one correct | 24 | 12 |
| Disagree, both wrong | 6 | 6 |

Of the 30 one-loop holds, 14 became correct, 15 stayed held and one
became wrong; one correct became held, and both prior wrongs became
held. No wrong-to-correct transitions. Two-loop correct view counts
are 34/48 canonical and 36/48 reversed. Their set union is 41/48;
choosing the correct view is an oracle upper bound, not an algorithm.
The two-loop and literal accepted correct sets intersect at 21
cases, so even a perfect selector between these two accepted streams
would cap out at 37/48, below the 40/48 gate. An omniscient selector
among the literal proposal and both individual two-loop views could
reach 44/48; this is emphatically not observed routing accuracy.

The target is present verbatim as a normalized whole option in
31/48 evidence pairs. Literal releases 29 correct and two wrong.
Inspecting the 19 noncorrect two-loop cases highlights possible
reference and composition problems, rather than proving a mechanism.
The two literal errors are a partial quantity phrase and a relation's
intermediate entity mistaken for the answer. The stable neural error
selects a broader class that the provided fact also supports; the
publisher expects the specific instance. Some held examples have
weakly supported links between facts, while others ask for ordinary
category membership or morphological equivalence. These are manual
observations, not newly recoded ground truth; all original labels
and errors remain unchanged. The agreed wrong case's full-vocabulary
top candidate probabilities were 0.805 and 0.711 (candidate logit
margins 1.936 and 1.322), so high-confidence agreement alone is
insufficient. Correct versus wrong two-loop view medians are 3.940
versus 0.640 for logit margin, 0.906 versus 0.413 for probability.
These are descriptive, not thresholds.

**Decision:** do not tune on this closed panel. More loops alone
cannot repair weak or ambiguous evidence, and literal/consensus
combination cannot reach the gate even with perfect routing. The
next prospective task should separately test explicit typed
intermediate-binding evidence (including abstention for non-unique
support), with independently sampled/qualified source components
and a fixed acceptance rubric, not a confidence cutoff fit to these
48 examples. Use ordinary deterministic composition as the control
and account for its authoring and evidence acquisition costs. The
original QASC facts are answer-conditioned; evidence support is not
proof of causality or general reasoning.

Reproduce:

```sh
python -m unittest tests.test_qasc_reserve_diagnostic
python -m tools.qasc_reserve_diagnostic ../qasc ../sciq /tmp/qasc-audit.json
cmp audits/qasc-X675/diagnostic.json /tmp/qasc-audit.json
```

[Machine-readable closed-panel audit](../audits/qasc-X675/diagnostic.json)
contains only IDs, choice indices, categories, derived logit statistics
and receipt digests, not publisher question or fact text. The original
[X675 run](../runs/X675-dev-001/README.md) remains unchanged.
