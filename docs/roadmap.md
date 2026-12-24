# Experiment roadmap

The most useful first question is not which model resembles the brain most. It is which workload can be completed acceptably under a measured system budget, and what changes reduce energy without hiding work or lowering reliability.

## Candidate portfolio

1. **Small model plus exact memory and checked actions**: start with cheap deterministic decisions and lossless event storage; use a model for ambiguity and a validated planner for actions. Test if exact recall and rules make a small model adequate.
2. **Dynamic specialist portfolio**: compare dense, recurrent/state-space, hybrid, sparse and low-bit models. Route by observed task quality and energy, not provider price. Include routing/retry costs and hardware support.
3. **Continually learning research agent**: separate candidate generation from evidence, verification and skill promotion. Maintain state through interruptions and review new rules on held-out cases before promotion.

These systems are hypotheses, not implementation or benchmark claims.

## Run order

- X01: establish instrumented energy baseline and route policies. Start with local CPU or available accelerator and a wall meter.
- X02: exact memory and symbolic rules, with deliberate contradictions and stale information.
- X03: independent verification of creative search and known-invalid candidates.
- X04: durable work and safe handoffs under injected failure and restarts.
- X05: compare neural architecture alternatives on matching local budgets. Defer expensive training and unsupported hardware.
- X06: search compositions subject to energy, time, working memory, data and quality constraints; static smallest-adequate baseline must be competitive.

Freeze task suites and held-out examples before measuring. Use same-model controls where possible and blind independent acceptance. Report per-task outcomes, failure modes, human review time, cost and all failed runs. Do not claim general intelligence from a narrow success.

## Initial gaps

No source in the seed establishes a general-purpose system operating at 20 W wall power. No evidence establishes perfect retrieval or general creativity. Hardware-specific and estimated results require direct tests. Trust, privacy, authorization, multi-agent coordination, pretraining/distillation, retrieval security, calibration and longer-term real-work evaluation need deeper targeted research. No leaderboard until comparable runs exist.

The first report should contain measured wall power, accepted tasks, joules per accepted task, latency, and a comparison to the simplest deterministic or fixed-model baseline. A cheaper approach winning is a valuable finding.
