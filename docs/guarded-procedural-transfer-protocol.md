# X335: Guarded procedural transfer versus blind reuse

Inspired by [Continual AutoResearch](https://arxiv.org/abs/2611.05108v1). Isolate transfer of reusable candidate-search procedure, not weights or task answers. 64 independent synthetic streams of six regression tasks, seeds 335000–335063. Each stream's first three tasks share a family (linear, square, absolute, sine, exponential or hinge); next two share a different family; last is a two-feature interaction absent from all supplied hypotheses. Each task independently samples fresh feature identities, sign, coefficients and data. No scored output inspected before publication.

48 training, 32 development rows with noise at 2.5% clean training target SD; 64 noiseless interpolation and 64 extrapolation rows withheld for each task. Fits use analytic least squares with one supplied transform over one of eight columns, with new coefficients fitted per task. All four policies begin with the same 48-candidate exhaustive warmup (charged, reported separately). Subsequent tasks have at most 16 fits and same salted random ordering:
- reset: first 16 global candidates, no prior;
- blind: all eight candidates from previous winner's family, no escape;
- fixed mix: same eight followed by eight global candidates excluding the prior;
- guarded: same eight, stop if development normalized MSE <=0.01, otherwise continue fixed mix; retain previous task's selected family only if current winner passes threshold, otherwise reset next task.

Select by minimum development MSE, no hidden data during selection/prior updating. Independent scalar oracle generates truth; score clean interpolation and extrapolation normalized MSE using training signal variance, successful only if both <=0.025. Record first dev-acceptable fit (censored failures at 17), final correct, false dev release on hidden failure, selection regret against best evaluated hidden max error, candidate count, family shifts and outside-library. Count actual decision CPU per arm, shared fixture CPU, independent post-decision scoring CPU, elapsed and NumPy version. CPU times are not calibrated hardware-energy results.

Primary gates: guarded loses at most two correct transfers versus fixed mix, saves >=10% fits, shift correct >= reset, zero false releases across all 320 transfers, repeated-family correct >= reset. Fixed budget is maximum, not equal actual computation; report correct per fit, warmup overhead and policy CPU. Out-of-family control should not be considered learned merely because a low dev loss is obtained. Controlled feature basis supplied; no evidence for general research creativity or LLM ability. Audit deterministic recomputation and deliberate changed copy rejection.

```bash
OPENBLAS_NUM_THREADS=1 python -m tools.x335_guarded_transfer --output /tmp/x335
OPENBLAS_NUM_THREADS=1 python -m tools.x335_guarded_transfer --output /tmp/x335 --audit
```
