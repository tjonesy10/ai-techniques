# X72 development harness

Run from repository root; offset is 0 or 120. Freeze before source retrieval.

```sh
PYTHONPATH=. python3 -m unittest discover -s benchmarks/arc_edits -p 'test*.py'
for i in 0 120; do
  PYTHONPATH=. python3 benchmarks/arc_edits/prepare.py /tmp/x72-data-$i $i
  PYTHONPATH=. python3 benchmarks/arc_edits/evaluate.py /tmp/x72-data-$i/inputs.json > /tmp/x72-output-$i.json
  PYTHONPATH=. python3 benchmarks/arc_edits/verify.py /tmp/x72-output-$i.json /tmp/x72-data-$i/inputs.json /tmp/x72-data-$i/labels.json
done
```

The two slices are training diagnostics, not external scores. See ../../docs/arc-local-edit-proving-ground.md.
