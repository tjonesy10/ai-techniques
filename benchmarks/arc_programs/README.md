# X70 execution handoff

Source pinned in manifest.json. Candidate implementation frozen at f584efd43776f3ff27ddf131311c8aa323716880, protocol 6595dcc3cc663c320a549c4fc4b4cd5b2660cf57. Prepared but **not executed** as of this checkpoint. Once CPU environment is available, run from repository root:

```sh
PYTHONPATH=. python3 -m unittest discover -s benchmarks/arc_programs -p 'test*.py'
PYTHONPATH=. python3 benchmarks/arc_programs/prepare.py /tmp/x70-data
PYTHONPATH=. python3 benchmarks/arc_programs/evaluate.py /tmp/x70-data/inputs.json > /tmp/x70-output.json
PYTHONPATH=. python3 benchmarks/arc_programs/verify.py /tmp/x70-output.json /tmp/x70-data/inputs.json /tmp/x70-data/labels.json > /tmp/x70-audit.json
python3 tools/validate_corpus.py
```

Keep test outputs separated from generation; do not adjust DSL or policy after viewing this slice. On completion archive generated receipts, source hashes, metrics, negative controls, actual timings, and update existing X70 record (not a new experiment). No raw source task grids committed. If prep or evaluator fails, record failure and fix only implementation bugs, with dated commit; do not tune to outputs.
