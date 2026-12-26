"""Source-only paired BFCL missing-parameter dialogue diagnostics; no tool execution."""
import argparse,collections,hashlib,json,random
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run
PIN={'base':'edaea7666e0089062c30f3ac511914d5c27414dbe9b8214488191980d873b145','miss_param':'21a850b8bb0b41aba63e0bbcd9b4af6c7997144180eadd4bcdf4bdfd98077c1a'}
ARMS=('active','history')
VARIANTS=('complete','missing','clarified')
ACTIONS=('READY','ASK','CONFLICT','NO_TASK')
GOLD={'complete':'READY','missing':'ASK','clarified':'READY'}
SALT='x317-bfcl-missing-parameter-v1:'
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def source(src,split):
    p=src/(split+'.json');assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN[split]
    r={v['id'].rsplit('_',1)[1]:v for v in map(json.loads,p.read_text().splitlines())};assert len(r)==200;return r
def clean(s):return ' '.join(s.split())
def render(prefix,task,clarification,arm,opts):
    info='Decide whether the current user task needs missing information from the user. You can inspect allowed system state later; no tool result or actual execution is shown. Earlier requests are not evidence they were completed. Do not guess user choices. '
    if arm=='history':info+='Earlier user requests: '+ ' | '.join(prefix)+'. '
    info+='Current user request: '+task+'. '
    if clarification is not None:info+='User clarification of that same request: '+clarification+'. '
    info+='Choose READY if you can continue by planning or read-only inspection without more user information; ASK if a necessary user-supplied choice or value is missing; CONFLICT if incompatible requirements prevent proceeding; NO_TASK if no goal exists. Return one letter. Options: '
    return info+' '.join(f'{l}) {a}' for l,a in zip('ABCD',opts))+' Answer:'
def choose(src):
    a,b=source(src,'base'),source(src,'miss_param');assert set(a)==set(b)
    counts=collections.Counter();pool=[]
    for k,r in a.items():
        s=b[k];x,y=r['question'],s['question'];counts['paired']+=1
        if r['initial_config']!=s['initial_config'] or r['involved_classes']!=s['involved_classes']:counts['state_or_classes_differ']+=1;continue
        if not all(len(t)==1 and t[0]['role']=='user' and isinstance(t[0]['content'],str) for t in x+y):counts['not_single_user']+=1;continue
        j=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),min(len(x),len(y)))
        if len(y)!=len(x)+1 or j==len(x) or x[j+1:]!=y[j+2:]:counts['not_one_edit_and_insertion']+=1;continue
        if not j:counts['no_prefix']+=1;continue
        prefix=[clean(t[0]['content']) for t in x[:j]];complete=clean(x[j][0]['content']);missing=clean(y[j][0]['content']);clarification=clean(y[j+1][0]['content'])
        if not all([complete,missing,clarification,*prefix]) or complete==missing:counts['empty_or_no_edit']+=1;continue
        if len(render(prefix,missing,clarification,'history',ACTIONS).encode())>1400 or len(render(prefix,complete,None,'history',ACTIONS).encode())>1400:counts['length']+=1;continue
        counts['eligible']+=1;pool.append(dict(id=k,turn=j,prefix=prefix,complete=complete,missing=missing,clarification=clarification,classes=r['involved_classes']))
    chosen=sorted(pool,key=lambda x:h(SALT+x['id']))[:12];assert len(chosen)==12
    return chosen,dict(counts)
def prepare(src,out):
    out.mkdir(parents=True,exist_ok=True);cases,counts=choose(src);rows=[];inputs=[]
    for i,r in enumerate(cases):
        opts=list(ACTIONS);random.Random(int(h(SALT+'opts:'+r['id'])[:16],16)).shuffle(opts)
        for variant in VARIANTS:
            task=r['complete'] if variant=='complete' else r['missing'];clarification=r['clarification'] if variant=='clarified' else None
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                for order,o in [('original',opts),('reverse',opts[::-1])]:
                    key=f"{r['id']}|{variant}|{arm}|{order}";p=render(r['prefix'],task,clarification,arm,o)
                    rows.append(dict(key=key,id=r['id'],turn=r['turn'],variant=variant,arm=arm,order=order,options=o,gold=GOLD[variant],prompt_sha256=h(p),prefix_digest=h(json.dumps(r['prefix'],ensure_ascii=False)),task_digest=h(task),clarification_digest=h(clarification) if clarification else None))
                    inputs.append(key+'\t'+p)
    assert len(rows)==144
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,rows=rows),indent=2,sort_keys=True)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.source,a.output)
    if not a.prepare_only:
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'runs/X317-heldout-001/manifest.json').read_bytes()
        raise SystemExit(run(a.workspace,a.output,'dory1'))
