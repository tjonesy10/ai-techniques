"""Independent membership, source packet and annotated evidence recount."""
import collections,copy,hashlib,json,sys
ARMS=('flat','density','metadata','fusion')
def audit(data,report):
    expected={};sources={};counts=collections.defaultdict(collections.Counter)
    for n,r in enumerate(data):
        if n==0:continue
        c=r['conversation'];sessions=[];i=1
        while f'session_{i}' in c:
            for t in c[f'session_{i}']:
                sessions.append({'id':t['dia_id'],'date':c[f'session_{i}_date_time'],'speaker':t['speaker'],'text':t['text']})
            i+=1
        ct=collections.Counter(x['id'] for x in sessions)
        packet={x['id']:x for x in sessions if ct[x['id']]==1};position={x['id']:j for j,x in enumerate(sessions)}
        sources[n]=(packet,position)
        for j,q in enumerate(r['qa']):
            x=q.get('evidence')
            if 'evidence' not in q:g=set();status='missing'
            elif not isinstance(x,list) or any(not isinstance(k,str) for k in x):g=set();status='malformed'
            else:
                g=set(x);status='empty' if not g else 'valid' if g<=set(packet) else 'unresolved'
            expected[n,j]=(g,status,str(q.get('category','unknown')))
    seen=set()
    for r in report['rows']:
        n,j,a=r['row'],r['query'],r['arm'];key=(n,j,a)
        if a not in ARMS or (n,j) not in expected or key in seen:raise ValueError('membership')
        seen.add(key);p,pos=sources[n];sel=r['selected'];g,status,cat=expected[n,j]
        if len(sel)>16 or len(set(sel))!=len(sel) or any(i not in pos or i not in p for i in sel) or sorted(sel,key=pos.get)!=sel:raise ValueError('coordinates')
        payload=json.dumps([p[k] for k in sel],ensure_ascii=False,separators=(',',':')).encode()
        if len(payload)>4096 or len(payload)!=r['bytes'] or hashlib.sha256(payload).hexdigest()!=r['digest']:raise ValueError('packet')
        for scope in ('all','category:'+cat,'history:'+str(n)):
            m=counts[a,scope];m['queries']+=1;m[status]+=1;m['bytes']+=len(payload);m['turns']+=len(sel)
            if status=='valid':
                h=len(set(sel)&g);m['hits']+=h;m['references']+=len(g);m['complete']+=int(h==len(g))
    if len(seen)!=len(expected)*len(ARMS):raise ValueError('incomplete')
    return {a:{s:v for (arm,s),v in counts.items() if arm==a} for a in ARMS}
def main(src,report,out):
    d=json.load(open(src));r=json.load(open(report));counts=audit(d,r);corrupt={}
    for kind in ('id','bytes','digest'):
        bad=copy.deepcopy(r);row=next(x for x in bad['rows'] if x['selected'])
        if kind=='id':row['selected'][0]='NONEXISTENT'
        elif kind=='bytes':row['bytes']+=1
        else:row['digest']='0'*64
        try:audit(d,bad)
        except ValueError:corrupt[kind]=True
        else:corrupt[kind]=False
    c={a:v['all'] for a,v in counts.items()};f=c['fusion'];bases=[c[a] for a in ARMS[:-1]]
    gates={'complete_gain':f['complete']/f['valid']>=max(x['complete']/x['valid'] for x in bases)+.03,'recall':f['hits']/f['references']>=max(x['hits']/x['references'] for x in bases),'cpu':r['arm_cpu']['fusion']<=2.5*min(r['arm_cpu'][a] for a in ARMS[:-1]),'hard_budget':True,'audit':True,'corruptions':all(corrupt.values())}
    json.dump(dict(counts=counts,gates=gates,corruptions=corrupt,receipts=len(r['rows'])),open(out,'w'),indent=2)
    print(json.dumps(dict(aggregate=c,gates=gates,corruptions=corrupt,receipts=len(r['rows'])),indent=2))
if __name__=='__main__':main(*sys.argv[1:])
