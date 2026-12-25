# X32: fresh-range source repair and relational compiler

The experiment was frozen before fetching four new 128-row blocks of each source. Previous X31 ranges were used for development, not for the new evaluation. The exact pinned repository, input files, one-based line ranges, and restrictions are in [the protocol](../../docs/logic-grounding-proving-ground.md). Report manifests give exact retrieved hashes. The raw source texts are not copied here.

| Representation | Supported / rows | Correct published labels | Independently checked formula sides |
|---|---:|---:|---:|
| Ordinary strict source header | 450/512 | 450/450 (subset of repaired arm) | Included below |
| Ordinary label-blind repaired source | 512/512 | 512/512 | 1,024 |
| Ordinary bounded text compiler | 512/512 | 512/512 | 1,024 |
| Hard source, polarity-free | 512/512 | 512/512 determinate | 1,024 |
| Hard bounded text compiler | 512/512 | 512/512 | 1,024 |

The defect recurred: 62 new ordinary rows had final query variable indices exceeding the declared variable count; base clauses were valid. Narrow normalization changes only the header, not a clause or query sign, and needs no labels. All repaired rows were published unknown examples and indeed had satisfying assignments for both polarities. Combined with the 59 strict rejects from X31, this is 121 occurrences over 1,024 sampled ordinary rows (these are selected contiguous blocks, not a prevalence estimate for the entire dataset).

Direct text grounding now supports unary adjectives, one named variable in universal conditions, explicit relational verbs, pronoun references, grounded multi-entity rules, and open-world classical negation in a deliberately bounded controlled grammar. It uses neither gold labels nor supplied CNF. Independently checked SAT sides (4,096) and all satisfying-assignment witnesses agree. Ordered source/query pair matches direct text on all 512 ordinary, only 111/512 hard; reversing the hard source sign matches 401. Thus source polarity is not a reliable text interpretation. Unordered pairs agree on all 1,024. Eight negative controls and 56 unit tests passed.

Fresh row ranges are disjoint, but not independently generated: hard sample has 265 unique IDs among 512 rows, 24 row IDs appeared in the prior sample, and no exact theory-string overlap across the earlier ranges in either source. The ordinary sample has 512 unique IDs and none previously observed. Report both row and identity counts rather than claim independence. Text labels and source pairs check the compiler, but the independent SymPy verifier shares that compiler and is not a second NL parser. No broad natural-language understanding, actual LLM performance, deployed system, or energy claim.

The result supports a useful architectural direction: when a problem fits an explicit trustworthy grammar, let a deterministic compiler and exact specialist solve it, and reserve a language model for interpretation of unsupported inputs. Next test sentence-level evidence binding, genuinely ambiguous inputs and rejecting off-grammar language, rather than continuing to optimize on this same benchmark.

Reproduce with the raw connector output (UTF-8 exact ranges separated with newlines, no trailing newline as captured):
```sh
python3 benchmarks/logic_grounding/evaluate.py --data /tmp/rt-fresh --previous /tmp/rt-slices --out /tmp/x32
python3 benchmarks/logic_grounding/verify.py --data /tmp/rt-fresh --previous /tmp/rt-slices --run /tmp/x32
python3 -m unittest discover -s tests -q
```
