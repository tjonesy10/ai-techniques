"""Independent recount from pinned fixtures; no runtime or candidate imports."""
import argparse,collections,hashlib,json,math,re
from pathlib import Path
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'))
def H(o):return hashlib.sha256(canon(o).encode()).hexdigest()
def source(root):
    gs={};cases={}
    p=Path(__file__).resolve().parents[1]/'docs/schema-worker-advisory-protocol.md'
    for name,digest in re.findall(r'^- (\S+) ([a-f0-9]{40})$',p.read_text(),re.M):
        raw=(root/name).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==digest
        if name=='LICENSE':continue
        key=name[:-5]
        for index,obj in enumerate(json.loads(raw)['tests']):
            s=obj['schema']
            if not isinstance(s,dict) or list(s)!=[key]:continue
            b=s[key]
            if key in ('minimum','maximum'):
                if isinstance(b,bool) or not isinstance(b,(int,float)) or not math.isfinite(b):continue
            elif isinstance(b,bool) or not isinstance(b,int) or b<0:continue
            label=key+':'+str(index)
            gs[label]=(obj['description'],s)
            for i,t in enumerate(obj['tests']):
                if isinstance(t['valid'],bool):cases[label+':'+str(i)]=(label,t['description'],t['data'],t['valid'])
    return gs,cases
def tokens(s):return re.findall('[a-z0-9]+',re.sub('(?<=[a-z])(?=[A-Z])',' ',s).lower())
def vec(s):
    x=' '.join(tokens(s))
    return collections.Counter(a+b+c for a,b,c in zip(x,x[1:],x[2:]))
def ranks(gs,prompt,arm):
    if arm=='full':return sorted(gs)
    p=tokens(prompt);v=vec(prompt);out={}
    for k,(name,_) in gs.items():
        d=name+' '+k.split(':')[0]
        if arm=='word':out[k]=len(set(p).intersection(tokens(d)))
        else:
            d=vec(d);den=math.sqrt(sum(i**2 for i in d.values())*sum(i**2 for i in v.values()))
            out[k]=sum(v.get(i,0)*d[i] for i in d)/den if den else 0
    return sorted(out,key=lambda k:(-out[k],k))
def check(root,aa,bb):
    from jsonschema import Draft202012Validator
    gs,cases=source(root);metrics=[]
    for obj in (aa,bb):
        assert obj['groups']==len(gs) and obj['rows']==len(cases)
        arms={}
        for arm,rec in obj['arms'].items():
            assert len(rec['traces'])==len(cases)
            assert [t['id'] for t in rec['traces']]==sorted(cases)
            counts=collections.Counter()
            for t in rec['traces']:
                ident=t['id'];gold,query,data,valid=cases[ident]
                assert t['gold']==gold
                order=ranks(gs,query,arm);assert t['order']==order
                menu=order if arm=='full' else order[:2]
                assert t['initial']==menu
                fallback=gold not in menu
                rev=1+fallback; assert t['rev']==rev
                counts['initial_choices']+=len(menu);counts['choices']+=len(menu)+fallback*len(gs);counts['rounds']+=1+fallback
                counts['top1']+=order[0]==gold;counts['top2']+=gold in order[:2]
                counts['coincident_wrong_top1']+=order[0]!=gold and Draft202012Validator(gs[order[0]][1]).is_valid(data)==valid
                assert Draft202012Validator(gs[gold][1]).is_valid(data)==valid
                task=arm+'/'+ident;slot=task+'/'+gold;target='schema-report:'+H(data);schema=H(gs[gold][1])
                assert len(t['receipts'])==3
                for i,receipt in enumerate(t['receipts']):
                    revnum=rev+i;sr=2 if i==2 else 1
                    finalmenu=menu if i==0 and not fallback else sorted(gs)
                    options=[[task+'/'+g,sr if g==gold else 1,H(gs[g][1])] for g in finalmenu]
                    offer=H(dict(task=task,rev=revnum,target=target,mode='refresh',options=options))
                    approval=H(dict(task=task,rev=revnum,mode='refresh',source=slot,source_rev=sr,value=schema,source_epoch=1,target_epoch=1 if i==0 else 3,offer=offer,target=target))
                    d=dict(task=task,rev=revnum,target=target,mode='refresh',source=slot,source_rev=sr,value=schema,approval=approval)
                    body=dict(dependency=dict(d,digest=H(d)),instance=H(data),valid=valid)
                    assert receipt==dict(body,digest=H(body))
                assert t['holds']==7
                counts['held_controls']+=7
                expected_exit='before' if ident==sorted(cases)[0] else 'after' if ident==sorted(cases)[1] else None
                assert t['exit']==expected_exit
                counts['exits']+=bool(expected_exit);counts['correct']+=1
            assert dict(counts)==rec['counters'],(counts,rec['counters'])
            arms[arm]=dict(counts=dict(counts),cpu=rec['cpu'],wall=rec['wall'],db_bytes=rec['db_bytes'],cpu_per_correct=rec['cpu']/len(cases),rounds_per_case=counts['rounds']/len(cases))
        base=arms['full']
        for a in ('word','gram'):
            m=arms[a];m['choice_savings']=1-m['counts']['choices']/base['counts']['choices']
            m['adoption_gates']=[m['counts']['correct']==base['counts']['correct'],m['choice_savings']>=.25,m['rounds_per_case']<=1.25,m['cpu_per_correct']<=2*base['cpu_per_correct']]
        metrics.append(dict(arms=arms,combined_peak_rss_kib=obj['combined_peak_rss_kib'],total_wall=obj['total_wall'],source_cpu=obj['source_cpu']))
    for arm in aa['arms']:
        assert aa['arms'][arm]['traces']==bb['arms'][arm]['traces']
    # Descriptive post-hoc ambiguity diagnostic, not a preregistered gate.
    descriptions=collections.defaultdict(collections.Counter)
    for gold,query,_,_ in cases.values():descriptions[' '.join(tokens(query))][gold]+=1
    ambiguity=dict(distinct=len(descriptions),ambiguous_descriptions=sum(len(v)>1 for v in descriptions.values()),ambiguous_rows=sum(sum(v.values()) for v in descriptions.values() if len(v)>1),cohort_prompt_only_upper_bound=sum(max(v.values()) for v in descriptions.values()))
    return dict(groups=len(gs),rows=len(cases),integrity_gates=[True]*6,replays=metrics,posthoc_ambiguity=ambiguity)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('a',type=Path);p.add_argument('b',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root,json.loads(a.a.read_text()),json.loads(a.b.read_text())),indent=2))
