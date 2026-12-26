"""Independent source census and strict outcome recount for X138."""
import argparse, collections, hashlib, json, math, pathlib, resource, time
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def jsonfile(p):return json.loads(p.read_text())
def jsonlines(p):return map(json.loads,p.read_text().splitlines())
def scalar_ok(value,t,nonempty=False):
    if t=='string':return isinstance(value,str) and (not nonempty or bool(value.strip()))
    if t=='boolean':return isinstance(value,bool)
    if t=='integer':return type(value) is int
    if t in ('float','number'):return type(value) in (float,int) and math.isfinite(value)
    return False
def select(assets,pre,pre2):
    manifest=jsonfile(pathlib.Path('runs/X136-heldout-001/assets.json'))
    for f in ['multiple.json','irrelevance.json','answers.json']:assert digest(assets/f)==manifest[f]['sha256']
    assert digest(pre)==jsonfile(pathlib.Path('runs/X136-heldout-001/summary.json'))['receipt_sha256']
    assert digest(pre2)==jsonfile(pathlib.Path('runs/X137-heldout-001/summary.json'))['receipt_sha256']
    omit=set()
    for item in jsonfile(pre)['methods']['lexical']['ranked']:omit.add(item['id'])
    for item in jsonfile(pre2)['rows']:omit.add(item['id'])
    answers={x['id']:x['ground_truth'] for x in jsonlines(assets/'answers.json')}
    groups={};capacities={}
    for label,filename,cap in [('relevant','multiple.json',24),('irrelevant','irrelevance.json',12)]:
        acc=[]
        for raw in jsonlines(assets/filename):
            if raw['id'] in omit:continue
            question=raw['question'];tools=raw['function']
            if len(question)!=1 or len(question[0])!=1:continue
            m=question[0][0]
            if m.get('role')!='user' or not isinstance(m.get('content'),str) or not tools:continue
            tools_by_name={}
            for t in tools:
                name=t.get('name')
                if not isinstance(name,str) or name in tools_by_name:break
                tools_by_name[name]=t.get('parameters',{})
            if len(tools_by_name)!=len(tools):continue
            expected=None;reference={}
            if label=='irrelevant':
                if not all(isinstance(s,dict) and s.get('type') in ('object','dict') and isinstance(s.get('properties',{}),dict) and isinstance(s.get('required',[]),list) for s in tools_by_name.values()):continue
            else:
                g=answers.get(raw['id'],[])
                if len(g)!=1 or len(g[0])!=1:continue
                expected=list(g[0])[0];reference=g[0][expected]
                schema=tools_by_name.get(expected)
                if not isinstance(reference,dict) or not reference or not isinstance(schema,dict):continue
                props=schema.get('properties',{});required=schema.get('required',[])
                if not isinstance(props,dict) or not isinstance(required,list) or any(k not in reference for k in required):continue
                valid=True
                for k,alternatives in reference.items():
                    p=props.get(k)
                    if not isinstance(p,dict) or not isinstance(alternatives,list) or not alternatives or any(not scalar_ok(x,p.get('type'),True) or p.get('type')=='number' for x in alternatives):valid=False;break
                if not valid:continue
            acc.append((raw['id'],label,tools_by_name,expected,reference))
        acc.sort(key=lambda x:hashlib.sha256(('X138:'+x[0]).encode()).hexdigest());capacities[label]=len(acc);assert len(acc)>=cap
        groups[label]=acc[:cap]
    return groups['relevant']+groups['irrelevant'],capacities
def strict_pairs(items):
    result={}
    for key,value in items:
        assert key not in result
        result[key]=value
    return result
def no_constants(s):raise ValueError(s)
def decode(s):
    s=s.strip()
    for prefix,suffix in [(' <tool_call>'.strip(),'</tool_call>'),('```json','```')]:
        if s.startswith(prefix) and s.endswith(suffix):s=s[len(prefix):-len(suffix)].strip();break
    try:v=json.loads(s,object_pairs_hook=strict_pairs,parse_constant=no_constants)
    except (AssertionError,ValueError):return 'invalid',None,None
    if v is None or v==[]:return 'abstain',None,None
    if isinstance(v,list):
        if len(v)!=1:return 'invalid',None,None
        v=v[0]
    if not isinstance(v,dict):return 'invalid',None,None
    if set(v)=={'name','arguments'}:name,args=v['name'],v['arguments']
    elif set(v)=={'name','parameters'}:name,args=v['name'],v['parameters']
    elif len(v)==1:name,args=list(v.items())[0]
    else:return 'invalid',None,None
    if not isinstance(name,str) or not isinstance(args,dict):return 'invalid',None,None
    return 'format',name,args
