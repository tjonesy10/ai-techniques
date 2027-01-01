# X630 — frozen assessment grades

[Protocol](../../docs/order-log-assessment-grade.md), evaluator and four regressions frozen at `e976f0078ddb01f71cc59fabfe84b024469263ee` before source load. [Receipt](receipt.json). All six gates passed; all four prediction digests exactly matched X629, and both label and score traversals agreed. All 28 deliberate mutations rejected before scoring. Same-source separate evaluator, not independently sourced labels.

| Arm | Correct / 10,735 | Accuracy | NLL | Brier | High-confidence errors / predictions | Fully correct cases / 1,999 |
|---|---:|---:|---:|---:|---:|---:|
| majority | 1,999 | 18.62% | 1.85943 | 0.83973 | 0 / 0 | 0 |
| suffix1 | 8,278 | 77.11% | 0.49775 | 0.30124 | 288 / 5,477 | 398 |
| suffix2 | 8,566 | 79.80% | 0.35898 | 0.24203 | 144 / 5,621 | 398 |
| suffix3 | 8,566 | 79.80% | 0.35990 | 0.24207 | 144 / 5,621 | 398 |

Suffix2 and suffix3 both predict 8,566 correctly, identical argmax correctness on every opportunity (zero paired wins/losses); suffix1 loses 288 and majority loses 6,567 relative to suffix3, neither has a paired win. Suffix2's 19 table keys versus 32 are sufficient for this fixed outcome; marginal NLL advantage only, no post-assessment selection or general claim. 144/5,621 high-confidence predictions were wrong (2.56%); 398/1,999 (19.91%) cases were completely correct despite 79.80% step accuracy. These are forecast errors, not action outcomes or safety guarantees. Strong reason to require independent completion accounting rather than treat locally plausible forecasts as a reliable workflow.

Five rotated repeats: arm prediction-only median CPU 0.0680–0.0682 s including observed-prefix iteration, excluding hash; times too close to establish a speed winner. Full replay, load, fit, successive checks and grading: 12.184 CPU s, 51.448 wall s, 84,736 KiB peak RSS, fit 0.406 CPU s. No raw data/predictions published. Four synthetic regressions, seven repository checks and diff check. No live order, causal, terminal or operational claim. Assessment closed to tuning, CSV/BPI reserve untouched.

Next: source-checked synthetic durable task ledger, inspired by the 12:00 long-horizon paper: compare memory-only completion forecasts vs exact outstanding obligations under omissions, duplicates, stale/wrong/unexpected receipts and restart; measure end-to-end correctness and CPU, no use of the assessed cohort.
