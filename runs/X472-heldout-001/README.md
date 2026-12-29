# X472 — actual Dory loop depth on fresh MALLS text

**Reference update (2026-12-29):** [X474](../X474-reference-001/README.md) audited coverage by expert-corrected FOLIO/MALLS sources. Original scores below measure agreement with pinned anonymous shape labels, not semantic fidelity; coverage and corrected subset results are reported separately.

**Three of six gates; no adoption.** Additional loops did not fix the text-to-weight-program proposal bottleneck on this small stratified slice. This is not a broad benchmark of Dory.

[Frozen protocol](../../docs/wsp-pretrained-malls-protocol.md); [reviewed Dory runtime](../../docs/dory-runtime-review.md). Freeze commit in `freeze`. 12 distinct held-out MALLS v0.1 rows (four single/zero-variable, four multi, four unsupported), no normalized overlap with full training or X469's 400 test rows. No source sentences, full FOL, trained coefficients or source-containing prompts redistributed. Source and prompt hashes, anonymous shapes and trace digests are published. Model pretraining overlap remains unknown.

| Proposal method | Supported exact / 8 | Multi exact / 4 | Unsupported held / 4 | Wrong executable | Invalid |
|---|---:|---:|---:|---:|---:|
| Flat SGD | 2 | 0 | 4 | 1 | 0 |
| Factored SGD greedy | 2 | 0 | 4 | 1 | 0 |
| Dory 1 loop | 0 | 0 | 2 | 8 | 2 |
| Dory 2 loops | 0 | 0 | 0 | 8 | 2 |

Invalid outputs held conservatively, but structural validity did not establish semantic truth. 22 candidate tensor traces and eight gold traces independently checked against indexed joins; two deliberately corrupted receipts rejected. All 12 raw generations and stop metadata matched for each deterministic repeat. Four model processes, 48 actual generations; all four exited zero. First-loop primary/repeat CPU 1070.477/1217.368 s, elapsed 185.776/208.809 s, peak RSS 3,397,816/3,397,696 KiB. Two-loop primary/repeat CPU 1423.370/1586.339 s, elapsed 244.032/271.896 s, peak RSS 3,446,572/3,445,944 KiB. Additional depth increased primary CPU 33%, with no supported successes. CPU per accepted supported output undefined for both Dory depths. The lexical fit plus data load and prediction took 64.466 CPU s total, 274,120 KiB peak RSS. Flat/factor weights 17,409,088/9,216,576 bytes; their prediction CPU 0.01318/0.01696 s excluding shared feature encoding. Both lexical systems also fail all multivariable rows. Model setup includes a 135-second library build and separate 2.76 GB checkpoint transfer, reviewed in runtime note, not counted as inference. No power data.

Gates: distinct frozen source cohort/attempts, independent checked source and traces/corruptions, and deterministic repeat passed. Depth-improvement/absolute supported target, multi/unsupported target, and no-wrong executable gate failed. Next use real text evidence and explicit independent meaning/identity binding (or constrained clarifications), rather than tuning loops or enlarging beam on scored data. Continue numerical strict-state repair from X471 independently.

Reproduce only with the reviewed pinned runtime, source data and resources. The child process measurement wrapper used during execution is now retained; it does not change prompts, model or output sampler.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# Paths for pinned model, probe and clean env as in runtime review.
python tools/x472_pretrained_malls.py prep /tmp/malls-data /tmp/x472-results /tmp/dory-isolated/x472
for loop in 1 2; do
  for suffix in '' '-repeat'; do
    python tools/x472_run_probe.py "$loop" /tmp/dory-isolated/x472/inputs.tsv "/tmp/dory-isolated/x472/loop$loop$suffix.tsv" 360
  done
done
python tools/x472_pretrained_malls.py score /tmp/x472-results /tmp/dory-isolated/x472
python tools/x472_pretrained_malls.py audit /tmp/malls-data /tmp/x472-results
```

[Scores](score.json) · [Independent audit](audit.json) · [Receipts](receipts.json.gz).
