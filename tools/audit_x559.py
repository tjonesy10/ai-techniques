"""Independent source, menu and receipt reconstruction; no worker imports."""
import argparse,collections,hashlib,json,re
from pathlib import Path
from jsonschema import Draft202012Validator
def H(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load_source(root):
    groups={};cases={}
    p=Path(__file__).resolve().parents[1]/'docs/schema-category-clarification-protocol.md'
    for file,sha in re.findall(r'^- (\S+) ([a-f0-9]{40})$',p.read_text(),re.M):
        content=(root/file).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()==sha
        if file=='LICENSE':continue
        keyword=file[:-5]
        for j,group in enumerate(json.loads(content)['tests']):
            schema=group['schema']
            if not isinstance(schema,dict) or list(schema)!=[keyword]:continue
            try:Draft202012Validator.check_schema(schema)
            except Exception:continue
            if keyword=='enum' and not schema[keyword]:continue
            gid=f'{keyword}:{j}';groups[gid]=schema
            for i,t in enumerate(group['tests']):
                if isinstance(t['valid'],bool):
                    assert Draft202012Validator(schema).is_valid(t['data'])==t['valid']
                    cases[f'{gid}:{i}']=(gid,t['data'],t['valid'])
    return groups,cases
def audit(root,a,b):
    gs,cs=load_source(root);ids=sorted(cs);cats=sorted({g.partition(':')[0] for g in gs})
    out=[]
    for run in (a,b):
        assert run['groups']==len(gs) and run['rows']==len(cs)
        arms={}
        for arm,m in run['arms'].items():
            assert [t['id'] for t in m['traces']]==ids
            counts=collections.Counter()
            for t in m['traces']:
                id=t['id'];gold,data,valid=cs[id];cat=gold.partition(':')[0]
                options=sorted(gs) if arm=='full' else sorted(g for g in gs if g.startswith(cat+':'))
                prelim=cats if arm=='two_stage' else []
                assert t['category']==cat and t['groups']==options and t['categories']==prelim
                n=len(options)+1;counts['choices']+=n+(len(prelim)+1 if prelim else 0)
                counts['rounds']+=1+bool(prelim);counts['maintenance_rounds']+=2;counts['maintenance_choices']+=2*n
                task=arm+'/'+id;source=task+'/'+gold;target='schema-report:'+H(data)
                assert len(t['receipts'])==3
                for rev,r in enumerate(t['receipts'],1):
                    sr=2 if rev==3 else 1
                    menu=[[task+'/'+g,sr if g==gold else 1,H(gs[g])] for g in options]
                    offer=H(dict(task=task,rev=rev,target=target,mode='refresh',options=menu))
                    sign=H(dict(task=task,rev=rev,target=target,mode='refresh',source=source,source_rev=sr,value=H(gs[gold]),source_epoch=1,target_epoch=1 if rev==1 else 3,offer=offer))
                    dep=dict(task=task,rev=rev,target=target,mode='refresh',source=source,source_rev=sr,value=H(gs[gold]),approval=sign)
                    body=dict(dependency=dict(dep,digest=H(dep)),instance=H(data),valid=valid)
                    assert r==dict(body,digest=H(body))
                holds=6 if arm=='full' else 8
                assert t['holds']==holds;counts['held_controls']+=holds
                exit='before' if id==ids[0] else 'after' if id==ids[1] else None
                assert t['exit']==exit;counts['exits']+=bool(exit);counts['correct']+=1
            assert dict(counts)==m['counters'],(counts,m['counters'])
            arms[arm]=dict(counts=dict(counts),cpu=m['cpu'],wall=m['wall'],db_bytes=m['db_bytes'],cpu_per_correct=m['cpu']/len(cs),rounds_per_case=counts['rounds']/len(cs))
        base=arms['full']
        for arm in ('two_stage','prebound'):
            r=arms[arm];r['choice_savings']=1-r['counts']['choices']/base['counts']['choices']
            r['adoption_gates']=[r['counts']['correct']==len(cs),r['choice_savings']>=.25,r['rounds_per_case']<=1.25,r['cpu_per_correct']<=2*base['cpu_per_correct']]
        out.append(dict(arms=arms,combined_peak_rss_kib=run['combined_peak_rss_kib'],source_cpu=run['source_cpu'],total_wall=run['total_wall']))
    for arm in a['arms']:assert a['arms'][arm]['traces']==b['arms'][arm]['traces']
    dig=collections.Counter(H(s) for s in gs.values())
    types=collections.Counter(type(data).__name__ for _,data,_ in cs.values())
    ignored=sum((g.startswith('required:') and not isinstance(d,dict)) or (g.startswith('uniqueItems:') and not isinstance(d,list)) for g,d,_ in cs.values())
    return dict(groups=len(gs),rows=len(cs),categories=cats,integrity_gates=[True]*6,replays=out,diagnostics=dict(identical_schema_groups=sum(v for v in dig.values() if v>1),instance_types=dict(types),out_of_applicability_required_or_unique=ignored))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('a',type=Path);p.add_argument('b',type=Path);v=p.parse_args()
    print(json.dumps(audit(v.root,json.loads(v.a.read_text()),json.loads(v.b.read_text())),indent=2))
