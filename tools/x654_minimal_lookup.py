"""Compare exact snapshot lookup and actual durable local publication."""
import json, resource, sqlite3, statistics, sys, tempfile, time
from contextlib import closing
from pathlib import Path
from runtime.verified.adapters import trusted_spdx_lookup as t, spdx_source_fixture as a
from runtime.verified.adapters import generation_effect_fixture as gen, workflow_generation_fixture as wf, split_generation_release_fixture as split
from tools.x652_independent_anchor import PINS, rows, sha, change, canon, independent
from tools.x642_split_release import BASE, observe


def clock():
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.perf_counter(), time.process_time() + child.ru_utime + child.ru_stime


def measured(f):
    start = clock()
    result = f()
    return result, [x-y for x,y in zip(clock(), start)]


def durable(folder, raw, version, q, identity, answer, evaluator, gate):
    s,l,p = (folder/n for n in ("s.db","l.db","p.db"))
    def setup():
        req = a.request(identity)
        k = wf.provision(p,evaluator,BASE,req,2,True,True)
        split.provision(l,p,k)
        a.provision(s,l,k,raw,identity)
        assert wf.admit(p,k,evaluator,BASE,req,2)=="admitted"
        assert gen.advance(p,k,0,gate)=="dispatch" and gen.endpoint(p,k,1)=="committed"
        return k,observe(p,k,1)
    (k,evidence),setup_time = measured(setup)
    def pub():return t.publish(s,l,p,k,gate,evidence,version,q,answer)
    status, first = measured(pub)
    assert status=="first"
    status, repeat = measured(lambda:[pub() for _ in range(3)])
    assert status==["replay"]*3
    with closing(gen.connect(l)) as db:
        assert db.execute("SELECT intent,source_digest FROM claim_source_receipt").fetchall()==[(identity,PINS[version][3])]
        assert db.execute("SELECT count(*) FROM published").fetchone()==(1,)
    other=next(x for x in sorted(rows(raw,version)) if x!=q)
    a.replace(s,change(raw,other))
    assert pub()=="hold_source"
    a.replace(s,raw)
    with closing(gen.connect(p)) as db:db.execute("UPDATE authority SET read_ok=0")
    assert pub()=="hold"
    try:t.publish(s,l,p,k,gate,evidence,version,q,answer,pin=sha(raw))
    except TypeError:pass
    else:raise AssertionError("caller pin accepted")
    return setup_time,first,repeat


def main(evaluator,gate,root):
    groups=[]
    for v,(_,_,size,digest,n) in PINS.items():
        raw=(Path(root)/(v+".json")).read_bytes()
        catalog=rows(raw,v)
        assert len(raw)==size and sha(raw)==digest and len(catalog)==n
        for q in sorted(catalog)[:2]:
            groups.append((raw,v,q))
    controls=[]
    for raw,v,q in groups:
        other=next(x for x in sorted(rows(raw,v)) if x!=q)
        cases=[(raw,v,q,True),(change(raw,q),v,q,True),(change(raw,other),v,q,True),
               (canon(json.loads(raw)),v,q,True),(raw,"unknown",q,True),
               (raw,v,"unknown",True),(raw,v,q,False)]
        for i,(r,version,identifier,grant) in enumerate(cases):
            out=t.lookup(r,version,identifier,read_allowed=grant)
            assert (out is not None)==(i==0)
            if out:
                with closing(sqlite3.connect(":memory:")) as db:assert out[1]==independent(db,raw,q)
            controls.append([v,q,i,out is not None])
        try:t.lookup(raw,v,q,read_allowed=True,pin=sha(raw))
        except TypeError:pass
        else:raise AssertionError("caller pin accepted")
    measurements=[]
    with tempfile.TemporaryDirectory() as d:
        for round_id in range(3):
            for raw,v,q in (groups[::-1] if round_id==1 else groups):
                def direct():return t.lookup(raw,v,q,read_allowed=True)
                (identity,answer),cold=measured(direct)
                repeat,warm=measured(lambda:[direct() for _ in range(3)])
                assert repeat==[(identity,answer)]*3
                folder=Path(d)/str(len(measurements));folder.mkdir()
                setup,first,replays=durable(folder,raw,v,q,identity,answer,evaluator,gate)
                measurements.append(dict(round=round_id,version=v,query=q,direct_cold=cold,direct_repeat=warm,durable_setup=setup,durable_first=first,durable_repeat=replays))
    summary=[]
    for round_id in range(3):
        rs=[r for r in measurements if r["round"]==round_id]
        cold=statistics.median(r["direct_cold"][1]/(r["durable_setup"][1]+r["durable_first"][1]) for r in rs)
        warm=statistics.median(r["direct_repeat"][1]/r["durable_repeat"][1] for r in rs)
        summary.append([round_id,cold,warm])
    print(json.dumps(dict(backend="actual_compiled_rust_comparator",cases=len(controls),controls=controls,measurements=measurements,ratios=summary,adoption=all(max(r[1:])<=.9 for r in summary)),sort_keys=True),flush=True)
if __name__=="__main__":main(*sys.argv[1:])
