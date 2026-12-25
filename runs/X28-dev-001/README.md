# X28: when completing a task hides a bad transition

[Protocol](../../docs/telecom-shadow-proving-ground.md), [report](report.json). Nine authored deterministic orderings of a shadow of one externally authored τ²-Bench Telecom roaming task, six policies, all 54 independently replayed. It is not the official simulator and the raw roaming-on proxy is not its actual reward. No devices modified.

| Strategy | Raw final on | Appropriate final state | Invalid agent transitions | Reads / dispatches | Stale / replay / hold |
|---|---:|---:|---:|---:|---:|
| Fresh read + toggle | 9/9 | 8/9 | 2 | 14 / 11 | 0 / 0 / 0 |
| Global revision + toggle | 9/9 | 8/9 | 1 | 16 / 12 | 3 / 0 / 0 |
| Scoped revision + toggle | 9/9 | 8/9 | 1 | 15 / 11 | 2 / 0 / 0 |
| Scoped revision + receipt | 8/9 | 9/9 | 0 | 11 / 13 | 3 / 2 / 1 |
| True atomic setter | 9/9 | 8/9 | 1 | 13 / 10 | 0 / 0 / 0 |
| True atomic setter + receipt | 8/9 | 9/9 | 0 | 9 / 12 | 0 / 2 / 0 |

The fresh-read strategy toggled off a setting the user had just restored, subsequently repaired it, and obtained an apparently successful raw end state. A second case lost the acknowledgement, and the user explicitly switched off after the successful action, superseding the earlier goal. Every no-receipt arm subsequently undid the user's later choice. The raw end-state proxy rewarded that override and penalized the receipt arms, which correctly preserved the new user state. Goal satisfaction now and historical operation completion are distinct.

Scope revision avoids the global revision's unnecessary block on unrelated state. Atomic desired-state setter with receipts is simpler in this experiment and avoids the scoped toggle's one ambiguous hold (first call dropped without commit, then user independently restored setting; the scoped executor refuses the obsolete unknown request). True setter is a hypothetical cooperating capability; the pinned source's internal turn-on helper is **not** an equivalent atomic no-op when already on. Setter+receipt still cannot know an unobserved user cancellation before its **first** execution, nor does an old receipt imply present goal satisfaction. Real user-applied toggles must have the user's cooperation; no arbitrary remote CAS or externally authenticated receipt assumed. No actual thread contention, process crash, official simulator, generalization or measured power claim.

Verified all event states and revision transitions, 54 oracle cases, four deliberately invalid inputs. Future work: actual contended commit and lost reply against an instrumented local executor; compare official simulator trace where feasible without paid inference, then add genuine multi-stage task dependencies.
