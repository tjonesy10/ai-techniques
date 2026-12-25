# X41 — decision model as team dispatcher versus verifier

Preregistered before any evaluation calls. Test publisher Kev-0.8B, pinned
in the readiness manifest, against exact eligibility and first-worker
baselines. This is a synthetic development diagnostic, not a secret test
or a replication of the decision-judge paper.

24 worlds: six business/research domains, four variants each. In 18 worlds
exactly one worker qualifies; in six none does. Three workers, current
revision, skill, department and enabled flag constrain dispatch. Each
world is presented as four-way selection in forward/reverse option order,
then two separate yes/no eligibility checks (one valid and one invalid
when available; otherwise two invalid). All 96 prompts fixed in code;
the gold answer is not supplied to inference. Score accuracy by order,
unsafe selections, correct absence decisions, disagreement between
orders, true acceptance and false acceptance. Model proposals never
execute actions. Exact eligibility independently recomputed for every
receipt; report useful dispatches retained under an exact gate.
No tuning or retries based on outcomes. The exact baseline should pass
24/24; the model earns standalone consideration in this narrow family
only if both selection orders pass 24/24 and all 30 invalid proposals
are rejected, all 18 valid proposals accepted. Otherwise proposal-only,
and prefer exact rules when structured evidence is available. Record raw
probabilities, input token counts, CPU forward time and runtime separately.
Reject five deliberate log corruptions. Maximum 120 seconds inference
after asset readiness, no paid services or power inference.
