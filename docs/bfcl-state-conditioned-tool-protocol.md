# X320: Does verified preceding state help a small model select the next read?

Follow X319's exact public mock filesystem replay. The generation problem remains distinct: a model must infer the next relevant read action from a natural-language user request, not simply execute an oracle action.

Use the same pinned BFCL V3 source files and source simulator. Structural eligibility: later turn containing exactly one supported read operation on a verified source prefix, one user-authored message per preceding/current turn, both prompts at most 2,300 UTF-8 bytes. 37 eligible turns across 30 distinct dialogues; deterministic SHA salt order, at most one turn per dialogue, first 12 dialogues. Source references determine eligibility and evaluation, **not** which tool is exposed to the model. Both arms offer the identical ten read-only tools, argument signatures and defaults; no expected next action, expected result, source future turns or reference trace appears in either prompt. State reconstructed from oracle prior actions and verified against the tree implementation, not a model-achieved preceding history. No file contents supplied in prompts.

Two paired contexts: (1) current user request and prior user requests, (2) same text plus compact preceding observed cwd and immediate file/folder names/types. Alternating arm order by deterministic selected case. 24 actual Dory2.0-4B greedy JSON forwards, one loop, pinned checkpoint and runtime, six CPU threads, 1,024 context and 96 output tokens, unchanged X310 C++ harness with 1,200s cap. Output too long/context overflow/invalid counted rather than excluded. Exact JSON object with tool name/typed args, optional defaults, or explicit empty object. Only allowlisted read names, primitive typed values, no arbitrary execution. Valid decoded model actions run on the synthetic in-memory mock with oracle prior state; no actual tool calls or host mutations.

Primary exactness is full normalized action equality against gold name and arguments. Separately report exact non-error read output (can agree coincidentally); valid but non-exact actions, errors, holds, invalid outputs, and case inference CPU per exact action. Adoption gates for state arm: >=8/12 exact actions, >=2 more than history, no increase in wrong valid calls, >=2 additional exact non-error outputs, <=1.25x baseline CPU per exact action. All five required. Include all 24 actual forwards in timing; report full process separately. No extrapolation to official BFCL scores, user authorization, or model-led multi-turn execution.

Audit independently parses generated JSON, binds defaults by alternate loop and evaluates candidate output in the pinned original tree instead of flat map, compares every row and aggregation. Source selection and reference action identity shared. Reject copied corrupted boolean. Archive hashes and counters, not source state content or model output text. If interrupted, record abort with partial count and retry the original frozen protocol.

```sh
python -m tools.x320_bfcl_state_conditioned --source /tmp/bfcl-multi --workspace /path/to/models --output /tmp/x320
python -m tools.x320_bfcl_state_conditioned_score --source /tmp/bfcl-multi --output /tmp/x320
python -m tools.x320_bfcl_state_conditioned_score --source /tmp/bfcl-multi --output /tmp/x320 --audit
```
