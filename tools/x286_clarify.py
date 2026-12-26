"""Possible-world clarification utility and actual small-model probe."""
import argparse,hashlib,itertools,json,random,time
from pathlib import Path
from tools.x272_openbook_probe import run

ACTIONS=('ANSWER','CONFLICT','ASK_X','ASK_Y')
FAMILIES=('fixed_sum','boundary','conflict','ask_x','ask_y','wide_y','wide_x','correlated')

def h(s):return hashlib.sha256(s.encode()).hexdigest()

def fixture(f,k):
    a=1+k%3;b=3+k%3;n=k%6
    lo=[0,0,0];hi=[5,5,5];eq=[];q=[1,0,0]
    if f=='fixed_sum':eq=[([1,1,0],n+2)];q=[1,1,0]
    elif f=='boundary':eq=[([1,1,0],0)];q=[1,0,0]
    elif f=='conflict':eq=[([1,1,0],n),([1,1,0],n+1)];q=[1,1,0]
    elif f=='ask_x':eq=[([0,0,1],n)];q=[a,0,1]
    elif f=='ask_y':eq=[([0,0,1],n)];q=[0,a,1]
    elif f=='wide_y':hi=[a,b,0];q=[1,1,0]
    elif f=='wide_x':hi=[b,a,0];q=[1,1,0]
    elif f=='correlated':eq=[([1,1,1],n+3)];q=[1,0,a]
    else:raise ValueError(f)
    return dict(id=f+'-'+str(k),family=f,k=k,lo=lo,hi=hi,eq=eq,q=[(k+1)*v for v in q])

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))

def solve(c):
    worlds=[w for w in itertools.product(*(range(l,r+1) for l,r in zip(c['lo'],c['hi']))) if all(dot(a,w)==b for a,b in c['eq'])]
    values={dot(c['q'],w) for w in worlds}
    partitions=[{} for _ in (0,1)]
    for w in worlds:
        for i in (0,1):partitions[i].setdefault(w[i],set()).add(dot(c['q'],w))
    worst=[max((len(s) for s in p.values()),default=0) for p in partitions]
    unique=[len(p) for p in partitions]
    if not worlds:gold='CONFLICT';state='CONFLICT';entropy='CONFLICT';ext=[]
    else:
        gold='ANSWER' if len(values)==1 else ['ASK_X','ASK_Y'][int(worst[1]<worst[0])]
        state='ANSWER' if len(worlds)==1 else 'ASK_X'
        entropy='ANSWER' if len(values)==1 else ['ASK_X','ASK_Y'][int(unique[1]>unique[0])]
        mn=min(worlds,key=lambda w:(dot(c['q'],w),w));mx=min(worlds,key=lambda w:(-dot(c['q'],w),w))
        ext=[list(mn),list(mx)]
    return dict(worlds=len(worlds),q_values=len(values),partitions=[{str(k):sorted(v) for k,v in p.items()} for p in partitions],worst=worst,distinct=unique,extreme=ext,action=gold,state=state,diversity=entropy)

def options(id):
    a=list(ACTIONS);random.Random(int(h('x286:'+id)[:16],16)).shuffle(a);return a

def expression(v):return '+'.join(f'{x}*{n}' for x,n in zip(v,'xyz') if x) or '0'

def render(c,solution,o,evidence):
    p='Choose an action. All variables are integers. Bounds: '+', '.join(f'{l}<={v}<={r}' for v,l,r in zip('xyz',c['lo'],c['hi']))+'. Observations: '+('; '.join(expression(a)+'='+str(b) for a,b in c['eq']) or 'none')+'. Query q='+expression(c['q'])+'. If no feasible assignment, choose CONFLICT. If q is unique, choose ANSWER. Otherwise choose ASK_X or ASK_Y, minimizing worst-case number of possible q values after learning that variable; ties choose ASK_X.'
    if evidence:
        p+=' Exact solver evidence: '
        if not solution['extreme']:p+='No feasible assignment.'
        else:
            p+='; '.join(f'{name} q witness (x,y,z)={tuple(w)}, q={dot(c["q"],w)}' for name,w in zip(('Minimum','Maximum'),solution['extreme']))+'.'
    p+=' Return one letter. Options: '+' '.join(f'{l}) {v}' for l,v in zip('ABCD',o))+' Answer:'
    return p

def prepare(out):
    cases=[];rows=[];inputs=[];cpu=0
    for f in FAMILIES:
        for k in range(8):
            c=fixture(f,k);t=time.process_time();s=solve(c);cpu+=time.process_time()-t
            cases.append(dict(case=c,solution=s))
            if k not in (1,6):continue
            o=options(c['id'])
            for arm,evidence in [('direct',False),('witness',True)]:
                for order,opts in [('original',o),('reverse',o[::-1])]:
                    p=render(c,s,opts,evidence);key=f"{c['id']}|{arm}|{order}"
                    rows.append(dict(key=key,id=c['id'],arm=arm,order=order,choices=opts,gold=s['action'],prompt_sha=h(p)))
                    inputs.append(key+'\t'+p)
    assert len(cases)==64 and len(rows)==64
    out.mkdir(parents=True,exist_ok=True);(out/'manifest.json').write_text(json.dumps(dict(cases=cases,rows=rows,solver_cpu_s=cpu),indent=2)+'\n');(out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.output)
    for backend in ('dory1','inkling3'):print('exit',run(a.workspace,a.output,backend),flush=True)
