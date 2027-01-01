# X631 — source-bound obligation accounting

[Protocol](../../docs/obligation-ledger-proving-ground.md), implementation and four tests frozen at `9e0f364bcec28887f2df84761a23aca376657c61`. [Receipt](receipt.json). Six gates passed, 72 distinct synthetic cases, 4,704 events; 4,776 queries. Exact full replay and indexed arm matched every oracle classification and missing set; 72/72 midpoint reconstructions and six corruption controls. Synthetic same-source alternate algorithm, not independent human labels.

| Arm | False completion | False hold | Terminal false completion | Event visits |
|---|---:|---:|---:|---:|
| count | 540 | 0 | 36 | 4,704 |
| identity | 192 | 0 | 24 | 4,704 |
| scan | 0 | 0 | 0 | 321,216 |
| indexed | 0 | 0 | 0 | 4,704 |

Oracle classifications: 3,528 accepted, 336 duplicate, 168 each wrong/revision/stale/future/unexpected. Count-only and identity-only baselines are intentionally incomplete abstractions, not measured language agents. They falsely settle 36 and 24 incomplete final workflows respectively. Both exact methods zero incorrect holds/releases on synthetic queries. Trusted manifest and revisions are fixture assumptions, not permission or source authentication. No real effects.

Indexed event visits 4,704 versus 321,216 exact replay (98.54% fewer). Five categories of invalid receipts and missing obligations are separately observable; revision reopens an accepted obligation. Three timing repeats, median at 32: scan 7.586 ms vs indexed 1.054 ms; at 128: 84.704 vs 22.212 ms. Numeric speed gate passed, but sub-timer-resolution samples returned zero at small sizes and 32; do not claim a reliable small-size speed advantage without batched replication. Count/index visits exclude query missing-set scans, so not full operation counts. Total CPU 0.523 s, wall 0.524 s, peak RSS 22,400 KiB. No disk durability, long-horizon agent, neural model, open-world or action authorization claim. Four targeted tests and seven repository checks passed.

Next X632: durable append-only event identity and transactional indexed state/snapshot in SQLite, actual child-process exits surrounding commit plus conflicting same-ID delivery. Exact replay as oracle; distinguish accepted row from acknowledgement and never redispatch a simulated effect. Count all I/O, recovery and query costs; fresh fixtures, no X630 data.
