"""Actual X646 workload under two small scheduling mechanisms."""
import hashlib
import inspect
import itertools
import json
import resource
import statistics
import sys
import tempfile
import time
from pathlib import Path
from runtime.verified.adapters import bounded_claim_flow as flow
from tools import claim_expression as ce, x645_claim_intent as intent, x646_atomic_source_publication as x646


def cpu():
    parent = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return parent.ru_utime + parent.ru_stime + children.ru_utime + children.ru_stime


def controls():
    edges = flow.EDGES
    A, B, C, D, E, F = flow.ORDER
    cases = {
        'duplicate': edges + (edges[0],),
        'missing': edges[1:],
        'unknown_node': edges[:-1] + ((F, flow.OK, 'unknown'),),
        'cycle': edges[:-1] + ((F, flow.OK, A),),
        'early_terminal': edges[:2] + ((C, flow.OK, None),) + edges[3:],
        'skipped': ((A, flow.OK, C),) + edges[1:],
        'wrong_label': ((A, 'default', B),) + edges[1:],
    }
    rows = []
    for name, mutated in cases.items():
        calls = []
        handlers = {stage: lambda stage=stage: calls.append(stage.value) or flow.OK for stage in flow.ORDER}
        status, trace = flow.graph(handlers, mutated)
        assert (status, trace, calls) == ('hold', [], [])
        rows.append(dict(control=name, status=status, callbacks=calls))
    for runner in (flow.graph, flow.direct):
        calls = []
        handlers = {stage: lambda stage=stage: calls.append(stage.value) or ('unknown' if stage == D else flow.OK) for stage in flow.ORDER}
        status, trace = runner(handlers)
        assert (status, trace, calls) == ('hold', [s.value for s in (A,B,C,D)], [s.value for s in (A,B,C,D)])
        rows.append(dict(control=runner.__name__+'_unexpected_action', status=status, callbacks=calls))
    return rows


def main(evaluator, gate):
    path = Path('data/frontier_points.jsonl')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == intent.PIN
    base = ce.load_points(path)
    assert len(base) == 545
    oracle = json.loads(Path('runs/X646-dev-001/compiled-source.json').read_text())['rows']
    controls_out = controls()
    measurements = []
    expected_trace = [s.value for s in flow.ORDER]
    for repeat, arms in enumerate(((flow.direct, flow.graph), (flow.graph, flow.direct))):
        for runner in arms:
            start_wall = time.monotonic()
            start_cpu = cpu()
            rows, traces = [], []
            with tempfile.TemporaryDirectory() as tmp:
                for i, (model, labels, mode) in enumerate(itertools.product(intent.FAMILIES, list(itertools.combinations(intent.LABELS,2)), x646.MODES)):
                    folder = Path(tmp)/str(i)
                    folder.mkdir()
                    rows.append(x646.scenario(folder, base, model, labels, mode, evaluator, gate, runner, traces))
            elapsed = time.monotonic()-start_wall
            used_cpu = cpu()-start_cpu
            assert json.loads(json.dumps(rows)) == oracle
            assert traces == [expected_trace]*60
            measurements.append(dict(arm=runner.__name__, repeat=repeat, cases=len(rows), rows=rows, traces=traces, wall_s=elapsed, cpu_s=used_cpu))
    start = time.process_time()
    for _ in range(10000):
        assert flow.compile_edges(flow.EDGES) is not None
    validation_cpu = (time.process_time()-start)/10000
    medians = {arm: statistics.median(r['cpu_s'] for r in measurements if r['arm']==arm) for arm in ('direct','graph')}
    savings = 1-medians['graph']/medians['direct']
    code = {f.__name__: len(inspect.getsource(f).encode()) for f in (flow.direct,flow.graph,flow.compile_edges)}
    result = dict(backend='actual_compiled_rust', cases=240, measurements=measurements, controls=controls_out, median_cpu_s=medians, graph_cpu_savings=savings, graph_adopted=savings>=0.10, graph_validation_cpu_s=validation_cpu, routing_source_bytes=code)
    for measurement in result.pop('measurements'):
        print(json.dumps(dict(record='X647_measurement', **measurement), sort_keys=True), flush=True)
    print(json.dumps(dict(record='X647_summary', **result), sort_keys=True), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
