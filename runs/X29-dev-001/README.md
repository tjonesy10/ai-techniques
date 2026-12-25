# X29: forced lock conflicts and goal version

[Protocol](../../docs/telecom-transaction-proving-ground.md), [report](report.json). X28's one-variable Telecom shadow is now a local SQLite transaction. Forty lock conflicts actually returned SQLITE_BUSY while another connection held its uncommitted write; the contender then retried. Every user/agent order is deliberately exercised. Twenty child processes exited at exact pre/post-commit boundaries. This is not the original simulator; it uses a trusted local goal ledger and hypothetical cooperating setter/receipt API.

| Policy | Invalid effects, 8 races | Invalid effects, 4 crash scenarios | Historical receipt replays |
|---|---:|---:|---:|
| Fresh toggle | 3 | 2 | 0 |
| Scoped compare + receipt | 2 | 1 | 2 |
| Atomic setter + receipt | 2 | 1 | 2 |
| Scoped compare + goal epoch + receipt | 0 | 0 | 2 |
| Atomic setter + goal epoch + receipt | 0 | 0 | 2 |

All 60 outcomes match the authored gold; 40 observed lock conflicts, ten exit-before-commit and ten exit-after-commit. The state, log and receipt rolled back together precommit and survived together postcommit; all eight historical receipt replays returned original completion without re-execution. Forty conflicting receipt bindings rejected. Five deliberate negative verifier inputs rejected; 48 unit tests passed. Local run elapsed about 0.89 s.

**Key distinction:** a canceled/renewed goal can have the same device bit and scope revision. Without goal epoch checks, both receipt-bearing base arms act on the obsolete goal after cancellation or renewal wins the transaction. They cannot disambiguate a lost-before-commit retry after user cancellation either, because no receipt exists. A trusted active-goal epoch inside the same transaction prevents these first effects; versioned receipt preserves history if execution won before cancellation. The goal-aware true setter can no-op after the user already restored service, while scope compare conservatively returns stale. Renewal is intentionally treated as requiring new review even when desired value still matches. No actor can infer an unrecorded human change of mind, and a trusted local goal version is not authentication or a human approval proof.

No race fairness, remote effects, physical power loss, official simulator, LLM grounding, or production reliability established. All inputs are authored synthetic cases. Next use the common interface to test actual language-model proposals and multi-step task dependency changes; don't equate a verified local effect with general long-term agent competence.
