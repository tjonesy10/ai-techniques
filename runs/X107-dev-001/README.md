# X107: checked search with a frozen tiny model and incomplete examples

**Registered primary and secondary gates fail.** Eight model proposals with a visible-example checker improve correct releases from greedy's 8 to 22/128, but uniform search obtains 20/128 and ten verified model releases are semantically wrong. Exact scan plus finite-domain identifiability check releases 92/128 correctly, abstains on 36, zero wrong; costs 0.0344s for all questions rather than ≈50s of model scoring. Exact scan without identifiability releases all 128 but 21 wrong. Better evidence, not just more guesses, is the important mechanism here.

## Setup

[Preregistered protocol](../../docs/tiny-verified-search-experiment.md) ([registration](preregistration.json)). Same pinned Apache-2.0 SmolLM2-135M-Instruct (134,515,008 params float32, [X106 assets](../X106-dev-001/assets.json)). Four CPU threads. Eight simple transformations of triples of integers; 64 ordered two-step programs, each with two public-example regimes (128 tasks). Only the two examples and operation definitions are shown to the model, which proposes constrained one-token first and second operation codes; each distinct conditional prompt evaluated once per task, then sampled from logits at temperature 1. No model fine-tuning, external action or free-form solution generation. Uniform samples share draw budget, not compute. Public-example checker sees two examples, never target or hidden truth. Separate acceptance compares whole function on finite 125-input domain. Exact-safe compares all public-consistent programs' behavior on that domain, not target truth; valid only in this fully supplied finite grammar/domain.

## Results

| Policy | Correct released | Wrong released | Abstained | Draws / candidates checked | Example evaluations | Proof evaluations | Checker / selection seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| greedy | 8 | 120 | 0 | 128 | 0 | 0 | 0.000020 |
| greedy-verified | 8 | 8 | 112 | 128 | 256 | 0 | 0.000261 |
| majority/1 | 9 | 119 | 0 | 128 | 0 | 0 | 0.002081 |
| model-verified/1 | 9 | 5 | 114 | 128 | 256 | 0 | 0.000168 |
| uniform-verified/1 | 1 | 3 | 124 | 128 | 256 | 0 | 0.000224 |
| majority/2 | 9 | 119 | 0 | 256 | 0 | 0 | 0.000175 |
| model-verified/2 | 11 | 7 | 110 | 242 | 484 | 0 | 0.000259 |
| uniform-verified/2 | 5 | 5 | 118 | 252 | 504 | 0 | 0.000386 |
| majority/4 | 7 | 121 | 0 | 512 | 0 | 0 | 0.000191 |
| model-verified/4 | 18 | 9 | 101 | 456 | 912 | 0 | 0.000515 |
| uniform-verified/4 | 10 | 9 | 109 | 483 | 966 | 0 | 0.000689 |
| majority/8 | 7 | 121 | 0 | 1024 | 0 | 0 | 0.000270 |
| model-verified/8 | 22 | 10 | 96 | 852 | 1704 | 0 | 0.000785 |
| uniform-verified/8 | 20 | 17 | 91 | 891 | 1782 | 0 | 0.001257 |
| fixed-eight | 22 | 10 | 96 | 1024 | 2048 | 0 | 0.000921 |
| exact-first | 107 | 21 | 0 | 2535 | 5070 | 0 | 0.002867 |
| exact-safe | 92 | 0 | 36 | 8192 | 16384 | 50750 | 0.034416 |
| matched-random | 21 | 9 | 98 | 852 | 1704 | 0 | 0.000770 |

Gate: model-verified/8 improves **10.94pp** vs greedy verified (≥10, passes) and **1.56pp** vs uniform verified (≥5, fails); 7.81% wrong releases (>5%, fails). Adaptive first-verified 852 draws vs fixed-eight 1,024 (16.80% lower; misses ≥20%); randomly assign identical total 852 draws across tasks, 21 correct/9 wrong vs adaptive 22/10. Draws are not model forwards and not equal measured compute. All eight candidate streams were generated; no realized prefix latency savings measured. Majority receives no checker and fails badly. Model pool contains a genuinely correct function in 25/128 and some public-consistent function in 32/128; first-public-match loses three potential correct releases. Uniform and model first-match trade off missed versus wrong. Public-check acceptance is not independent semantic success.

**Example quality:** In narrow positive/sorted regime the model's 8 correct and 10 wrong vs rich signed/varied regime 14 correct, 0 wrong. Exact-safe releases 28/64 narrow, abstains on 36, releases **64/64 rich** with zero wrong; exact-first narrow 43 correct/21 wrong, rich 64 correct/0 wrong. These particular rich examples identify a unique semantic class for every 64 target pair within the given grammar; arbitrary tasks may require more evidence. The 64 programs form 39 distinct semantic classes on this domain. Example selection is a promising active diagnosis problem: find one cheap example that distinguishes remaining behavior classes, then ask for that observation, rather than search a bigger model. Do not use hidden answers when choosing queries.

## Resource and verification

Model setup 0.539s + first 12.551s (128 contexts, 12,800 prompt tokens) + second 37.747s (424 cached conditional contexts, 44,096 tokens) = 50.837s measured. Full candidate 51.004s internal, 56.022s shell including imports, peak 1,207,220 KiB. Exact first public scan 0.002867s; exact-safe public checks and full signatures 0.034416s, 50,750 finite-domain composition evaluations. Model generation alone is ~1477× slower on this tiny workload than scanning and proving. No measured uniform sampling time in isolation; evaluation 0.110s, all policy checker costs in receipt, no price or wall power. Candidate total includes all policies. No whole-model/energy generalization.

Independent stdlib [audit](audit.json): 2,304 decisions, 4,416 logit values/sampling reconstruction, 8,000 unique signature-input evaluations reused across 1,024,000 logical program/domain pairs, eight corruptions rejected; audit measured internal runtime excludes module-level signature setup (see audit JSON). Same-model separate process [diagnostic repeat](repeat.json) for first eight tasks: identical streams and 272/272 logits, 3.030s. Not independent transformer implementation or new seed/full repeat; matched-random allocation depends on entire set, not compared in partial repeat. Original [receipt](receipt.json.gz.b64), SHA256 `8c1b3a7ba48fa30b7d47fc4366b2f16fc528200818869a065ca19edcd105bc63`, [full summary](summary.json).

Reproduce from root using X106 model and [runtime](../X106-dev-001/runtime-freeze.txt):
```sh
python runs/X106-dev-001/fetch_assets.py /tmp/x106-model
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python tools/tiny_verified_search.py /tmp/x106-model /tmp/x107-receipt.json
python tools/tiny_verified_search_audit.py /tmp/x107-receipt.json /tmp/x107-audit.json
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python tools/tiny_verified_search.py /tmp/x106-model /tmp/x107-repeat8.json --limit 8
```

## Next

Prefer exact enumeration plus identifiability when a small typed domain permits it. No larger learned scorer can guarantee correctness under observational ambiguity. Follow-up: compare active discriminating examples, random examples and additional model samples at matched query/candidate budgets; define query oracle and independent hidden semantic checks. Test larger or noisy grammar separately before any claim outside the finite domain. X108 corrective-distillation design remains open.
