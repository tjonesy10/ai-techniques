# X71 development harness

See ../../docs/arc-object-induction-proving-ground.md. From repository root:

```sh
PYTHONPATH=. python3 -m unittest discover -s benchmarks/arc_objects -p 'test*.py'
PYTHONPATH=. python3 benchmarks/arc_objects/prepare.py /tmp/x71-data
PYTHONPATH=. python3 benchmarks/arc_objects/evaluate.py /tmp/x71-data/inputs.json > /tmp/x71-output.json
PYTHONPATH=. python3 benchmarks/arc_objects/verify.py /tmp/x71-output.json /tmp/x71-data/inputs.json /tmp/x71-data/labels.json
```

Candidate output contains predicted grids and copy baseline; archive only generated receipt properties with copy reconstructed from pinned inputs. Training-split diagnostic, never report as held-out.
