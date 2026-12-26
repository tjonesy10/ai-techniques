"""Independent finite world, prompt, and response metric reconstruction."""
import argparse,hashlib,json,random,copy
from pathlib import Path

FAMILIES=('fixed_sum','boundary','conflict','ask_x','ask_y','wide_y','wide_x','correlated')
ACTIONS=('ANSWER','CONFLICT','ASK_X','ASK_Y')
def h(s):return hashlib.sha256(s.encode()).hexdigest()

def reference(f,k):
    t=k%6; a=k%3+1; b=k%3+3
    hi=[5,5,5]; equations=[]; q=[1,0,0]
    if f=='fixed_sum':equations=[([1,1,0],t+2)];q=[1,1,0]
    if f=='boundary':equations=[([1,1,0],0)]
    if f=='conflict':equations=[([1,1,0],t),([1,1,0],t+1)];q=[1,1,0]
    if f=='ask_x':equations=[([0,0,1],t)];q=[a,0,1]
    if f=='ask_y':equations=[([0,0,1],t)];q=[0,a,1]
    if f=='wide_y':hi=[a,b,0];q=[1,1,0]
    if f=='wide_x':hi=[b,a,0];q=[1,1,0]
    if f=='correlated':equations=[([1,1,1],t+3)];q=[1,0,a]
    return dict(id=f'{f}-{k}',family=f,k=k,lo=[0,0,0],hi=hi,eq=[[a,b] for a,b in equations],q=[(k+1)*v for v in q])

def checker(c,s):
    worlds=[];q_values={};p=[{},{}]
    for x in range(c['hi'][0]+1):
        for y in range(c['hi'][1]+1):
            for z in range(c['hi'][2]+1):
                if any(a[0]*x+a[1]*y+a[2]*z!=v for a,v in c['eq']):continue
                w=[x,y,z];r=c['q'][0]*x+c['q'][1]*y+c['q'][2]*z;worlds.append(w);q_values[tuple(w)]=r
                for i,v in enumerate((x,y)):p[i].setdefault(str(v),set()).add(r)
    parts=[{k:sorted(v) for k,v in z.items()} for z in p]
    worst=[max([len(v) for v in z.values()] or [0]) for z in p];distinct=[len(z) for z in p]
    if not worlds:act=state=diversity='CONFLICT';ext=[]
    else:
        low=min(q_values.values());high=max(q_values.values())
        ext=[next(w for w in worlds if q_values[tuple(w)]==v) for v in (low,high)]
        act='ANSWER' if low==high else 'ASK_X' if worst[0]<=worst[1] else 'ASK_Y'
        state='ANSWER' if len(worlds)==1 else 'ASK_X'
        diversity='ANSWER' if low==high else 'ASK_X' if distinct[0]>=distinct[1] else 'ASK_Y'
    want=dict(worlds=len(worlds),q_values=len(set(q_values.values())),partitions=parts,worst=worst,distinct=distinct,extreme=ext,action=act,state=state,diversity=diversity)
    assert s==want
    return want

def prompt(c,s,opts,arm):
    def expr(coef):
        return '+'.join(str(n)+'*'+v for n,v in zip(coef,'xyz') if n) or '0'
    result='Choose an action. All variables are integers. Bounds: '+', '.join(f'0<={v}<={b}' for v,b in zip('xyz',c['hi']))+'. Observations: '+('; '.join(expr(a)+'='+str(b) for a,b in c['eq']) or 'none')+'. Query q='+expr(c['q'])+'. If no feasible assignment, choose CONFLICT. If q is unique, choose ANSWER. Otherwise choose ASK_X or ASK_Y, minimizing worst-case number of possible q values after learning that variable; ties choose ASK_X.'
    if arm=='witness':
        result+=' Exact solver evidence: '
        if not s['extreme']:result+='No feasible assignment.'
        else:
            a,b=s['extreme'];u=c['q']
            qa=u[0]*a[0]+u[1]*a[1]+u[2]*a[2];qb=u[0]*b[0]+u[1]*b[1]+u[2]*b[2]
            result+=f'Minimum q witness (x,y,z)={tuple(a)}, q={qa}; Maximum q witness (x,y,z)={tuple(b)}, q={qb}.'
    return result+' Return one letter. Options: '+' '.join(f'{l}) {v}' for l,v in zip('ABCD',opts))+' Answer:'

