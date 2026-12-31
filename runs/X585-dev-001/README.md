# X585 development: independent causal-evidence publication

Protocol: [X585](../../docs/causal-evidence-prepublication.md). Protocol commit 865a598419771958fa23b4ada38068276d29ea75; implementation frozen at a85494b4752032684bfc061ba2a58a0fbfbc181c before execution. All data are synthetic, using X584's reused development cohort, not a new holdout. No model inference or external interventions.

| Source mode | Active correct | Fixed correct | Active reads | Fixed reads | Full-authorized oracle correct |
|---|---:|---:|---:|---:|---:|
| Exact | 832 | 832 | 1216 | 1472 | 832 |
| Bounded intervals | 708 | 684 | 1302 | 1520 | 712 |
| Missing | 0 | 0 | 1728 | 1728 | 0 |
| Contradiction | 0 | 0 | 1152 | 1152 | 0 |
| Declared incomplete catalog | 0 | 0 | 0 | 0 | 0 |
| Total | 1540 | 1516 | 5398 | 5872 | 1544 |

Each arm evaluated 7,200 case-revisions per repeat; four paired AB/BA/AB/BA runs, fresh database/cache each time. All outputs repeated exactly. The independent analytical model verified current receipts and candidate labels inside the publication transaction, and the post-run audit checked the expected source values, address/authentication, and decisions. Eight mutation controls held. All six integrity gates passed (no wrong determinate releases in the admitted catalog). Missing and contradictory evidence cannot eliminate to a spurious single candidate.

**Efficiency gate failed**: 8.07% fewer reads overall (threshold 15%), active median 1.723 vs fixed 1.871 ms CPU per accepted correct release, but active won just 2/4 pairs (threshold 3/4). Active improved interval coverage by 24 cases (four below the full-evidence oracle); the exact-mode read saving replicated X584. Retain the publication guard, prefer fixed simple acquisition as default pending evidence of robust savings. Do not redefine the outcome using only successful modes.

An explicit outside-catalog mechanism triggers only when both interventions are imposed together while underlying roots are zero. X and Z diagnostics remain [22,22]/128, but joint intervention changes from [22,22] to [22,76]/128. The closed-catalog verifier would release zero instead of the true positive effect if told the catalog is complete. An honest incomplete declaration yields HOLD; signatures and a correct independent implementation cannot establish completeness. No claim of broad causal reasoning or security; public fixture HMAC, modeled root/noise and bounds are assumptions.

Reproduce on local CPU, standard library:
```sh
python -m tools.x585_causal_gate --output runs/X585-dev-001/receipts.json.gz
python -m tools.audit_x585 --input runs/X585-dev-001/receipts.json.gz --output runs/X585-dev-001/audit.json
python -m unittest discover -s tests -p test_x585_causal_gate.py -v
```

[Audit summary](audit.json), [compressed receipts and paired timing](receipts.json.gz). Three targeted tests passed. CPU includes construction, source simulation, receipt admission, verifier, and publication; post-run audit 1.535 s separate. No power/cost extrapolation. The experiment did not test crash recovery anew (X584 did), real concurrent hostile writers, noisy intervals that fail coverage guarantees, or authority of a real source. Next: independently check catalog admission using explicit interaction/identifiability contracts; do not make a statistical assurance claim from identical evidence. Prefer a bounded real source with known revision and semantics rather than more synthetic query variants.