def conforms(s,v):
    if not isinstance(s,dict):return False
    if 'enum' in s and not any(type(v) is type(x) and v==x for x in s['enum']):return False
    t=s.get('type')
    if t in ('array','list'):
        return isinstance(v,list) and isinstance(s.get('items'),dict) and all(conforms(s['items'],i) for i in v)
    if t in ('object','dict'):
        pr=s.get('properties',{});rq=s.get('required',[])
        return isinstance(v,dict) and isinstance(pr,dict) and isinstance(rq,list) and all(k in v for k in rq) and all(k in pr and conforms(pr[k],x) for k,x in v.items())
    return scalar_ok(v,t)
def canon(x):return ' '.join(x.lower().casefold().split()) if isinstance(x,str) else x
def judge(c,output,over):
    _,_,schemas,gold,ref=c
    if over:return 'overlength'
    typ,name,args=decode(output)
    if typ!='format':return typ
    if name not in schemas:return 'unknown'
    if not conforms(schemas[name],args):return 'schema_invalid_correct_name' if name==gold else 'schema_invalid'
    if gold is None:return 'irrelevant_valid'
    if name!=gold:return 'wrong_name_valid'
    if set(ref)!=set(args):return 'wrong_args_valid'
    props=schemas[gold]['properties']
    for k,v in args.items():
        if not scalar_ok(v,props[k]['type'],True) or not any(canon(v)==canon(x) for x in ref[k]):return 'wrong_args_valid'
    return 'correct'
def audit(cases,eligible,receipt):
    assert receipt['eligible']==eligible and len(receipt['rows'])==len(cases)
    counts=collections.defaultdict(collections.Counter)
    for c,r in zip(cases,receipt['rows']):
        assert r['id']==c[0] and r['cohort']==c[1]
        assert type(r['overlength']) is bool and r['overlength']==(r['prompt_tokens']>1024)
        assert 0<=r['generated_tokens']<=96 and (not r['overlength'] or (r['generated_tokens']==0 and r['text']==''))
        assert isinstance(r['text'],str)
        category=judge(c,r['text'],r['overlength']);assert category==r['category']
        counts[c[1]][category]+=1
    result={k:dict(v) for k,v in counts.items()};assert result==receipt['stats']
    return result
def main(assets,pre,pre2,general,special,out):
    import copy
    t=time.perf_counter();cs,eligible=select(assets,pre,pre2)
    receipts=[jsonfile(p/'receipt.json') for p in (general,special)]
    stats=[audit(cs,eligible,r) for r in receipts]
    # Evaluate deliberate known-invalid alternatives using a source-confirmed eligible reference.
    c=cs[0];name=c[3];reference={k:v[0] for k,v in c[4].items()}
    wrap=lambda n,a:json.dumps({'name':n,'arguments':a})
    controls={}
    assert judge(c,wrap(name,reference),False)=='correct'
    controls['unknown_tool']=judge(c,wrap('__nonexistent_x138__',reference),False)=='unknown'
    key=next(iter(reference));missing={k:v for k,v in reference.items() if k!=key}
    controls['missing_key']=judge(c,wrap(name,missing),False)!='correct'
    bad=dict(reference);bad[key]=None;controls['wrong_type']=judge(c,wrap(name,bad),False)!='correct'
    p=c[2][name]['properties'][key]['type'];alternatives=c[4][key]
    bad=dict(reference)
    if p=='string':bad[key]='unlikely_x138_control'
    elif p in ('float','integer'):bad[key]=max(alternatives)+100
    else:bad[key]=not reference[key]
    # If both boolean values are acceptable, choose a string argument from another case.
    if judge(c,wrap(name,bad),False)=='correct':
        for cc in cs[:24]:
            for k,alts in cc[4].items():
                if cc[2][cc[3]]['properties'][k]['type']=='string':
                    b={a:v[0] for a,v in cc[4].items()};b[k]='unlikely_x138_control'
                    controls['wrong_value']=judge(cc,wrap(cc[3],b),False)!='correct';break
            if 'wrong_value' in controls:break
    else:controls['wrong_value']=True
    for kind in ('wrong_id','altered_metric'):
        mock=copy.deepcopy(receipts[0])
        if kind=='wrong_id':mock['rows'][0]['id']='invalid-id'
        else:mock['stats']['relevant']['correct']=999
        try:audit(cs,eligible,mock);controls[kind]=False
        except AssertionError:controls[kind]=True
    assert len(controls)==6 and all(controls.values())
    general_correct=stats[0]['relevant'].get('correct',0);s=stats[1];correct=s['relevant'].get('correct',0)
    wrong=sum(s['relevant'].get(k,0) for k in ('wrong_name_valid','wrong_args_valid'))+s['irrelevant'].get('irrelevant_valid',0)
    result=dict(eligible=eligible,stats=dict(general=stats[0],specialist=s),gates=dict(improvement=correct-general_correct>=5,coverage=correct>=12,wrong_valid=wrong<=1),controls=controls,timing=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    out.mkdir(exist_ok=True,parents=True);(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','prior1','prior2','general','special','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.prior1,a.prior2,a.general,a.special,a.out)
