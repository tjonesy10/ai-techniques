# X375: Actual atomic Git-ref release and receipt audit

Frozen implementation: 81b603d212dfe9effdb79ac0e5d33bf3fd549e84. Two independent salted campaigns; 24 disposable repos each. No candidate execution, no external push.

| Outcome | Alpha | Beta |
|---|---:|---:|
| Verified decision rows | 336 | 336 |
| Valid changes retained | 48 | 48 |
| Invalid candidates rejected | 144 | 144 |
| Stale competitor rejected | 24 | 24 |
| Pre/post transaction worker exits, each | 48 | 48 |
| Retry recognized accepted receipt | 48 | 48 |
| Receipt conflicts (incl. dedicated controls) | 26 | 26 |
| Blind invalid effects | 144 | 144 |
| Blind lost first accepted history | 24 | 24 |
| Corrupted report rejected | yes | yes |

Both independent audits checked actual Git object parents, tree contents/modes and final refs, compared 672 reported timeline rows to an independently constructed state sequence, checked blind loss and rejected a corrupted report. This does not establish crash durability inside Git's own atomic transaction, distributed publication authority, or arbitrary code correctness. 0 invalid/stale releases in this bounded synthetic fixture. Campaign CPU 19.75/19.47 s and audit CPU 2.88/2.66 s; timed local process trees, max child RSS ~14 MiB, not full simultaneous process-tree memory. Raw reports are reproducible synthetic traces; hashes retained here. No model, paid compute or power measurement.

Reproduce from a fresh /tmp/x375- directory:
```sh
python -m tools.x375_git_release_gate --campaign alpha --output /tmp/x375-alpha-repro.json --repos /tmp/x375-alpha-repro
python -m tools.x375_git_release_audit --input /tmp/x375-alpha-repro.json --repos /tmp/x375-alpha-repro --output /tmp/x375-alpha-repro-audit.json
```
Repeat with beta and separate paths. The audit does not import the gate. It rejects one deliberately corrupted report row.
