"""Reference snapshot reconstruction without SQL, journal generation, or candidate aggregation."""
import copy
import hashlib
import json
import statistics
import sys
import time
from pathlib import Path
from tools.x511_journal import SEEDS,GROUPS,fixture,accept

def signature(rows):
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()

def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def reference(seed):
    original,report_rows,stages=fixture(seed)
    state={r[0]:list(r) for r in original}
    reports={i:[g,r] for i,g,r in report_rows}
    sequence=0
    for stage,ops in enumerate(stages):
        previous={i:tuple(row) for i,row in state.items()}
        for kind,i,*args in ops:
            if kind=='selector':
                reports[i]=[args[0],reports[i][1]+1]
            elif kind=='insert':
                state[i]=[i,*args,1,1]
            elif kind=='delete':
                del state[i]
            else:
                row=state[i]
                if kind=='amount':
                    row[2]+=args[0]
                elif kind=='move':
                    row[1]=args[0]
                elif kind=='access':
                    row[4]=args[0]
                row[3]+=1
        changed={i for i in previous.keys()|state.keys() if previous.get(i)!=tuple(state.get(i,()))}
        # Actual changed IDs, not the trigger or a list of predicted dirty groups.
        # Fixture contains no repeated edits to the same source row in a stage.
        events=[]
        for kind,i,*_ in ops:
            if kind=='selector':
                continue
            assert i in changed
            changed.remove(i)
            sequence+=1
            events.append([sequence,i,previous[i][1] if i in previous else None,state[i][1] if i in state else None])
        assert not changed
        group_rows=[[] for _ in range(GROUPS)]
        for row in sorted(state.values()):
            group_rows[row[1]].append(row)
        aggregates=[]
        for rows in group_rows:
            numbers=[r[2] for r in rows]
            value=[len(numbers),sum(numbers),statistics.median_low(numbers)] if numbers and all(r[4]==1 for r in rows) else None
            aggregates.append([signature(rows),value])
        expected=[[seed,stage,i,g,rev,*aggregates[g]] for i,(g,rev) in sorted(reports.items())]
        yield expected,events,aggregates

def audit(folder,repeat):
    t=time.process_time()
    folder,repeat=Path(folder),Path(repeat)
    arms={name:lines(folder/f'{name}.jsonl') for name in ('direct','journal')}
    batches=lines(folder/'journal-batches.jsonl')
    n=0; exact=dict.fromkeys(arms,0); wrong_release=dict.fromkeys(arms,0); wrong_hold=dict.fromkeys(arms,0)
    coverage=0; expected_controls=0; rejected=0; unsafe_revoked=0
    j=0
    for seed in SEEDS:
        cursor=0
        prior=None
        for stage,(expected,events,aggregates) in enumerate(reference(seed)):
            package,tag=batches[j];j+=1
            wanted=[seed,stage,cursor,cursor+len(events),events]
            assert package==wanted and tag==signature(wanted),(seed,stage)
            coverage+=1
            variants=[]
            if events:
                v=copy.deepcopy(package);v[-1]=v[-1][1:];variants.append(v)
                v=copy.deepcopy(package);v[-1]=v[-1][:-1];variants.append(v)
                v=copy.deepcopy(package);v[-1][0][3]=(v[-1][0][3] or 0)+1;variants.append(v)
                v=copy.deepcopy(package);v[-1][0][1]+=100000;variants.append(v)
                if len(events)>1:
                    v=copy.deepcopy(package);v[-1].reverse();variants.append(v)
            v=copy.deepcopy(package);v[1]-=1;variants.append(v)
            v=copy.deepcopy(package);v[3]+=1;variants.append(v)
            for v in variants:
                expected_controls+=1
                try:
                    accept(v,tag,cursor,seed,stage)
                except ValueError:
                    rejected+=1
            expected_controls+=1
            try:
                accept(package,'0'*64,cursor,seed,stage)
            except ValueError:
                rejected+=1
            cursor+=len(events)
            for row in expected:
                if stage==3:
                    # Explicit stale-release counterfactual: drop the revocation event,
                    # retain the prior group aggregate, and emit with the current selector.
                    stale=[*row[:5],*prior[row[3]]]
                    unsafe_revoked+=stale!=row and row[-1] is None and stale[-1] is not None
                for arm,actual in arms.items():
                    got=actual[n]
                    exact[arm]+=got==row
                    wrong_release[arm]+=got!=row and got[-1] is not None
                    wrong_hold[arm]+=got[-1] is None and row[-1] is not None
                n+=1
            prior=aggregates
    assert all(len(rows)==n for rows in arms.values()) and j==len(batches)
    repeats={p.name:p.read_bytes()==(repeat/p.name).read_bytes() for p in (folder/'direct.jsonl',folder/'journal.jsonl',folder/'journal-batches.jsonl')}
    timings=json.loads((folder/'timing.json').read_text())
    passed=[all(v==n for v in exact.values()) and n==18432,
        wrong_release['journal']==wrong_hold['journal']==0,
        timings['journal']['source_rows']<=.7*timings['direct']['source_rows'],
        timings['journal']['cpu_seconds']<=.8*timings['direct']['cpu_seconds'],
        coverage==288 and rejected==expected_controls and unsafe_revoked>0,
        all(repeats.values())]
    return dict(n=n,exact=exact,wrong_release=wrong_release,wrong_hold=wrong_hold,
        batch_coverage=coverage,controls_rejected=rejected,expected_controls=expected_controls,
        unsafe_ignored_revocation_releases=unsafe_revoked,repeats=repeats,gates=passed,audit_cpu=time.process_time()-t)

if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
