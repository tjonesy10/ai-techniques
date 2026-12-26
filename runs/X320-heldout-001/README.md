# X320: Actual Dory tool selection with oracle preceding state

[Frozen protocol](../../docs/bfcl-state-conditioned-tool-protocol.md). 24 actual Dory calls across 12 fixed distinct public BFCL dialogues. Both arms see identical read-only tool catalog, current user request and prior user requests. State arm receives exact current cwd and immediate names/types reconstructed from verified oracle prior actions, not gold next action or file contents.

| Context | Valid | Exact action | Exact non-error output | Wrong valid | Error output | Explicit hold | CPU sec/exact action |
|---|---:|---:|---:|---:|---:|---:|---:|
| history | 10/12 | 4/12 | 5/12 | 6/12 | 1/12 | 0/12 | 87.10 |
| state | 9/12 | 6/12 | 6/12 | 3/12 | 0/12 | 0/12 | 71.26 |

3/5 registered gates passed. Do not promote state projection alone as a sufficient model tool-selection improvement. Full process 778.94 CPU s, 134.39 wall s, 3,332,300 KiB peak RSS. Case inference CPU includes every attempted forward, with full-process costs separately reported. Exact output alone can agree coincidentally; exact action gate is independent.

The first audit failed on two receipt hashes because the reference tree emits WC result keys in a different insertion order from the flat interpreter. Corrected only predicted-output hash serialization to canonical sorted JSON, retained original receipt rows, and verified the original report remained byte-identical. No new inference or changed metrics/gates. Audit re-parses actual outputs and executes candidate read-only calls against original tree, while primary score uses flat state. Both use the same source split and gold action. 24 rows matched; altered copied decision rejected. No actual tools or external effects, no model-generated preceding trajectories, no permission or official BFCL claims.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Process](dory1.receipt.json)
