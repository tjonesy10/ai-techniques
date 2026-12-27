# X381: Defeasible executable experience

**Overall preregistered gate failed on one seed.** [Protocol](../../docs/experiential-veto-protocol.md), [fixture](../../benchmarks/memap/x381-v1.json), [preregistration](preregistration.json), [independent audit](audit.json).

| Arm (two-check budget unless stated) | Accepted / 560 | Read-only checks | False vetoed feasible candidates |
|---|---:|---:|---:|
| No memory | 397 | 882 | 0 |
| Scoped ranking, no veto | 454 | 718 | 0 |
| Page any-negative veto | 142 | 377 | 640 |
| Exact scope any-negative veto | 221 | 397 | 480 |
| Defeasible latest verified current revision | 456 | 606 | 0 |
| Check all (four checks per task) | 480 | 2,240 | 0 |

The defeasible controller saved 112 checks (15.6%) versus the matching ranking-only baseline, two additional acceptances, and did not veto a known feasible authorized candidate. All arms had zero invalid releases because feasibility and authority were exact independent gates, **not because learned memory is a safety boundary**. The reference gap was 15/280 (5.36 pp) in seed 38101, compared to 9/280 in seed 38102; the frozen gate was at most 5 pp on each seed. Cold cases remained 62/80 even with memory; all 80 are feasible, while 80 blocked cases had no feasible action. Cold failures dominate the gap. The independent declarative interpreter reconstructed all 3,360 decisions (five arms plus reference), including the ranked list, veto set, trace, and outcome, and rejected a corrupted release.

The fixture supplies correct latest verified receipts for observed actions; thus zero false veto is conditional on the scope/revision/provenance labels and verified outcomes being correct, not independent evidence of a reader's capability. The deliberately naive page/exact any-negative baselines are negative controls and are not complete MemAP implementations. Next test inject mislabeled verified receipts, aliasing and hidden within-revision state changes, then test bounded revalidation and an independently verified cold-start selection policy rather than assuming freshness. Score CPU was 0.058s for all arms together; independent audit 0.099s, process RSS 12.5/17.9 MiB respectively. The scoring time does not rank individual arms or include fixture creation and output serialization. No power measurement or model inference.

Raw report: `base64 -d report.json.gz.b64 | gzip -d > /tmp/x381-report.json`.
