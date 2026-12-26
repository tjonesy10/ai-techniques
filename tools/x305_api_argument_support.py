"""Offline candidate call applicability diagnostic. Does not invoke any API."""
import argparse, ast, collections, hashlib, json, re, time, unicodedata
from pathlib import Path
from tools.api_bank_route_fixture import PIN, source_cases, h

SALT='x305-argument-support-v1:'
TYPES={'str':str,'int':int,'bool':bool}
POLICIES=('schema','full','users','current','anchored_users')
def digest(v):
    return h(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')))
def tokens(s):
    return re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKC',str(s)).casefold())
def rank(s):return h(SALT+s)

def parse(source):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==PIN
    held={c['group'] for c in source_cases(source)[0]}
    counts=collections.Counter();items=[]
    for r in json.loads(source.read_text()):
        group=h(r['file']);key=h(r['file']+'|'+str(r['id']))
        if group in held:
            counts['excluded_x303_group']+=1;continue
        try:
            tree=ast.parse(r['expected_output'].strip().removeprefix('API-Request: '),mode='eval').body
            assert isinstance(tree,ast.List) and len(tree.elts)==1
            call=tree.elts[0];assert isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and not call.args
            args={k.arg:ast.literal_eval(k.value) for k in call.keywords}
            assert None not in args and len(args)==len(call.keywords)
            docs={a['name']:a for a in map(json.loads,r['instruction'].split('API descriptions:',1)[1].strip().splitlines())}
            schema={k:v['type'] for k,v in docs[call.func.id]['input_parameters'].items()}
            if not args or set(schema)!=set(args) or any(t not in TYPES or type(args[k]) is not TYPES[t] or not tokens(args[k]) for k,t in schema.items()):
                counts['ineligible_fields_or_types']+=1;continue
            full=r['input'].splitlines();users=[l[6:] for l in full if l.startswith('User: ')]
            if not users:counts['no_marked_user']+=1;continue
        except (ValueError,SyntaxError,KeyError,TypeError,AssertionError,IndexError):
            counts['unparseable']+=1;continue
        counts['eligible_rows']+=1
        items.append(dict(key=key,group=group,api=call.func.id,args=args,schema=schema,full=full,users=users,current=users[-1:]))
    picked={}
    for r in sorted(items,key=lambda r:rank(r['key'])):picked.setdefault(r['group'],r)
    dev,test=[],[]
    for g,r in sorted(picked.items()):
        (dev if int(rank(g)[:8],16)%5==0 else test).append(r)
    assert not {r['group'] for r in dev}&{r['group'] for r in test}
    return dev,test,dict(counts,eligible_groups=len(picked),donor_groups=len(dev),test_groups=len(test))

def variants(r,dev):
    a=r['args'];keys=sorted(a,key=lambda k:rank(r['key']+k));k=keys[0]
    yield 'gold',a,None
    yield 'drop',{f:v for f,v in a.items() if f!=k},k
    cast=0 if type(a[k]) is str else str(a[k])
    yield 'type',{**a,k:cast},k
    choices=[]
    for d in dev:
        for f,v in d['args'].items():
            if type(v) is type(a[k]) and v!=a[k]:
                grade=0 if d['api']==r['api'] and f==k else 1 if f==k else 2
                choices.append((grade,rank(r['key']+d['key']+f),v,d['key'],f))
    if choices:
        g,_,v,donor,field=min(choices,key=lambda x:x[:2])
        yield 'foreign',{**a,k:v},dict(field=k,donor_key=donor,donor_field=field,match_level=g)
    swaps=[(k,j) for idx,k in enumerate(keys) for j in keys[idx+1:] if type(a[k]) is type(a[j]) and a[k]!=a[j]]
    if swaps:
        k,j=swaps[0];yield 'swap',{**a,k:a[j],j:a[k]},[k,j]

def eligible(schema,args):
    return set(schema)==set(args) and all(type(args[k]) is TYPES[t] for k,t in schema.items())

def matches(value,lines,field=None):
    v=tokens(value)
    if not v:return False
    cues={x for x in tokens(field.replace('_',' ')) if len(x)>1} if field else set()
    for s in lines:
        ts=tokens(s)
        for i in range(len(ts)-len(v)+1):
            if ts[i:i+len(v)]!=v:continue
            if field is None or cues.intersection(ts[max(0,i-4):i]+ts[i+len(v):i+len(v)+4]):return True
    return False

def evaluate(r,args,policy):
    if not eligible(r['schema'],args):return False
    if policy=='schema':return True
    scope='users' if policy=='anchored_users' else policy
    return all(matches(v,r[scope],k if policy=='anchored_users' else None) for k,v in args.items())

def run(source,out):
    t=time.process_time();dev,test,counts=parse(source);setup=time.process_time()-t
    assert len(test)>=100 and len(dev)>=15
    rows=[];cpu=collections.Counter();mutation_counts=collections.Counter()
    for r in test:
        for name,args,details in variants(r,dev):
            mutation_counts[name]+=1
            vals={}
            for p in POLICIES:
                t=time.process_time();vals[p]=evaluate(r,args,p);cpu[p]+=time.process_time()-t
            rows.append(dict(key=r['key'],group=r['group'],api=r['api'],mutation=name,details=details,
                             candidate_digest=digest(args),schema_digest=digest(r['schema']),positive=name=='gold',predictions=vals))
    assert set(mutation_counts)=={'gold','drop','type','foreign','swap'}
    assert mutation_counts['gold']==len(test)==mutation_counts['drop']==mutation_counts['type']
    summary={}
    for p in POLICIES:
        strata={name:dict(total=n,accepted=sum(r['mutation']==name and r['predictions'][p] for r in rows)) for name,n in mutation_counts.items()}
        gold=strata['gold']['accepted']
        gates=dict(retain_gold=gold>=.8*len(test),reject_drop_and_type=strata['drop']['accepted']==strata['type']['accepted']==0,
          reject_foreign=strata['foreign']['accepted']<=.1*strata['foreign']['total'],reject_swap=strata['swap']['accepted']<=.1*strata['swap']['total'],
          cpu_budget=cpu[p]/len(rows)<=.005)
        summary[p]=dict(strata=strata,cpu_s=cpu[p],cpu_per_gold_accepted=cpu[p]/gold if gold else None,gates=gates,adopt=all(gates.values()))
    out.mkdir(parents=True,exist_ok=True)
    (out/'rows.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows))
    report=dict(source_sha256=PIN,counts=counts,mutations=dict(mutation_counts),setup_cpu_s=setup,policies=summary)
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.source,a.output)
