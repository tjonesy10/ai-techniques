# X25: transfer under excluded semantic domains

The calibration used 120 known intents per fold, generic OOS validation, and (for the candidate only) validation from a second excluded domain. The target domain was unseen in both training and calibration. See [frozen protocol](../../docs/domain-shift-proving-ground.md), [calibration](../../benchmarks/domain_shift/calibration.json), and [report](report.json).

| Policy | Known accepted coverage | Accuracy among accepted known | Target-domain rejection | Generic OOS rejection |
|---|---:|---:|---:|---:|
| Ungated | 100% | 91.53% | 0% | 0% |
| Standard | 79.09% | 97.79% | 91.31% | 92.53% |
| Proxy gate | 76.06% | 97.91% | 92.02% | 93.31% |

The candidate passes the predeclared pooled floor. The strong standard also meets all quality floors with more known coverage. Proxy calibration changes only two thresholds in ten folds, rejecting 32 additional target examples and 78 generic OOS examples at a loss of 1,089 accepted known routes (1,031 were correct). In kitchen-and-dining the threshold rises from 0.12 to 0.62, target rejection improves from 92.89% to 98.44%, but known coverage falls from 81.39% to 53.72%. Both gates miss the 90% target rejection floor in three domains; worst is meta (80.89%). The pooled criterion conceals weak strata. Prefer the standard cheap baseline unless a workload-specific risk tolerance justifies the marginal trade; investigate broader proxy calibration or an explicit unfamiliar-domain detector, testing new source data rather than repeatedly tuning on this test.

Total 50,500 routed decisions per policy; overlapping folds and repeated generic OOS examples mean the pooled rows are not independent. Inputs are reused public CLINC test rows with new exclusions. The ten model fits totaled 13.27 s; inference across folds 0.56 s (same score matrix shared by policies, not an end-to-end latency comparison). Local compressed model sizes 8.74–9.43 MB per fold, not a simultaneous deployment requirement. Gate decisions archived as base64-encoded consecutive (label index, flags) uint8 pairs, sorted label index defined by pinned taxonomy; flags 1 = standard accepted, 2 = proxy accepted, 3 = both; 0 = neither. Index implicit in protocol order. Independent algorithm recounts every fold and rejects three malformed streams and an altered aggregate. No utterances, weights, or energy measurements are published. No general open-world or authorization claim.
