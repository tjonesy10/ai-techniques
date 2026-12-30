# X528: regular-language semantic isolation and witness compiler

[Protocol](../../docs/regex-semantic-admission-protocol.md) published at `622c849ca37b2263c4263e99f3785210321e6d91` before the run. Reproduce with the X527 pinned external NL-RX dataset and `timeout 240 python3 -m tools.x528_regex_semantic <pinned-source-root> runs/X528-dev-001/result.json`. The data SHA pins are checked before compilation; the only allowed domain is full-string matching on printable ASCII (32–126), not arbitrary regex dialect or Unicode. No upstream software execution or published raw data.

**Exact-string isolation is not semantic isolation.** 4,840 of 4,855 eligible paired texts are admitted (99.69%); 15 unique patterns exceed the 256-state determinization cap, and remain excluded. Of 4,670 unique admitted strings, 2,149 distinct regular languages remain, with the largest language represented by 182 different target strings. All six frozen gates passed.

| Split | Dev pairs | Heldout pairs | Shared languages | Heldout pairs with a dev language |
|---|---:|---:|---:|---:|
| X527 exact-only | 3,883 | 957 | 278 | 608 (63.5%) |
| Semantic components | 3,985 | 855 | 0 | 0 |

The new split has 1,755 development and 394 heldout language classes, no shared pair, normalized prompt or exact target, including connections via ineligible rows. 109 of 9,402 normalized text keys map to more than one *admitted distinct language*, rather than merely distinct regex strings. They are ambiguity/error flags, not independent adjudication.

Per replay, 494,686 fullmatch comparisons to Python (bounded test set), 2,521 independent product traversals of original non-minimized DFAs for different expressions in the same canonical class, and 2,148 adjacent distinct-class comparisons with shortest distinguishing witnesses; zero mismatches. All six controls passed. Largest admitted DFA 255 states. Exact reverse-order digest `9c7712fb35db11b579d6389146529be4954e03890e8205bbb20b18de7641dfb0`. CPU 105.75/79.43 s, wall 105.94/79.72 s; end-to-end wall 185.84 s including file read and serialization, under the registered 240 s cap. Timings include simultaneous dependency installation/full-suite work in the first stream, not an isolated throughput benchmark. [Raw evidence](result.json).

The shortest witness check establishes equivalence or difference between the compiled finite automata within the stated alphabet. Bounded Python probes are independent execution checks, not a proof the parser/compiler or dataset intent is universally correct. Both splits involve identical upstream construction and therefore have related generator templates; semantic isolation is not independent human intent or novel problem generalization. No model inference/training or power measurement. The planned next experiment uses frozen semantic-disjoint language-only inputs; generate compositional candidate programs without heldout labels and independently check equivalence/counterexamples, distinguishing true ambiguity from incorrect reference interpretation. Keep the ordinary DFA baseline for any subsequent compiled-weight recurrence, including construction and verification costs.

## Verification

Three focused tests pass. Repository-wide checks and suite results recorded below.

Full pinned-dependency suite after ledger/derived generation: 583 tests, 582 passed, one skipped. Earlier runs before the experiment row and derived refresh correctly flagged the incomplete ledger and generated findings; both resolved with final regeneration. Corpus (4,534 records), resources (61 pinned entries), preregistration, findings/frontier/site check, internal Markdown links and diff checks all pass.
