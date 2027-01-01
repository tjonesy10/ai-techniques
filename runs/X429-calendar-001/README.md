# X429 — actual calendar-week evidence-monitor assignment (in progress)

[Preregistered protocol](../../docs/persistent-worker-calendar-week.md), frozen implementation and protocol on main `558619b1b2b0e18c04c870315bebef215ff935fb`. An actual typed operational task; no model comparison, no simulated days.

| UTC date | Observation | Independent result |
|---|---|---|
| 2026-12-28 | [Day 0](2026-12-28.json), 07:32:39 UTC | 428 experiments, 413 completed runs, 162 explicitly independent-outcome-check runs, no dangling/undeclared run links or missing preregistration IDs. Full and incremental exact; three corruption controls rejected. |
| 2026-12-29 | [Day 1](2026-12-29.json), 07:35:23 UTC | 471 experiments, 456 completed runs, 205 explicitly independent-outcome-check runs, 43 additions, no changed/removed rows or link/preregistration gaps. Exact full/incremental/repeat; three corruptions rejected. |
| 2026-12-30 | Missed | No accepted receipt existed when checked at 12:04 UTC, outside the frozen 07:30–11:30 UTC window. Do not backfill. The 8/8 primary gate can no longer pass. |
| 2026-12-31 | [Day 3](2026-12-31.json), 07:30:54 UTC | 571 experiments, 553 completed runs, 302 explicitly independent-outcome-check runs; 100 additions since Dec 29, no changed/removed rows or link/preregistration gaps. Full/incremental/repeat exact; three corruption controls rejected. |
| 2027-01-01 | [Day 4](2027-01-01.json), 07:30:07 UTC | 618 experiments, 600 completed runs, 331 explicitly independent-outcome-check runs; 47 additions, no changed/removed rows or link/preregistration gaps. Full/incremental/repeat exact; three corruption controls rejected. |
| Jan 2–Jan 3 | Pending | One daily receipt each, never backfill. |
| Jan 4 | Pending | Closing capture >=168 hours after first. |

Both arms computed 428 rows on day 0; fresh-process CPU 0.243/0.202 seconds (full/incremental), approximately 29 MiB peak RSS. These cold singleton measurements are not evidence of a sustained efficiency gain. Same-day duplicate invocation rejected, unchanged receipt. No measured power or paid resources. Changes after preregistration remain excluded only for X429 itself; every other experiment is monitored. The typed report does not assert that claims are true or that legacy verification prose is false.

## Continue the live assignment

On each actual date in the window, clone/fetch main into a clean working tree and run:

```sh
python3 tools/x429_calendar_day.py
```

It compares exact source bytes to current upstream main, uses only the previous committed receipt, independently audits each new report, and refuses same-date replacement. Commit the new receipt and update this table; report actual missing dates and failures. Do not run it on every 30-minute wake if today already has an accepted receipt. Use later wakes for W2/other useful work. After the Jan 4 closing observation, compute the complete elapsed-time, quality and efficiency gates, append the completed run and update experiment status. No claim of seven elapsed days before the closing receipt. Source commit and file hashes allow independent replay, but reconstructed historical snapshots do not count as live observations.

Day 0 repository checks: 378/378 unit tests passed, corpus 3,660 records valid, 51 pinned resources valid, preregistration and generated findings/frontier/site/link/diff checks passed. The receipt SHA256 is `898b56ac83321da3eb5c86c0c782310f2310acb6b67607ce1fa48ad7bf2e98b1`. The reported CPU is per isolated projection process including startup and output write; audit and Git acquisition costs are shared and not included in the arm CPU ratio. The receipt acquisition/completion timestamps cover overall orchestration wall time. The previous accepted checkpoint and Git history remain trusted; this is not a proof against a malicious repository rewrite.

Day 1: recomputed 43/471 (9.13%) versus 471/471 full; isolated process CPU 0.327021 vs 0.316660 seconds (repeat 0.236026), peak RSS 31,100 vs 31,456 KiB. Three corruptions rejected, exact repeat; timing noise dominates and no efficiency conclusion before the closing receipt. Source commit eef786add9e0d0d0ce90789abff69e095da3c9c6. Receipt SHA256 `4b9dbe7cf1882093cecdfc439c2a2caa2003852047caba650ab628fa134afdde`.

Day 3: recomputed 100/571 (17.51%) compared with 571/571 full. Isolated CPU 0.253529 vs 0.244242 seconds (repeat 0.191350); peak RSS 35,612 vs 35,100 KiB. Exact repeat, three corruptions rejected. The first invocation at 07:29:54 UTC was rejected as outside the frozen window; the live capture at 07:30:54 UTC succeeded. Dec 30 remains missing; the comparison spans two calendar dates and is not a one-day change count. Source commit 9fa26e288b7796de5666c2f08e7f5cecc53c3faa. Receipt SHA256 `b9d252c7c0f98cf95d70ba328a1a220aa7a498965915a12aef56c9f14eb16e35`.

Day 3 checks: all seven ledger/build/link checks and diff check passed; target X429 worker test passed (1/1). The previous source commit had 701 full-suite tests (one skip); daily receipt and narrative only, full suite not rerun for this documentation-only commit.

Day 4: recomputed 47/618 (7.61%) versus 618/618 full; isolated CPU 0.304540 vs 0.463030 seconds (repeat 0.358500), peak RSS 37,856 vs 37,732 KiB. Exact repeat, three corruptions rejected. Early invocation 07:29:40 UTC was refused; actual capture 07:30:07 UTC. Source commit 4266abdc135551eb3250b6e7b90f9aaaecbf002f. Receipt SHA256 `85107eea3ef0d2190bf4f4029a2b8ebaf4afd8aac447c609efcbd6ada1e0102d`. Dec 30 remains missing; no cumulative success or efficiency claim.

Day 4 checks: all seven ledger/build/link checks and diff check passed (5012 records, 65 pinned resources); X429 worker regression 1/1 passed. Full suite not rerun for daily receipt/narrative only.
