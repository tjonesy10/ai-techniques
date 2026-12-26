# X159 — cross-domain source-backed argument spans

**Negative: all substantive gates fail.** A context-aware learned span ranker trained on HammerBench transfers poorly to fresh SGD scenarios, even when supplied the correct tool and field. Extra context expands the candidate space but does not solve value binding. This is a diagnostic of a narrow extraction component, not a complete agent.

[Registered protocol](../../docs/typed-evidence-span-grounding-protocol.md) • [audit](audit.json) • [X154](../X154-heldout-001/README.md) • [X157](../X157-dev-001/README.md)

Frozen MuddleBench P2. 852 HammerBench training and 100 validation records, each with two field diagnostics; 64 previously unscored SGD quads selected by stable hash, 256 records, 62 source tasks across 19 domains, 512 field cases. Correct tool/slot supplied but not missingness, target/prefix evidence location, answer value, edit operators or twins. Candidate spans are actual source text slices of 1–8 words. Oracle source-value match scored independently, no generated value or real action. No truncation. Missing K has no accepted value; abstention on present K/S reduces useful coverage.

| Method | All correct spans /384 applicable | Present K /128 | Explicit S /128 | Rewritten S /128 | Wrong releases on missing K /128 | Value-only /384 applicable | Candidates |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lexical target (validation-selected) | **40** | 18 | 22 | 0 | **0** | 54 | 55,782 |
| Lexical context | 40 | 18 | 22 | 0 | 18 | 62 | 355,958 |
| Learned target | 4 | 0 | 4 | 0 | 5 | 6 | 55,782 |
| Learned context | 4 | 0 | 4 | 0 | 18 | 6 | 355,958 |

Thresholds lexical .90, learned .99, frozen from HammerBench validation only. Learned context exact coverage 1.04% vs 10.42% target lexical, difference −9.375pp, quad-cluster percentile CI [−13.02, −6.24] pp. In missing K, 14.06% wrong releases, failing 10% maximum. All substantive floors fail. Unthresholded correct totals 52/46/21/25 respectively. Even lexical target weak: 54 value-only vs 40 with correct source, highlighting why value matching alone is insufficient. Score and release are diagnostics, not user-facing execution.

Context candidate ceiling 312/384 (81.25%) vs target 234/384 (60.94%): 128/128 present K, 106/128 explicit S, 78/128 rewritten S in context vs 0/128 in target. Thus gold key spans are available in many cases but rankers cannot distinguish them reliably; no contiguous exact source span for the remaining 72 cases (includes strict normalization/referent annotation limits). More candidate recall is not enough and no claim of perfect memory.

Fit/validation/score time 6.276/.766/3.628s, repeat 5.765/.695/3.491s, 380,272/381,360 KiB peak process RSS, single-thread BLAS, context candidate count 6.38× target. Identical compressed score/receipt artifacts; independent manual numeric logits and source-offset/value checks on all 200 validation and 512 fresh evaluation cases, seven corruptions rejected. Shared deterministic candidate feature generator, not independently reimplemented training; no raw source text or answer values published. Results are negative cross-domain transfer evidence rather than general inability of small models.

Next: use actual typed source adapters and deterministic transformations (dates/numbers/entities) with provenance and a reference-resolution model that can distinguish source role and chronology. Test each on a new publisher-domain group before combining; do not promote any of these weak classifiers as an authority gate.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x159_run SOURCE /tmp/x159-a.json.gz
python -m tools.x159_run SOURCE /tmp/x159-b.json.gz
python -m tools.x159_audit SOURCE /tmp/x159-a.json.gz /tmp/x159-b.json.gz /tmp/x159-audit.json
```
