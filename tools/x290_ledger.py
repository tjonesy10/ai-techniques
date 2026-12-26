"""Version identity and incremental truth maintenance under explicit DAG contracts."""
import argparse,collections,copy,heapq,json,random,time
from pathlib import Path
SIZES=(64,128,256);KINDS=('chain','sparse_tree','fanout','multi_support')

def fixture(kind,n,seed):
    rng=random.Random(29000+1000*KINDS.index(kind)+100*SIZES.index(n)+seed)
    nodes=[]
    for k in range(n):
        vals=[];support=[]
        if k<8:
            value=k%2
        else:
            if kind=='chain':parents=[k-1]
            elif kind=='sparse_tree':parents=sorted(rng.sample(range(k),2))
            elif kind=='fanout':parents=[rng.randrange(6),rng.randrange(6,8)]
            else:
                pool=collections.defaultdict(list)
                for i in range(k):pool[nodes[i]['value']].append(i)
                a=rng.choice([v for v,idx in sorted(pool.items()) if len(idx)>=2]);parents=sorted(rng.sample(pool[a],2))
            if kind=='multi_support':
                support=[[[i,0]] for i in parents];value=nodes[parents[0]]['value']
            else:
                support=[[[i,0] for i in parents]];value=sum(nodes[i]['value'] for i in parents)
        nodes.append(dict(key=k,version=0,value=value,support=support))
    events=[];children=collections.defaultdict(set)
    for node in nodes:
        for p in node['support']:
            for key,_ in p:children[key].add(node['key'])
    def descendants(root):
        seen=set();todo=[root]
        while todo:
            for x in children[todo.pop()]:
                if x not in seen:seen.add(x);todo.append(x)
        return sorted(seen)
    for i in range(6):
        ds=descendants(i);k=ds[(seed+i)%len(ds)] if ds else 8+(seed+i)%(n-8)
        events.extend([dict(action='assert',key=i,value=nodes[i]['value']+(i%2)),dict(action='assert',key=k,value=nodes[k]['value']+1),dict(action='select',key=i,version=0)])
    return dict(id=f'{kind}-{n}-{seed}',kind=kind,n=n,seed=seed,nodes=nodes,events=events)

def validate_initial(c):
    nodes=c['nodes'];assert len(nodes)==c['n']
    for i,node in enumerate(nodes):
        if node['key']!=i or node['version']!=0:raise ValueError('invalid key/version')
        for support in node['support']:
            if not support or any(not 0<=k<i or v!=0 for k,v in support):raise ValueError('invalid dependency')
            if sum(nodes[k]['value'] for k,v in support)!=node['value']:raise ValueError('invalid transformed value')

class Ledger:
    def __init__(self,c,mode):
        validate_initial(c);self.mode=mode;self.n=c['n'];self.nodes={(x['key'],0):x for x in c['nodes']};self.selected=[0]*self.n;self.latest=[0]*self.n
        self.children=collections.defaultdict(set)
        for x in c['nodes']:
            for support in x['support']:
                for k,v in support:self.children[k].add(x['key'])
        self.live={};self.visits=0
        for k in range(self.n):self.refresh(k)
    def refresh(self,k):
        self.visits+=1;v=self.selected[k];node=self.nodes[k,v];previous=self.live.get(k)
        def matches(p,v):
            actual=self.live.get(p)
            if actual is None:return False
            if self.mode=='value':return self.nodes[p,actual]['value']==self.nodes[p,v]['value']
            return actual==v
        active=not node['support'] or any(all(matches(p,v) for p,v in s) for s in node['support'])
        if active:self.live[k]=v
        else:self.live.pop(k,None)
        return previous!=self.live.get(k)
    def update(self,event):
        k=event['key']
        if not 0<=k<self.n:raise ValueError('invalid key')
        if event['action']=='assert':
            self.latest[k]+=1;v=self.latest[k]
            self.nodes[k,v]=dict(key=k,version=v,value=event['value'],support=[])
        elif event['action']=='select':
            v=event['version']
            if (k,v) not in self.nodes:raise ValueError('invalid version')
        else:raise ValueError('invalid action')
        self.selected[k]=v
        if self.mode!='incremental':
            for x in range(self.n):self.refresh(x)
        else:
            heap=[k];pending={k}
            while heap:
                x=heapq.heappop(heap);pending.remove(x)
                if self.refresh(x):
                    for child in self.children[x]:
                        if child not in pending:heapq.heappush(heap,child);pending.add(child)
        return [[k,v,self.nodes[k,v]['value']] for k,v in sorted(self.live.items())]

def run(out):
    rows=[]
    for kind in KINDS:
        for size in SIZES:
            for seed in range(3):
                c=fixture(kind,size,seed);arms={}
                for mode in ('full','incremental','value'):
                    start=time.process_time();wall=time.perf_counter();l=Ledger(c,mode);receipts=[]
                    for e in c['events']:receipts.append(l.update(e))
                    arms[mode]=dict(receipts=receipts,visits=l.visits,nodes=len(l.nodes),cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall)
                rows.append(dict(case=c,arms=arms))
    controls={}
    first=rows[0]['case']
    for mode in ('full','incremental','value'):
        controls[mode]=[]
        for kind in ('key','old_version','self','forward'):
            c=copy.deepcopy(first)
            if kind=='self':c['nodes'][8]['support']=[[[8,0]]]
            elif kind=='forward':c['nodes'][8]['support']=[[[9,0]]]
            try:
                ledger=Ledger(c,mode)
                if kind in ('key','old_version'):
                    before=(dict(ledger.nodes),list(ledger.selected),dict(ledger.live))
                    event=dict(action='select',key=c['n'],version=0) if kind=='key' else dict(action='select',key=0,version=999)
                    try:ledger.update(event)
                    except ValueError:
                        assert before==(ledger.nodes,ledger.selected,ledger.live)
                        raise
            except ValueError:controls[mode].append(kind)
            else:raise AssertionError(kind)
    out.mkdir(parents=True,exist_ok=True);(out/'report.json').write_text(json.dumps(dict(rows=rows,candidate_controls=controls),separators=(',',':'))+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
