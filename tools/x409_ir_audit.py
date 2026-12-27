"""Independent fixture generator/oracle for X409; no Rust implementation import."""
import itertools, json, pathlib, random, re, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
FIX=ROOT/'runtime/verified/fixtures'
# Expected port labels independently transcribed from frozen workflow contract.
SPEC={
 'observe':('', 'obs',1),'retrieve':('obs','evid',1),'propose':('obs evid','proposal',0),
 'decide':('proposal','decision',0),'verify':('decision evid','check',0),
 'request_approval':('check','approval_obs',1),'execute':('check approval_obs','attempt',1),
 'reconcile':('attempt','receipt_obs',1),'commit':('receipt_obs','commit',1),
 'wait':('decision','hold',0),'terminate':('commit|hold','terminal',0),
}
def cases():
    for name in ('onboarding','hold'):
        hdr,*rows=(FIX/f'{name}.ir').read_text().splitlines()
        def emit(label, h=hdr, rs=rows):
            return (f'{name}/{label}', '\n'.join([h,*rs])+'\n')
        yield emit('base')
        rng=random.Random(409)
        for i in range(24):
            rs=rows.copy();rng.shuffle(rs);yield emit(f'perm/{i}',rs=rs)
        ids=[r.split()[1] for r in rows]
        for i,row in enumerate(rows):
            words=row.split()
            for j in range(3,len(words)):
                for repl in ids+['missing']:
                    w=words.copy();w[j]=repl
                    rs=rows.copy();rs[i]=' '.join(w)
                    yield emit(f'edge/{i}/{j}/{repl}',rs=rs)
                rs=rows.copy();rs[i]=' '.join(words[:j]+words[j+1:])
                yield emit(f'remove/{i}/{j}',rs=rs)
            rs=rows.copy();rs[i]+=' a';yield emit(f'extra/{i}',rs=rs)
        for label,idx,val in [('version',1,'2'),('tenant',2,'?'),('scope',3,'!'),('task',4,'*'),('revision',5,'0'),('steps',6,'1'),('calls',7,'0'),('cost',8,'0'),('overflow',8,str(2**64)),('signed',8,'+1')]:
            h=hdr.split();h[idx]=val;yield emit(label,h=' '.join(h))
        for label,rs in [('duplicate',rows+[rows[0]]),('unknown',['node a nonsense']+rows[1:]),('disconnected',rows+['node zz observe']),('self',['node a retrieve a']+rows[1:]),('cycle',['node a retrieve b']+rows[1:]),('two_terminals',rows+['node zz terminate '+ids[-2]]),('no_terminal',rows[:-1]),('oversized',rows+[' '*17000]),('bad_id',rows+['node bad! observe']),('many_nodes',rows+[f'node z{i} observe' for i in range(65)])]:
            yield emit(label,rs=rs)
        yield emit('unknown_header',h=hdr+' extra')
        yield emit('missing_header',h='')
def oracle(raw,typed):
    if len(raw.encode())>16384:return False
    lines=raw.splitlines()
    if not lines:return False
    h=lines[0].split()
    if len(h)!=9 or h[:2]!=['workflow','1']:return False
    ident=lambda s:bool(re.fullmatch('[A-Za-z0-9_-]{1,32}',s))
    if not all(map(ident,h[2:5])):return False
    if any(not re.fullmatch('[0-9]+',x) for x in h[5:]):return False
    rev,steps,calls,cost=map(int,h[5:])
    if max(rev,steps,calls,cost)>=2**64 or min(rev,steps,cost)==0:return False
    nodes={}
    for ln in lines[1:]:
        w=ln.split()
        if len(w)<3 or w[0]!='node' or w[1] in nodes or w[2] not in SPEC or not all(map(ident,w[1:2]+w[3:])):return False
        nodes[w[1]]=(w[2],w[3:])
    if len(nodes)>min(64,steps) or sum(SPEC[op][2] for op,_ in nodes.values())>calls:return False
    terminal=[n for n,(op,_) in nodes.items() if op=='terminate']
    if len(terminal)!=1:return False
    done=set();visiting=set()
    def visit(n):
        if n in done:return True
        if n in visiting or n not in nodes:return False
        visiting.add(n)
        op,deps=nodes[n];ports=SPEC[op][0].split()
        if len(ports)!=len(deps):return False
        for p,d in zip(ports,deps):
            if not visit(d):return False
            if typed and SPEC[nodes[d][0]][1] not in p.split('|'):return False
        visiting.remove(n);done.add(n);return True
    return visit(terminal[0]) and done==set(nodes)
def audit(rows):
    expected=dict(cases())
    assert len(rows)==len(expected) and {r['id'] for r in rows}==set(expected)
    orders={};mismatch=0;typed_n=0;base_n=0
    for r in rows:
        s=expected[r['id']];t=oracle(s,True);b=oracle(s,False)
        assert r['typed'] is t and r['baseline'] is b, r
        mismatch+=b and not t;typed_n+=t;base_n+=b
        if '/base' in r['id'] or '/perm/' in r['id']:
            assert t
        if t:
            nodes={w[1]:w[3:] for w in (ln.split() for ln in s.splitlines()[1:])}
            order=r['detail'].split(',')
            assert sorted(order)==sorted(nodes)
            seen=set()
            for n in order:
                assert set(nodes[n])<=seen
                # verify lexical tie-break directly, not by reproducing algorithm.
                assert n==min(k for k in nodes if k not in seen and set(nodes[k])<=seen)
                seen.add(n)
            if '/base' in r['id'] or '/perm/' in r['id']:
                name=r['id'].split('/')[0]
                assert orders.setdefault(name,order)==order
    assert mismatch>0
    return {'cases':len(rows),'typed_accepted':typed_n,'baseline_accepted':base_n,'invalid_types_accepted_by_baseline':mismatch,'valid_base_and_permutations':50}
if __name__=='__main__':
    if sys.argv[1]=='run':
        with open(sys.argv[3],'w') as f:
            for name,raw in cases():
                p=subprocess.run([sys.argv[2],'validate'],input=raw,text=True,capture_output=True,check=True,timeout=2)
                t,b,detail=p.stdout.strip().split('\t')
                assert t in ('true','false') and b in ('true','false')
                f.write(json.dumps(dict(id=name,typed=t=='true',baseline=b=='true',detail=detail))+'\n')
    else:
        rows=[json.loads(l) for l in open(sys.argv[2])]
        stats=audit(rows); failures=0
        for key,val in [('typed',False),('baseline',False),('detail','j,a')]:
            altered=[r.copy() for r in rows];altered[0][key]=val
            try:audit(altered)
            except AssertionError:failures+=1
        assert failures==3
        stats.update(corruptions_rejected=failures,gates_passed=6)
        print(json.dumps(stats))
