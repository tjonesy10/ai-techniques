"""Frozen synthetic source and goal edits over actual lab query cases, local DB only."""
import argparse,copy,gzip,hashlib,json,pathlib,resource,subprocess,sys,tempfile,time
from research_task_board import ResearchTaskBoard
from claim_expression import load_points
ROOT=pathlib.Path(__file__).resolve().parents[1];RUN=ROOT/'runs/X167-dev-001';SOURCE=ROOT/'runs/X163-dev-001'
def load(p):return json.loads(p.read_text())
def dump(p,o):p.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
def ranked(rows,salt):return sorted(rows,key=lambda q:hashlib.sha256((salt+q['id']).encode()).digest())
def make_plan(points,qs):
    groups={k:[q for q in qs if q['category']==k] for k in ('direct','scoped','ambiguous','unknown')}
    plan=[]
    for kind,pool in [('unchanged',groups['direct']),('alias_add',groups['scoped']),('source_edit',groups['direct']),('goal_edit',groups['direct']),('nonready',groups['ambiguous']+groups['unknown']),('alias_resolve',groups['ambiguous'])]:
        for n,q in enumerate(ranked(pool,kind)[:16]):
            row=dict(id=f'S{len(plan)+1:03}',kind=kind,query_id=q['id'],new_query_id=None,upserts=[],withdrawals=[])
            if kind=='alias_add':
                p=copy.deepcopy(points[q['expected']['point_ids'][0]]);p['id']=f'FP-X167-sim-{n}';p['run_id']=f'RUN-X167-sim-{n}';row['upserts']=[p]
            elif kind=='source_edit':
                p=copy.deepcopy(points[q['expected']['point_ids'][0]]);p['cost_value']=p['cost_value']*1.125+.01;p['quality_value']=p['quality_value']+.25;row['upserts']=[p]
            elif kind=='goal_edit':
                row['new_query_id']=next(x['id'] for x in ranked(groups['direct'],'new'+q['id']) if x['id']!=q['id'])
            elif kind=='alias_resolve':row['withdrawals']=q['expected']['options'][1:]
            plan.append(row)
    assert len(plan)==96
    current_ready=[r for r in plan if r['kind'] in ('unchanged','source_edit','goal_edit','alias_resolve')]
    crash=[dict(scenario=r['id'],crash='before_commit' if n<12 else 'after_commit') for n,r in enumerate(ranked(current_ready,'crash')[:24])]
    dump(RUN/'plan.json',dict(scenarios=plan,crashes=crash))
def build(path,points,q,scenario,lookup):
    b=ResearchTaskBoard(path);b.initialize(points,scenario['id'],q['question']);initial=b.prepare(scenario['id']);b.close()
    b=ResearchTaskBoard(path)
    b.change(scenario['upserts'],scenario['withdrawals'])
    if scenario['new_query_id']:b.revise(scenario['id'],lookup[scenario['new_query_id']]['question'])
    return b,initial
def run(points,qs,plan):
    lookup={q['id']:q for q in qs};scenarios={s['id']:s for s in plan['scenarios']};rows=[];crashes=[];storage=[]
    start=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='x167-') as tmp:
        for scenario in plan['scenarios']:
            path=pathlib.Path(tmp)/f'{scenario["id"]}.sqlite';q=lookup[scenario['query_id']]
            b,initial=build(path,points,q,scenario,lookup)
            first=b.publish(initial['id']);current=b.prepare(scenario['id']);b.close()
            b=ResearchTaskBoard(path);second=b.publish(current['id']);retry=b.publish(current['id'])
            view=b.current(scenario['id']);b.close()
            rows.append(dict(scenario=scenario['id'],initial=initial,first=first,current=current,second=second,retry=retry,view=view,baseline_release=initial['output']['status']=='READY'))
            storage.append(path.stat().st_size)
        for c in plan['crashes']:
            scenario=scenarios[c['scenario']];q=lookup[scenario['query_id']];path=pathlib.Path(tmp)/f'crash-{scenario["id"]}.sqlite'
            b,initial=build(path,points,q,scenario,lookup);current=b.prepare(scenario['id']);b.close()
            proc=subprocess.run([sys.executable,__file__,'--child',str(path),current['id'],c['crash']],check=False)
            b=ResearchTaskBoard(path)
            before=b.db.execute('SELECT COUNT(*) FROM publication').fetchone()[0]
            retry=b.publish(current['id']);again=b.publish(current['id']);view=b.current(scenario['id'])
            after=b.db.execute('SELECT COUNT(*) FROM publication').fetchone()[0];b.close()
            crashes.append(dict(scenario=scenario['id'],crash=c['crash'],exitcode=proc.returncode,before=before,retry=retry,again=again,after=after,view=view,prepared=current))
    return dict(scenarios=rows,crashes=crashes),dict(wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scenario_db_bytes_min=min(storage),scenario_db_bytes_max=max(storage))
def main():
    p=argparse.ArgumentParser();p.add_argument('--make-plan',action='store_true');p.add_argument('--repeat',action='store_true');p.add_argument('--child',nargs=3);a=p.parse_args()
    if a.child:
        path,id,crash=a.child;b=ResearchTaskBoard(path);b.publish(id,crash);raise RuntimeError('crash hook not exercised')
    points=load_points(SOURCE/'source.jsonl');qs=load(SOURCE/'plan.json')
    if a.make_plan:make_plan(points,qs);return
    result,meta=run(points,qs,load(RUN/'plan.json'))
    (RUN/('repeat.json.gz' if a.repeat else 'receipts.json.gz')).write_bytes(gzip.compress(json.dumps(result,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    dump(RUN/('repeat-timing.json' if a.repeat else 'timing.json'),meta)
if __name__=='__main__':main()
