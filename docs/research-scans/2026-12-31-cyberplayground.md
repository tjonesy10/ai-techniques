# CyberPlayground: defensive evaluation scope

[CyberPlayground: A Controllable Benchmark for Repository-Level Agentic Vulnerability Discovery](https://arxiv.org/abs/2612.18102v1), primary full text reviewed December 31.

The paper evaluates how completely agent-assisted defensive software audits cover known, controlled ground truth: 178 blind audit tasks, 501 synthetic defects across 90 open-source repositories, nine frontier models. Reported verified recall ranges from 29.9% to 61.7%, with 20.2% of known targets verified by no model. A passing audit is therefore insufficient evidence that a repository is secure. Distinguishing evidence actually inspected from findings accepted by an independent check is useful beyond security audits. The authors use separate source-exposure and verification measures instead of unverified finding counts alone.

Limits: threat-model definitions vary; synthetic changes do not rule out memorization of the underlying project. The authors' indirect popularity proxy does not establish lack of contamination. Application-specific automated oracles bias admission toward testable cases; a benchmark cannot guarantee full completeness. No executable materials or vulnerability details imported or executed. Author-reported, not independently reproduced.

**Lab application:** use analogous non-offensive correctness tests in our own controlled repository: predeclared requirement coverage, independent regression and permission-invariant checks, explicit unresolved findings and uncertainty, no claim of completeness from a model's voluntary stopping. Keep end-to-end independent checks and reproducible evidence separate from the agent's self-report. No live-target discovery, exploit reproduction or optimized vulnerability-hunting experiments planned.
