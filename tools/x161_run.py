"""Persistent comparison claim board, simulated observations over real lab records."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,resource,sqlite3,time
POLICIES=('numeric','exact','point_cache','dependency_cache')
SIG=('family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary')
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def order(tag,x):return hashlib.sha256((tag+':'+x).encode()).hexdigest()
def signature(x):return tuple(x[k] for k in SIG)
def plan(source):
    ps={x['id']:x for x in source};families=collections.defaultdict(list)
    for x in source:families[x['family']].append(x['id'])
    waves=[[],[],[],[],[]]
    for f,ids in sorted(families.items()):
        ids.sort(key=lambda i:order('arrive',i));n=(len(ids)+1)//2
        for j,i in enumerate(ids):waves[0 if j<n else 1+(j-n)%2].append([i,'original'])
    revisions=sorted(ps,key=lambda i:order('revise',i))[:25]
    for n,i in enumerate(revisions):waves[3].append([i,'cost' if n<12 else 'withdraw' if n<20 else 'boundary'])
    waves[4]=[[i,'original'] for i in revisions]
    tasks=[]
    for i in sorted(ps):
        tasks.append(dict(id='summary:'+i,kind='summary',a=i,family=ps[i]['family']))
        tasks.append(dict(id='frontier:'+i,kind='frontier',a=i,family=ps[i]['family']))
    comparable=[];other=[]
    for a,x in ps.items():
        for b,y in ps.items():
            if a==b:continue
            (comparable if signature(x)==signature(y) else other).append((order('pair',a+'|'+b),a,b))
    for group in (comparable,other):
        for _,a,b in sorted(group)[:128]:
            tasks.append(dict(id='pair:'+a+'|'+b,kind='pair',a=a,b=b))
    return dict(waves=waves,tasks=tasks)
class World:
    def __init__(self,source):
        self.original={x['id']:x for x in source};self.rows={};self.pver=collections.Counter();self.fver=collections.Counter()
    def change(self,events):
        for i,action in events:
            origin=self.original[i];self.pver[i]+=1;self.fver[origin['family']]+=1
            if action=='withdraw':self.rows.pop(i,None);continue
            r=copy.deepcopy(origin)
            if action=='cost':r['cost_value']=r['cost_value']*1.25+.001
            elif action=='boundary':r['boundary']+=' | simulated conflicting measurement scope'
            self.rows[i]=r
        self.family=collections.defaultdict(list)
        for i,x in self.rows.items():self.family[x['family']].append(i)
        for f in self.family:self.family[f].sort()
    def deps(self,t):
        ids=[t['a']]+([t['b']] if t['kind']=='pair' else [])
        out=[['P',i,self.pver[i]] for i in ids]
        if t['kind']=='frontier':out.append(['F',t['family'],self.fver[t['family']]])
        return out
    def evidence(self,t):
        ids=[t['a']]+([t['b']] if t['kind']=='pair' else [])
        if t['kind']=='frontier':ids=sorted(set(ids+self.family[t['family']]))
        return digest([(i,digest(self.rows[i]) if i in self.rows else None) for i in ids])
def dominance(a,b):
    qa=a['quality_value'];qb=b['quality_value']
    if a['quality_direction']=='lower':qa,qb=-qa,-qb
    return (qa>=qb and a['cost_value']<=b['cost_value'] and (qa>qb or a['cost_value']<b['cost_value']))
def evaluate(w,t,numeric=False):
    a=w.rows.get(t['a']);work=0
    if a is None:return {'status':'MISSING'},work
    if t['kind']=='summary':
        return {'status':'OK','quality':a['quality_value'],'cost':a['cost_value'],'signature':list(signature(a)),'run_id':a['run_id']},work
    if t['kind']=='pair':
        b=w.rows.get(t['b'])
        if b is None:return {'status':'MISSING'},work
        work=1
        if not numeric and signature(a)!=signature(b):return {'status':'INCOMPARABLE'},work
        return {'status':'OK','quality_delta':a['quality_value']-b['quality_value'],'cost_delta':a['cost_value']-b['cost_value'],'dominates':dominance(a,b)},work
    peers=[w.rows[i] for i in w.family[t['family']]]
    work=len(peers)
    if not numeric and any(signature(x)!=signature(a) for x in peers):return {'status':'INCONSISTENT'},work
    witnesses=sorted(x['id'] for x in peers if x['id']!=a['id'] and dominance(x,a))
    return {'status':'OK','on_frontier':not witnesses,'witnesses':witnesses},work
def cache_open(path):
    con=sqlite3.connect(path);con.execute('CREATE TABLE IF NOT EXISTS cache (id TEXT PRIMARY KEY, key TEXT NOT NULL, payload TEXT NOT NULL)');return con
def run(source,p,dbdir):
    dbdir.mkdir(parents=True,exist_ok=True)
    w=World(source);results=[];times=collections.Counter();storage={};prior={}
    totals={n:collections.Counter() for n in POLICIES}
    for wave,events in enumerate(p['waves']):
        w.change(events);rounds={}
        for policy in POLICIES:
            t0=time.perf_counter();rows=[];con=cache_open(dbdir/(policy+'.sqlite')) if policy.endswith('cache') else None
            for task in p['tasks']:
                dep=w.deps(task);key=canonical([z for z in dep if z[0]=='P'] if policy=='point_cache' else dep)
                hit=False;prior_row=None
                if con:
                    r=con.execute('SELECT key,payload FROM cache WHERE id=?',(task['id'],)).fetchone()
                    if r and r[0]==key:prior_row=json.loads(r[1]);hit=True
                work=0
                if hit:
                    payload=prior_row
                else:
                    ans,work=evaluate(w,task,numeric=policy=='numeric')
                    payload=dict(answer=ans,source_deps=dep,evidence=w.evidence(task),created_wave=wave)
                    if con:con.execute('INSERT OR REPLACE INTO cache VALUES (?,?,?)',(task['id'],key,canonical(payload)))
                release_guard=payload['source_deps']==dep
                answer=payload['answer'] if policy in ('numeric','point_cache') or release_guard else {'status':'HOLD'}
                row=dict(task=task['id'],hit=hit,work=work,source_deps=payload['source_deps'],evidence=payload['evidence'],created_wave=payload['created_wave'],release_guard=release_guard,answer=answer)
                rows.append(row);totals[policy].update(evaluations=int(not hit),hits=int(hit),work=work)
            if con:
                con.commit();con.close();storage[policy]=(dbdir/(policy+'.sqlite')).stat().st_size
            times[policy]+=time.perf_counter()-t0;rounds[policy]=rows
        late=[]
        if wave:
            for task in p['tasks']:
                r=prior[task['id']];current=w.deps(task);ok=r['source_deps']==current
                late.append(dict(task=task['id'],from_wave=wave-1,release=ok,answer=r['answer'] if ok else {'status':'HOLD'},source_deps=r['source_deps'],current_deps=current,evidence=r['evidence']))
        prior={r['task']:r for r in rounds['dependency_cache']}
        results.append(dict(wave=wave,rounds=rounds,late=late))
    return results,dict(times=times,storage_bytes=storage,totals=totals,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('plan',type=pathlib.Path);p.add_argument('output',type=pathlib.Path,nargs='?');p.add_argument('dbdir',type=pathlib.Path,nargs='?');p.add_argument('--make-plan',action='store_true');a=p.parse_args()
    source=[json.loads(l) for l in a.source.read_text().splitlines()]
    if a.make_plan:a.plan.write_text(json.dumps(plan(source),indent=2)+'\n');return
    assert not a.dbdir.exists(),'fresh isolated db directory required'
    t=time.time();result,meta=run(source,json.loads(a.plan.read_text()),a.dbdir);meta.update(started_at=t,completed_at=time.time())
    a.output.write_bytes(gzip.compress(canonical(result).encode(),mtime=0));print(json.dumps(meta))
if __name__=='__main__':main()
