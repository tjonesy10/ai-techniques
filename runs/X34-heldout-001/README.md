# X34: checked paraphrase normalization and refusal boundary

Fresh public source: 64 ordinary + 64 hard rows 2701–2764 at pinned authors' repository. Thirteen scripted variants per base; 1,664 cases and 4,992 mode decisions. See the [registered protocol](../../docs/paraphrase-boundary-proving-ground.md). Exact source hashes and per-case receipt results are retained, not the original or paraphrased raw text.

| Mode | Correct supported (896) | Correct genuinely changed supported (739) | Unsupported admitted (768) |
|---|---:|---:|---:|
| Strict X32/X33 | 415 | 258 | 256 |
| Checked normalization + certificate gate | 896 | 739 | 0 |
| Deliberately lossy sanitizer | 896 | 739 | 768 |

All 896 checked normalized labels matched the independent SymPy result; producer checked 1,792 query-side proof/model certificates during evaluation. Zero supported wrong answers; strict abstained on 481 supported variants. Original labels were independently verified for all 128 source rows. The 157 supported identity variants (including originals) are excluded from changed-input coverage.

**Boundary finding:** the raw controlled compiler interpreted "Some people are blue" and "Most people are blue" as bits of its adjective grammar and accepted 256 unsupported inputs. The new front-door guard refuses these and the four other unsupported variant families (six in total). It does not silently alter existential, majority, exception, disjunction or modal meaning. The deliberately lossy baseline deletes such meaning and reaches a plausible verdict for every unsupported case, demonstrating why final answer correctness alone is not a safe interpretation gate. Raw X32 compiler remains a controlled-source-only component; do not deploy it as unrestricted natural language.

Transformation receipt is bound to the original raw context hash and normalized target hash, with exact sentence-level operations. A separately implemented replay validates allowable rewrites. All 2,688 corrupted receipts rejected (896 each of stale raw source hash, added fact with recomputed target hash, missing operation). Proof verification then binds to the normalized text; receipt connects it back to original wording. Case, ordering, permitted contractions, postfix/whenever conditional rewrites and query polarity flips are scripted not model-generated. Source rows and variants are correlated; do not infer general paraphrase, ambiguity handling or language understanding from this narrow controlled set. No model or watts measurements.

Reproduce by retrieving the exact pinned 64-line ranges with no trailing newline, then:
```sh
python3 benchmarks/paraphrase_boundary/evaluate.py --data /tmp/rt-para --out /tmp/x34
python3 benchmarks/paraphrase_boundary/verify.py --data /tmp/rt-para --run /tmp/x34
python3 -m unittest discover -s tests -q
```
