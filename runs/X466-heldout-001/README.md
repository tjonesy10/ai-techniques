# X466: Factored relational recurrence

[Protocol](../../docs/wsp-factored-binding-protocol.md), [implementation](../../runtime/wsp_factored.py) and [independent SQL evaluator](../../tools/audit_x466_wsp_factored.py). Frozen before held-out execution.

**All six gates passed** on 32 generated cases (eight at each domain size), including 197 synchronous recurrence rounds and 64 separately recomputed fact/rule interventions. Every numerical state matched grounded sparse float32 recurrence; direct Python joins agreed on the 16 small cases; independent SQLite joins matched every prefix on all cases and interventions. Removing a fact or the recursive rule altered 15,181 final cells in total. Both deliberately corrupted receipts were rejected. Exact receipt repeat.

| Entities | Factored descriptor bytes | Grounded sparse bytes | Shared Boolean state bytes | Factored compile + run CPU s | Ground + compile + run CPU s |
|---:|---:|---:|---:|---:|---:|
| 4 | 1,964 | 24,704 | 928 | .00776 | .01654 |
| 8 | 1,958 | 170,240 | 3,392 | .00669 | .05519 |
| 16 | 1,968 | 1,266,176 | 12,928 | .00899 | .49007 |
| 32 | 1,983 | 9,774,080 | 50,432 | .01800 | 3.79150 |

At n=32, including identical state bytes, the factored representation is 0.534% of the grounded sparse representation (99.47% smaller). This comparison counts JSON routing descriptor bytes and actual NumPy sparse arrays, not Python object overhead or a disk checkpoint. The factor path run was 7.22x faster than the grounded sparse run at n=32; ground-inclusive construction plus run was approximately 211x faster. At small n=4/8, sparse forward alone was faster. Independent SQL audit time includes original and both intervention histories plus checking digests, so it cannot be used as a matched single-inference speed ratio. For n=4/8 direct Python joins took .00779/.07227 CPU s. Whole primary execution 4.591 CPU s, RSS 106,372 KiB; audit 1.142 CPU s; repeat executed independently. No energy inferred.

The improvement is **avoiding Cartesian expansion**, not a learned neural intelligence gain. The tensor program uses implicit Boolean coefficients and explicit connectivity/axis labels; it is not a Transformer weight checkpoint, GPU kernel or learned variable-binding model. It tests a fixed authored set of multi-variable rule templates with renamed predicates, not learning from language. The next useful step is a learned proposal/readout for binding that can fail independently of the exact executor, and a fair comparison with an optimized ordinary join engine on unseen schemas and language.

Reproduce from repo root:
```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest discover -s tests -p test_wsp_factored.py
python3 tools/x466_wsp_factored.py /tmp/x466
python3 tools/audit_x466_wsp_factored.py /tmp/x466
python3 tools/x466_wsp_factored.py /tmp/x466-repeat
cmp /tmp/x466/receipts.json.gz /tmp/x466-repeat/receipts.json.gz
```
