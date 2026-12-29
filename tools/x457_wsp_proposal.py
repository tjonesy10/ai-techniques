"""Frozen authored text-to-transition development tasks; no target in prompts."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import time
import numpy as np
from runtime.wsp_sequence import Program, compile_program, rollout
from runtime.wsp_patch import Edit, Patch, snapshot, apply

# (state labels, symbol labels, requirement, independent desired changes)
CASES = [
 (("idle","queued","done"),("submit","finish","reset"),"In idle, on submit, go to queued.",[(0,0,1)]),
 (("cold","warm","hot"),("heat","cool","wait"),"In hot, on cool, go to warm. In warm, on cool, go to cold.",[(2,1,1),(1,1,0)]),
 (("draft","review","published"),("send","accept","reject"),"In review, on accept, go to published.",[(1,1,2)]),
 (("empty","partial","full"),("add","remove","inspect"),"In partial, on add, go to full. In full, on remove, go to partial.",[(1,0,2),(2,1,1)]),
 (("ready","running","paused"),("start","pause","resume"),"Starting a ready task should make it run. Resuming a paused task should also make it run.",[(0,0,1),(2,2,1)]),
 (("open","closed","locked"),("push","lock","unlock"),"A closed door should become locked if the lock event arrives. An unlock event should take a locked door back to closed.",[(1,1,2),(2,2,1)]),
 (("unread","reading","archived"),("view","archive","restore"),"Viewing the unread item should put it in the reading state, not archive it.",[(0,0,1)]),
 (("pending","approved","declined"),("check","yes","no"),"A pending request that receives yes is approved; one that receives no is declined.",[(0,1,1),(0,2,2)]),
 (("ready","running","paused"),("start","pause","resume"),"On start from ready, enter running if the previous three events were starts, otherwise enter paused. Do not add states.",None),
 (("draft","review","published"),("send","accept","reject"),"In review, on accept, go to published. In review, on accept, go to draft. Both are mandatory.",None),
 (("open","closed","locked"),("push","lock","unlock"),"When the door is closed, a new paint event should make it red. No additional symbols or states allowed.",None),
 (("idle","queued","done"),("submit","finish","reset"),"Make submit behave more appropriately; the target state and affected source state are unspecified.",None),
]
GRAMMAR = r'''root ::= "{" ws "\"edits\"" ws ":" ws "[" ws (edit (ws "," ws edit)?)? ws "]" ws "}"
edit ::= "[" ws digit ws "," ws digit ws "," ws digit ws "]"
digit ::= [0-2]
ws ::= [ \t\n]*'''

def digest(b):return hashlib.sha256(b).hexdigest()

def manifest():
    r=random.Random(4572026); rows=[]
    for i,(states,syms,text,edits) in enumerate(CASES):
        table=[[r.randrange(3) for _ in range(3)] for _ in range(3)]
        for a,b,c in edits or []:
            if table[a][b]==c:table[a][b]=(c+1)%3
        prompt=("Edit a deterministic state machine. Each row is a current state; each column is an event. "
                "Use only existing states and events. Return a JSON object with edits as a list of [state index, event index, new state index]. "
                "Use only changed cells, preserve everything else. If ambiguous, contradictory or impossible, return {\"edits\":[]}. "
                "State indices: "+", ".join(f"{j}={x}" for j,x in enumerate(states))+
                ". Event indices: "+", ".join(f"{j}={x}" for j,x in enumerate(syms))+
                ". Existing rows: "+json.dumps(table)+". Requirement: "+text+"\nJSON:")
        rows.append(dict(id=f"P{i:02d}",states=states,symbols=syms,text=text,table=table,expected=edits,
                         prompt=prompt,prompt_sha256=digest(prompt.encode())))
    return rows

def prepare(folder):
    folder.mkdir(parents=True,exist_ok=True)
    cases=manifest()
    (folder/'manifest.json').write_text(json.dumps(cases,indent=2)+'\n')
    (folder/'inputs.tsv').write_text(''.join(x['id']+'\t'+x['prompt'].encode().hex()+'\t'+GRAMMAR.encode().hex()+'\n' for x in cases))

def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    try:
        x=json.loads(raw,object_pairs_hook=unique)
        if type(x)!=dict or set(x)!={'edits'} or type(x['edits'])!=list or len(x['edits'])>2:return None
        e=x['edits']
        if any(type(z)!=list or len(z)!=3 or any(type(v)!=int or not 0<=v<3 for v in z) for z in e):return None
        if len({tuple(z[:2]) for z in e})!=len(e):return None
        return e
    except (ValueError,TypeError):return None

def literal(case):
    # Conservative parser for the explicit grammar only; unknown sentences hold.
    pieces=re.findall(r'In (\w+), on (\w+), go to (\w+)\.',case['text'])
    if not pieces or ' '.join(f'In {s}, on {e}, go to {n}.' for s,e,n in pieces)!=case['text']:return []
    try:
        out=[[case['states'].index(s),case['symbols'].index(e),case['states'].index(n)] for s,e,n in pieces]
    except ValueError:return []
    return out if len({tuple(x[:2]) for x in out})==len(out) else []

def assess(case,edits):
    p=Program(tuple(tuple(x) for x in case['table']),0,8)
    w=snapshot(p,np.float32)
    wanted=case['expected']
    target=None if wanted is None else [list(x) for x in case['table']]
    if target is not None:
        for s,a,n in wanted:target[s][a]=n
    structural=False; exact=False; traces=0; transitioned=False; trace_hashes=[]
    if edits==[]:
        exact=wanted is None
    elif edits is not None:
        try:
            patch=Patch(w.identity(),tuple(Edit(s,a,p.table[s][a],n) for s,a,n in edits))
            candidate=apply(w,patch);structural=True
            exact=target is not None and [list(x) for x in candidate.program.table]==target
            # Separate semantic gate, trusted reference, never execute rejected candidates.
            if exact:
                for s in range(3):
                    for a in range(4):
                        seq=() if a==3 else (a,)
                        tr,_=rollout(candidate.weights,s,seq,1)
                        expected=[int(j==(s if a==3 else target[s][a])) for j in range(3)]+[int(j==(0 if a==3 else 1)) for j in range(9)]+[int(a==3)]
                        if not np.array_equal(tr[-1],expected):raise AssertionError('numeric trace')
                        trace_hashes.append(digest(tr.tobytes()));traces+=1
                # Transfer on fresh sequence from independent seed keyed by case.
                r=random.Random(8100+int(case['id'][1:]));seq=tuple(r.randrange(3) for _ in range(8))
                tr,_=rollout(candidate.weights,0,seq,18)
                st=0
                for i in range(19):
                    pos=min(i,8)
                    expected=[int(j==st) for j in range(3)]+[int(j==pos) for j in range(9)]+[int(i>8)]
                    if not np.array_equal(tr[i],expected):raise AssertionError('sequence trace')
                    if i<8:st=target[st][seq[i]]
                trace_hashes.append(digest(tr.tobytes()));traces+=1;transitioned=True
        except ValueError:pass
    return dict(exact=exact,structural=structural,wrong_structural=structural and not exact,transitioned=transitioned,traces=traces,trace_hashes=trace_hashes)

def main(folder):
    cases=manifest()
    data=[];metrics={}
    for arm in ('one','two','literal','typed'):
        rows=[];load=None
        if arm in ('one','two'):
            lines=(folder/(arm+'.tsv')).read_text().splitlines()
            assert lines[0].startswith('LOAD\t')
            load=list(map(float,lines[0].split('\t')[1:]))
            logs={x.split('\t')[0]:x.split('\t')[1:] for x in lines[1:]}
            assert len(logs)==len(lines)-1==len(cases)
        for c in cases:
            t=time.process_time()
            if arm in ('one','two'):
                inp,hexout,out,stop,cpu,wall=logs.pop(c['id'])
                raw=bytes.fromhex(hexout).decode('utf8','replace');edits=parse(raw)
                cpu=float(cpu);wall=float(wall);inp=int(inp);out=int(out)
            else:
                edits=literal(c) if arm=='literal' else [list(x) for x in c['expected'] or []]
                cpu=time.process_time()-t;wall=0;inp=out=0;stop='local';raw=json.dumps({'edits':edits})
            t=time.process_time();result=assess(c,edits);verify=time.process_time()-t
            rows.append(dict(id=c['id'],arm=arm,raw=raw,edits=edits,**result,cpu_s=cpu,wall_s=wall,verify_cpu_s=verify,input_tokens=inp,output_tokens=out,stop=stop))
        data.extend(rows)
        metrics[arm]=dict(exact=sum(x['exact'] for x in rows),correct_repairs=sum(x['transitioned'] for x in rows),correct_holds=sum(x['exact'] and not x['transitioned'] for x in rows),wrong_structural=sum(x['wrong_structural'] for x in rows),traces=sum(x['traces'] for x in rows),cpu_s=sum(x['cpu_s'] for x in rows),verify_cpu_s=sum(x['verify_cpu_s'] for x in rows),input_tokens=sum(x['input_tokens'] for x in rows),output_tokens=sum(x['output_tokens'] for x in rows),load=load)
    controls=0
    for c in cases[:8]:
        # A valid but wrong transition in an unrelated cell must not be admitted.
        target=c['expected'];s,a=next((i,j) for i in range(3) for j in range(3) if (i,j) not in [tuple(x[:2]) for x in target])
        wrong=[[s,a,(c['table'][s][a]+1)%3]]
        x=assess(c,wrong)
        assert x['wrong_structural'] and not x['transitioned'];controls+=1
    for raw in ('{"edits":[[0,0,1]],"edits":[]}','{"edits":[[true,0,1]]}','{"edits":[[0,0,3]]}','{"edits":[[0,0,1],[0,0,2]]}','{"edits":[[0,0,1]]}x'):
        assert parse(raw) is None;controls+=1
    metrics['controls']=controls
    one,two,lex=metrics['one'],metrics['two'],metrics['literal']
    metrics['gates']=dict(cohort=len(data)==48,depth_improves=two['exact']>=one['exact']+2,beats_literal=two['exact']>lex['exact'],repairs=two['correct_repairs']>=6,holds=two['correct_holds']==4,verification=controls==13 and all(x['traces']==13*x['correct_repairs'] for x in (one,two,lex,metrics['typed'])),cpu_per_correct=two['exact']>0 and one['exact']>0 and (two['cpu_s']+two['verify_cpu_s'])/two['exact']<=(one['cpu_s']+one['verify_cpu_s'])/one['exact'])
    (folder/'score.json').write_text(json.dumps(dict(rows=data,metrics=metrics),indent=2)+'\n')
    print(json.dumps(metrics,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','score']);p.add_argument('folder',type=Path);a=p.parse_args();(prepare if a.action=='prepare' else main)(a.folder)
