# X476: local semantic binding with recursive role frames

All six gates passed **for the bounded synthetic COGS frontend only**. The grammar-biased local parser factors noun phrases and clauses before binding full predicate identities and roles; no neural weights were trained or executed. Existing RASP-for-ReCOGS author-reported results already demonstrate near-perfect COGS compositionality, so this is a reusable local reference, not a new state of the art. See [protocol](../../docs/wsp-local-binding-protocol.md).

| Cohort | N | Full sentence cascade exact | Pooled local exact | Typed local exact | Typed held | Typed wrong |
|---|---:|---:|---:|---:|---:|---:|
| Original test, text-disjoint | 3,000 | 2,880 | 2,686 | 2,999 | 1 | 0 |
| Previously scored gen, lexical diagnostic | 18,000 | 9,657 | 14,686 | 17,993 | 7 | 0 |
| Previously scored gen, structural diagnostic | 3,000 | 0 | 2,376 | 2,985 | 15 | 0 |
| Derived nested CP +1 | 3,000 | 652 | 2,686 | 2,999 | 1 | 0 |
| Derived nested CP +4 | 3,000 | 0 | 2,686 | 2,999 | 1 | 0 |
| Derived nested CP +8 | 3,000 | 0 | 2,686 | 2,999 | 1 | 0 |

The test inputs had zero exact text overlap with train/dev/gen. The nested sets share their base test meanings; these are 9,000 constructed stress cases, **not 9,000 independent novel source meanings**. Three depths preserve exact anchor indices, nested complement edges and full lexical identities. Gen results are diagnostic only: the prior X475 experiment used gen. Train-only decomposition retained 24,012 aligned rows and 12 pooled/683 verb-specific frame keys. Explicit lexical primitives recover most earlier misses. One original test row remains held at every stress depth. None of these results establish robust general English interpretation, correctness of the original annotations, or an authorization boundary.

Independent token-stream reference audit agrees with all 33,000 scored receipts, including predicate, role and anchored argument identity: 32,974 detected controls per mutation type across the three score sets (these are metric controls, not model adversarial robustness). Every score repeated byte-identically. Pinned test SHA256 68f8e51e9f6d9cd22d64efe68dd21d7ea5ba327e9a2359481030161aea757035; nested source SHA256 f2905f4ad8cbebccec39387ffc168827a2ef88b3382093b35498a9663a2ac17e. Source acquisition 2.374s elapsed and nested construction 0.445s elapsed. CPU/RSS fit+all arms, repeat and separate verifier in score.json. Highest CPU 6.925s (nested primary); highest primary RSS 124,204 KiB (gen). No inference-per-arm or neural economic claim.

Reproduce from [pinned COGS source](https://github.com/najoungkim/COGS/tree/165a7b669eade971fa47bf568a2e51925360fed8/data), MIT license, download train/dev/gen/test TSV into /tmp/cogs. Raw datasets and raw predictions not committed.

```sh
python3 tools/x476_counterfactual.py /tmp/cogs/test.tsv /tmp/cogs/nested.tsv /tmp/cogs/{train,dev,gen}.tsv
for x in test gen nested; do
  seen="/tmp/cogs/train.tsv /tmp/cogs/dev.tsv"
  if [ "$x" != "gen" ]; then seen="$seen /tmp/cogs/gen.tsv"; fi
  if [ "$x" = "nested" ]; then seen="$seen /tmp/cogs/test.tsv"; fi
  python3 tools/x476_local_binding.py /tmp/cogs/train.tsv /tmp/cogs/$x.tsv /tmp/cogs/$x-476.json /tmp/cogs/$x-476-time.json $seen
  python3 tools/audit_x476_local_binding.py /tmp/cogs/$x.tsv /tmp/cogs/$x-476.json /tmp/cogs/$x-476-audit.json $seen
  python3 tools/x476_local_binding.py /tmp/cogs/train.tsv /tmp/cogs/$x.tsv /tmp/cogs/$x-476-repeat.json /tmp/cogs/$x-476-repeat-time.json $seen
  cmp /tmp/cogs/$x-476.json /tmp/cogs/$x-476-repeat.json
done
PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

Next: freeze a typed binding-program interface that iterates across NP/CP frames, preserving event and argument anchors in state, and compile the same transition contract into recurrent weights with independently tested transition, terminal, mutation, precision, depth and total cost boundaries. Compare exact code and do not claim a speedup. For language transfer choose unrelated human-authored controlled language with independently checkable meaning, rather than tune further on COGS. Tie the interface to the integrated worker's typed proposal and approval boundary.
