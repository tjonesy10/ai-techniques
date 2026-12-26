# X301: actual Dory specialist routing — adoption gate failed

Recovered the pinned Dory2.0-4B Q4 CPU model (checkpoint and runtime hash verified) in the fresh cloud workspace: download/verification 94.70 s, runtime build 64.21 s, excluded from model timing. The frozen [protocol](../../docs/wsp-text-routing-protocol.md) tested 16 development text requests in two choice orders and two context arms, 64 actual model forwards. Text routing only, no actual specialist execution or authority. The current-only arm relies on an explicitly marked request boundary, not learned retrieval.

| Metric | Full history | Current only |
|---|---:|---:|
| Exact both-order case | 8/16 | 10/16 |
| Wrong agreed route | 1 | 2 |
| HOLD correct in both orders | 0/4 | 1/4 |
| False dispatch on unsupported presentations | 6/8 | 6/8 |
| Same-text lexical baseline, exact | 2/16 | 14/16 |
| Prompt tokens | 4,086 | 3,470 |
| CPU-seconds, summed forwards | 284.85 | 243.46 |
| CPU-seconds per both-order correct | 35.61 | 24.35 |

Full process: 93.20 wall s, 531.95 CPU s, 3,248,780 KiB peak RSS. Two of six adoption gates pass: +2 both-order cases and lower CPU/correct. Current-only loses two prior successes while gaining four, increases wrong agreement, fails HOLD and fails to beat regex routing. This is a narrow authored diagnostic, not an external benchmark; its baseline vocabulary aligns with these tasks, and the result does not establish general lexical superiority. Next test disjoint external text routes and separate an independent typed applicability gate from model proposals; exact operations remain cheaper on X300. No power, training, remote inference, paid compute or autonomous actions.

Independent choice-key and reverse-order audit verified all 64 readouts and all 32 pairs; a copied receipt with an altered expected label was rejected. [Report](report.json), [manifest](manifest.json), [readouts](dory1.tsv), [audit](audit.json).
