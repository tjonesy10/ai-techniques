# X581: independent CLadder causal qualification

**Integrity: 6/6. Qualification: FAILED (7/12, target >=10).** Only seven of the twelve frozen qualification questions admit a verified polarity across source mechanism, visible text and conservative rounding. All seven agree with publisher labels; independent recursive computation matches all twelve exact contrasts within 1e-12. No model runs, no reserved labels, no source changes, no inference or deployment claim.

| Question ID | Rung | Contrast (unrounded) | Decision | Reason |
|---|---:|---:|---|---|
| 321 | 2 | +0.367274 | HOLD | Repeated conditioning phrases present incompatible probabilities as the same cell. |
| 2188 | 3 | -0.269880 | No | Single-mediator NIE, sign robust. |
| 2695 | 2 | 0 | Yes | No directed X-to-Y path; stratum Pearson correlation is not causal influence. |
| 6441 | 3 | +0.289768 | Yes | Chain-only mediation; total effect equals indirect effect. |
| 6610 | 2 | -0.267344 | HOLD | IV Wald sign alone does not generally identify ATE; source conditional Y terms disagree with enumerated CPT. |
| 15437 | 1 | -0.340189 | No | Conditional risk difference, cross-multiplied rounding bounds negative. |
| 18296 | 1 | +0.060440 | No | Marginal probability above 1/2; question asks less likely. |
| 23887 | 1 | +0.073454 | HOLD | Rare X and displayed rounded percentages permit both association signs. |
| 24949 | 3 | +0.024867 | Yes | Counterfactual minus factual in treated population, shared confounder posterior; no direct X-Y edge and M independent of confounder conditional on X. |
| 26786 | 3 | -0.361090 | HOLD | Ordinary nested natural direct effect requires conditional outcome mechanisms not given in the visible evidence. |
| 27209 | 2 | +0.027787 | HOLD | Source conditional Y terms mismatch CPT enumeration; displayed 64/65% also touch zero at rounding interval endpoints. |
| 27763 | 1 | +0.208213 | No | Positive risk difference; question asks smaller. |

Contrast units are probabilities/risk differences except Pearson observation is a diagnostic only. In 2695 the source key names a conditional risk difference, yet its value matches Pearson r=-0.0758286428 (actual risk difference -0.0507643791). The visible text says correlation, consistent with the calculation; the no-effect label follows from the graph, not this correlation. Four reconstructed conditional-probability cells (two for each of 6610 and 27209) differ from metadata, including 27209 P(Y|X=1) 0.677419 vs 0.649070. Independent recursive computation verifies the underlying joint contrast, not whether a disagreement originates in the generator, annotation process or source conventions. 321 repeats the same literal conditioning phrase across four lines, making exact latent model recovery insufficient. 23887's visible risk-difference numerator interval is [-0.00025, 0.01325]; the sign can reverse. 26786's natural direct effect as computed here differs conceptually from a stochastic mediator intervention; do not substitute those estimands.

Seven accepted out of twelve (58.3% coverage), no incorrect accepted labels in this small qualification set. Coverage gate not met. All three rungs represented (3/1/3 accepted). Five controls reject wrong archive, changed prompt digest, invalid CPT, flipped question direction and unrelated model receipt. The 47 supplied numerical cells include one Pearson check; 43 agree with independent rational reconstruction within tolerance and four disagree. Human-reviewed typed bindings are diagnostic aids, not a learned text-to-graph parser. Gold accessed only after remote frozen proposals; source JSON packages labels and annotations together, so this is field-access isolation, not physical dataset isolation. Publisher data are public, and neither contamination resistance nor out-of-distribution causal competence has been established.

## Reproduce

[Protocol](../../docs/cladder-causal-qualification.md) published as a6174e29d7ce671b367a9595eb52b5795f42d951 before qualification-field inspection. [Frozen proposal](proposals.json) published as 0a90ba38280ba7e35a3e4d795b6699b0db906eb4 before gold access. SHA256 of proposal 74dfef01a9a382c280b709b7aa3f0ea0868d79d8df6b017722aee0e436b2e929. [Independent audit](audit.json). Source and acquisition details in [X580](../X580-dev-001/README.md). From repository root with pinned source archive:

    python -m tools.x581_causal --input /tmp/cladder581.zip --cohort runs/X580-dev-001/results.json --output /tmp/X581-proposals.json
    python -m tools.audit_x581 --source /tmp/cladder581.zip --cohort runs/X580-dev-001/results.json --receipt /tmp/X581-proposals.json --output /tmp/X581-audit.json

Main CPU 1.323 s, separate audit CPU 1.825 s, excluding acquisition/imports; no power. Reproducible timings vary. No full raw text, source CPTs or reserved labels copied into repo.

**Next:** do not run a model against this cohort or consume its reserved split. Instead establish a bounded independently generated, source-verifiable causal perturbation fixture with matched observational/interventional/counterfactual variants, collisions of familiar wording vs inverted mechanisms, and explicit non-identifiability controls. Compare deterministic explicit symbolic mechanism/decision baselines and plain-language model proposals only once independently checked fixtures are stable; actual looped/ordinary CPU model attempts should assess both answer orders and hold behavior. Keep public source diagnostic coverage separate from newly generated mechanism-generalization work. CausalMix Lite remains a secondary candidate after licensing, source and outcome admission.

All seven repository validators passed (4,810 ledger records, 63 pinned resources). Full suite 716 tests: 715 passed, one skipped; three focused regressions passed. No paid resources.
