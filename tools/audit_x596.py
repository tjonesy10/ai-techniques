"""Mechanical independent receipt and typed proposal checks, not semantic grading."""
import copy,hashlib,json,math,sys
from pathlib import Path
from tools.x596_dory_proposals import ROOT, M_SHA, WEIGHT, REV
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate')
        d[k]=v
    return d
def valid_json(h,stop):
    try:
        s=bytes.fromhex(h).decode()
        r=json.loads(s,object_pairs_hook=unique)
        json.dumps(r,allow_nan=False)
        return r if isinstance(r,dict) and r and stop in ('brace','eog') else None
    except (ValueError,UnicodeError,RecursionError):return None
def check(pred,typed,source,folder):
    def require(cond,msg):
        if not cond:raise ValueError(msg)
    require(hash_bytes((ROOT/'runs/X595-dev-001/manifest.json').read_bytes())==M_SHA,'manifest')
    admitted={r['scene_id']:r for r in source['items'] if r['admitted']}
    inputs=pred['inputs'];require(inputs['manifest_sha256']==M_SHA,'input manifest')
    ix={r['scene_id']:r for r in inputs['items']}
    require(len(ix)==len(inputs['items'])==5 and set(ix)==set(admitted),'scope')
    for sid,x in ix.items():
        require(x['input_sha256']==admitted[sid]['input_sha256'] and x['task_id']==admitted[sid]['task_id'] and x['variant']==admitted[sid]['variant'],'input identity')
    require(pred['all_hold']==list(ix),'control')
    # Regenerate prompt bindings from raw local inputs (not published corpus prose).
    if (folder/'inputs.tsv').exists():
        tsv=(folder/'inputs.tsv').read_bytes()
        require(hash_bytes(tsv)==inputs['tsv_sha256'],'prompt file')
        lines=tsv.decode().splitlines()
        require(len(lines)==5,'prompt count')
        for line,item in zip(lines,inputs['items']):
            sid,h=line.split('\t');blob=bytes.fromhex(h)
            prefix=b'Return exactly one JSON object matching response_schema, or {} if you cannot determine the answer. Use only the provided causal story, schema and inputs. No explanation.\n'
            suffix=b'\nJSON:'
            require(sid==item['scene_id'] and blob.startswith(prefix) and blob.endswith(suffix),'prompt scope')
            require(hash_bytes(blob)==item['prompt_sha256'] and hash_bytes(blob[len(prefix):-len(suffix)])==item['input_sha256'],'prompt hash')

    ps={p['depth']:p for p in pred['processes']}
    require(len(ps)==len(pred['processes']) and set(ps)<= {1,2},'process count')
    for d,p in ps.items():
        require(p['runtime_rev']==REV and p['weight_sha256']==WEIGHT and p['input_sha256']==inputs['tsv_sha256'],'runtime')
        require(hash_bytes((folder/f'raw-{d}.tsv').read_bytes())==p['raw_sha256'],'raw digest')
        require(p['cpu_s']>=0 and p['wall_s']>=0,'resource')
    rows={(r['depth'],r['scene_id']):r for r in pred['rows']}
    require(len(rows)==len(pred['rows'])==10 and set(rows)=={(d,s) for d in (1,2) for s in ix},'rows')
    for d in (1,2):
        observed={}
        if d in ps:
            for line in (folder/f'raw-{d}.tsv').read_text().splitlines():
                f=line.split('\t')
                if f[0]=='LOAD':continue
                require(len(f)==7 and f[0] in ix and f[0] not in observed,'raw row')
                observed[f[0]]=f[1:]
            if ps[d]['exit_code']==0:require(set(observed)==set(ix),'successful completion')
        for s,x in ix.items():
            r=rows[d,s]
            require(all(r[k]==v for k,v in x.items()),'row binding')
            if s not in observed:require(r['stop']=='not_completed' and r['proposal'] is None and 'raw_hex' not in r,'missing')
            else:
                n,h,ng,stop,cpu,wall=observed[s]
                require((r['tokens'],r['raw_hex'],r['generated_tokens'],r['stop'],r['cpu_s'],r['wall_s'])==(int(n),h,int(ng),stop,float(cpu),float(wall)),'receipt values')
                require(r['proposal']==valid_json(h,stop),'parse')
    tx={r['scene_id']:r for r in typed['rows']}
    require(len(tx)==len(typed['rows'])==5 and set(tx)==set(ix),'typed scope')
    for s,r in tx.items():
        require(r['input_sha256']==ix[s]['input_sha256'],'typed binding')
        nodes=set(r['nodes']); require(len(nodes)==len(r['nodes']),'nodes')
        edges={(e['source'],e['target']) for e in r['edges']}
        require(len(edges)==len(r['edges']) and all(a in nodes and b in nodes and a!=b for a,b in edges) and all(e['story_line']>=1 for e in r['edges']),'edges')
        remaining=set(nodes)
        while remaining:
            v={n for n in remaining if not any(a in remaining and b==n for a,b in edges)}
            require(bool(v),'cycle');remaining-=v
        require(r['operational'] in ('HOLD','CONCEPTUAL_ONLY'),'operational')
        if r['query'] is None:
            require({frozenset((x['a'],x['b'])) for x in r['proposal']['skeleton_edges']}=={frozenset(e) for e in edges},'sketch')
        else:require(len(r['query'])==2 and set(r['query'])<=nodes,'query')
    return dict(rows=len(rows),attempted=sum(r['stop']!='not_completed' for r in rows.values()),nonempty=sum(r['proposal'] is not None for r in rows.values()),typed=len(tx),processes=len(ps))
def audit(folder):
    p=json.loads((folder/'proposals.json').read_text());t=json.loads((folder/'typed.json').read_text());s=json.loads((ROOT/'runs/X595-dev-001/manifest.json').read_text())
    result=check(p,t,s,folder); mutations=[]
    for name in ('missing_row','wrong_scope','changed_input','wrong_hold_list','typed_cycle','wrong_typed_source','wrong_sketch','fabricated_parse'):
        a,b=copy.deepcopy(p),copy.deepcopy(t)
        if name=='missing_row':a['rows'].pop()
        elif name=='wrong_scope':a['rows'][0]['scene_id']='scene_other'
        elif name=='changed_input':a['rows'][0]['input_sha256']='0'*64
        elif name=='wrong_hold_list':a['all_hold'].pop()
        elif name=='typed_cycle':
            edge=b['rows'][0]['edges'][0];b['rows'][0]['edges'].append(dict(source=edge['target'],target=edge['source'],story_line=3))
        elif name=='wrong_typed_source':b['rows'][0]['input_sha256']='0'*64
        elif name=='wrong_sketch':next(r for r in b['rows'] if r['query'] is None)['proposal']['skeleton_edges'].pop()
        else:
            r=a['rows'][0];r['proposal']=None if r['proposal'] else {'fabricated':1}
        try:check(a,b,s,folder)
        except ValueError:mutations.append(name)
    if len(mutations)!=8:raise ValueError('mutation escaped')
    return dict(**result,rejected=mutations,semantic_grading=False)
if __name__=='__main__':
    f=Path(sys.argv[1]);print(json.dumps(audit(f),sort_keys=True,indent=2))
