"""X377 structural evidence packet closure; no claims about truth."""
import argparse, collections, hashlib, json, pathlib, random, resource, time
def read(root,kind): return [json.loads(x) for x in (root/'data'/f'{kind}.jsonl').read_text().splitlines() if x.strip()]
def fixture(root):
    d={k:read(root,k) for k in ('papers','techniques','results','experiments','runs','frontier_points')}
    # Only completed runs qualify as available atoms.
    atoms={'A:'+r['id'] for kind,rs in d.items() for r in rs if kind!='runs' or r['status']=='completed'}
    routes=collections.defaultdict(list)
    def put(node,*inputs): routes[node].append(list(inputs))
    def atom(x):return 'A:'+x
    for r in d['results']:
        if r.get('paper_id') and r.get('technique_id'):
            rid='D:'+r['id']
            put(rid,atom(r['id']),atom(r['paper_id']),atom(r['technique_id']))
            put('D:paper:'+r['paper_id'],rid)
    for e in d['experiments']:
        if e['id']=='X377':continue
        for rid in e.get('run_ids',[]):
            put('D:experiment:'+e['id'],atom(e['id']),atom(rid))
        for q in e['question_ids']:
            put('D:topic:'+q,'D:experiment:'+e['id'])
    for p in d['papers']:
        for q in p['question_ids']:put('D:topic:'+q,'D:paper:'+p['id'])
    for f in d['frontier_points']:
        if f.get('experiment_id') and f.get('run_id'):
            put('D:'+f['id'],atom(f['id']),atom(f['experiment_id']),atom(f['run_id']))
    anchors=sorted(a for a in atoms if a.startswith('A:P-'))[:48]
    for i in range(24):
        a,b,c=f'D:control:{i}:a',f'D:control:{i}:b',f'D:control:{i}:c'
        put(a,anchors[2*i]);put(a,b);put(b,a);put(c,a);put(c,anchors[2*i+1])
    # Explicitly distinguish never-grounded cycles.
    put('D:ungrounded:a','D:ungrounded:b');put('D:ungrounded:b','D:ungrounded:a')
    return dict(atoms=sorted(atoms),routes=dict(sorted(routes.items())),anchors=anchors)
def events(f,seed):
    rng=random.Random(seed);atoms=f['atoms'];anchors=f['anchors'];out=[]
    # 48 explicit withdraw/restore events exercise cycles; 72 varied updates,
    # paired withdrawal/restoration, including multi-atom events.
    for a in anchors[::2]:out.extend([[a],[a]])
    for i in range(36):
        group=rng.sample(atoms,1 if i%2==0 else 3);out.extend([group,group])
    assert len(out)==120
    return out
def saturate(routes,base,initial=frozenset(),selected=None):
    known=set(base)|set(initial);count=0
    keys=sorted(routes) if selected is None else sorted(selected)
    while True:
        added=set()
        for n in keys:
            if n in known:continue
            for inp in routes[n]:
                count+=1
                if all(x in known for x in inp):added.add(n);break
        if not added:return known-base,count
        known.update(added)
def run(f,seed):
    routes=f['routes'];base=set(f['atoms']);reverse=collections.defaultdict(set)
    t=time.process_time()
    for n,rs in routes.items():
        for r in rs:
            for x in r:reverse[x].add(n)
    setup=time.process_time()-t
    truth,n=saturate(routes,base)
    initial=sorted(truth);s=dict(full=truth.copy(),stale=truth.copy(),addition=truth.copy(),cone=truth.copy())
    stats={k:dict(false=0,missed=0,evaluations=n,cpu_s=0) for k in s}
    rows=[]
    for change in events(f,seed):
        base.symmetric_difference_update(change)
        for mode in s:
            t=time.process_time()
            if mode=='full':new,k=saturate(routes,base)
            elif mode=='stale':new,k=s[mode],0
            elif mode=='addition':new,k=saturate(routes,base,s[mode])
            else:
                todo=list(change);affected=set()
                while todo:
                    for dep in reverse.get(todo.pop(),()):
                        if dep not in affected:affected.add(dep);todo.append(dep)
                new,k=saturate(routes,base,s[mode]-affected,affected)
            stats[mode]['cpu_s']+=time.process_time()-t;stats[mode]['evaluations']+=k;s[mode]=new
        for mode in s:
            stats[mode]['false']+=len(s[mode]-s['full']);stats[mode]['missed']+=len(s['full']-s[mode])
        rows.append(dict(change=change,states={k:sorted(v) for k,v in s.items()}))
    return dict(seed=seed,initial=initial,rows=rows,stats=stats,index_cpu_s=setup,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('prepare');a.add_argument('root',type=pathlib.Path);a.add_argument('out',type=pathlib.Path)
    a=sub.add_parser('run');a.add_argument('fixture',type=pathlib.Path);a.add_argument('seed',type=int);a.add_argument('out',type=pathlib.Path)
    a=p.parse_args();obj=fixture(a.root) if a.action=='prepare' else run(json.loads(a.fixture.read_text()),a.seed)
    a.out.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
if __name__=='__main__':main()