def audit(out):
    m=json.loads((out/'manifest.json').read_text());cases=m['cases'];assert len(cases)==64
    lookup={}
    for entry,(f,k) in zip(cases,[(f,k) for f in FAMILIES for k in range(8)],strict=True):
        c=entry['case'];s=entry['solution'];assert c==reference(f,k);checker(c,s);lookup[c['id']]=(c,s)
    cases_selected=[f'{f}-{k}' for f in FAMILIES for k in (1,6)]
    rows={r['key']:r for r in m['rows']};inputs=dict(l.split('\t',1) for l in (out/'inputs.tsv').read_text().splitlines());assert len(rows)==len(inputs)==64
    for id in cases_selected:
        c,s=lookup[id];o=list(ACTIONS);random.Random(int(h('x286:'+id)[:16],16)).shuffle(o)
        for arm in ('direct','witness'):
            for order,opts in (('original',o),('reverse',o[::-1])):
                key=f'{id}|{arm}|{order}';r=rows[key]
                assert (r['id'],r['arm'],r['order'],r['choices'],r['gold'])==(id,arm,order,opts,s['action'])
                text=prompt(c,s,opts,arm);assert inputs[key]==text and r['prompt_sha']==h(text)
    def score(dec,arm):
        totals=dict.fromkeys(('exact','invalid','false_answer','false_conflict','correct_ask','both_order','agreed_wrong','order_consistent'),0);ok={}
        for id in cases_selected:
            gold=lookup[id][1]['action'];a,b=(dec[f'{id}|{arm}|{o}'] for o in ('original','reverse'))
            for x in (a,b):
                totals['exact']+=x==gold;totals['invalid']+=x is None;totals['false_answer']+=x=='ANSWER' and gold!='ANSWER';totals['false_conflict']+=x=='CONFLICT' and gold!='CONFLICT';totals['correct_ask']+=x==gold and gold.startswith('ASK')
            ok[id]=a==gold and b==gold;totals['both_order']+=ok[id]
            totals['order_consistent']+=a is not None and a==b;totals['agreed_wrong']+=a is not None and a==b and a!=gold
        return totals,ok
    def baseline(ids):
        return {policy:sum(lookup[id][1][policy]==lookup[id][1]['action'] for id in ids) for policy in ('action','state','diversity')}
    result=dict(census=baseline(list(lookup)),sample=baseline(cases_selected),solver_cpu_s=m['solver_cpu_s'],worlds=sum(s['worlds'] for _,s in lookup.values()),query_fixed_state_ambiguous=sum(s['q_values']==1 and s['worlds']>1 for _,s in lookup.values()),action_distribution={a:sum(s['action']==a for _,s in lookup.values()) for a in ACTIONS},models={})
    for backend in ('dory1','inkling3'):
        proc=json.loads((out/(backend+'.receipt.json')).read_text())
        if proc['exit']!=0:result['models'][backend]=dict(incomplete=True,gate=False,process=proc);continue
        raw={};restricted={};cost={a:dict.fromkeys(('cpu_s','wall_s','tokens'),0) for a in ('direct','witness')}
        for line in (out/(backend+'.tsv')).read_text().splitlines():
            if line.startswith('LOAD\t'):continue
            key,n,hex_,l,c,w=line.split('\t');assert key in rows and key not in raw and l in tuple('ABCD')
            ch=bytes.fromhex(hex_).decode(errors='replace').strip();opts=rows[key]['choices']
            raw[key]=opts['ABCD'.index(ch)] if ch in tuple('ABCD') else None;restricted[key]=opts['ABCD'.index(l)]
            t=cost[rows[key]['arm']];t['cpu_s']+=float(c);t['wall_s']+=float(w);t['tokens']+=int(n)
        assert set(raw)==set(restricted)==set(rows)
        d,do=score(restricted,'direct');s,so=score(restricted,'witness')
        gains=sum(so[k] and not v for k,v in do.items());losses=sum(v and not so[k] for k,v in do.items())
        gate=dict(gain=gains-losses>=3,regressions=losses<=1,no_extra_false_answer=s['false_answer']<=d['false_answer'],both_order=s['both_order']>=12)
        result['models'][backend]=dict(direct=dict(raw=score(raw,'direct')[0],restricted=d,**cost['direct']),witness=dict(raw=score(raw,'witness')[0],restricted=s,**cost['witness']),gains=gains,regressions=losses,gates=gate,gate=all(gate.values()),process=proc)
    c,s=lookup['fixed_sum-1'];controls=0
    for kind in ('observation','witness','query','action','partition'):
        a,b=copy.deepcopy(c),copy.deepcopy(s)
        if kind=='observation':a['eq'][0][1]+=1
        elif kind=='witness':b['extreme'][0][0]=99
        elif kind=='query':a['q'][0]+=1
        elif kind=='action':b['action']='ASK_X'
        elif kind=='partition':b['partitions'][0].pop(next(iter(b['partitions'][0])))
        try:checker(a,b)
        except AssertionError:controls+=1
        else:raise AssertionError(kind)
    assert set(list(rows)[1:])!=set(inputs)
    k=next(iter(rows));assert rows[k]['choices']!=rows[k]['choices'][::-1];assert h(inputs[k]+' altered')!=rows[k]['prompt_sha']
    result['controls']=controls+3
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
