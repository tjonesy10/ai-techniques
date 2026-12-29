"""Frozen synthetic variable-binding, storage and recurrence comparison."""
import collections
import gzip
import hashlib
import itertools
import json
import random
import resource
import sys
import time
from pathlib import Path
import numpy as np
from runtime.wsp_factored import Atom,Rule,compile_plan,tensor_trace,lattice,ground,indexed_trace
from runtime.wsp_relational import compile_sparse,run_sparse

def fixture(n,density,seed):
    rng=random.Random(seed)
    schema={'edge':2,'reach':2,'ban':2,'eligible':1,'inverse':2,'triangle':1,'diagonal':2,'anchor':1,'approved':1,'not_approved':1,'noise':2}
    a=lambda p,*ts:Atom(p,ts)
    r=lambda h,*b:Rule(b,h)
    rules=(
        r(a('reach','x','y'),a('edge','x','y')),
        r(a('reach','x','z'),a('reach','x','y'),a('edge','y','z')),
        r(a('inverse','y','x'),a('reach','x','y')),
        r(a('triangle','x'),a('edge','x','y'),a('edge','y','z'),a('edge','z','x')),
        r(a('diagonal','x','x'),a('triangle','x')),
        r(a('approved','x'),a('inverse',0,'x'),a('eligible','x'),a('anchor',0)),
        r(a('not_approved','x'),a('ban','x','y'),a('reach','y',0)),
        r(a('anchor',0),a('diagonal','x','x')),
    )
    # Each fixture uses a different entity permutation and predicate renaming.
    # The ground constant is still zero; preserve after permutation.
    perm=list(range(n));rng.shuffle(perm)
    pnames=list(schema);rng.shuffle(pnames)
    rename={p:'p'+str(i) for i,p in enumerate(pnames)}
    def morph(atom):
        return Atom(rename[atom.predicate],tuple(perm[t] if type(t) is int else t for t in atom.terms))
    facts={(p,tuple(perm[t] for t in ts)) for p in ('edge','ban','noise','eligible') for ts in itertools.product(range(n),repeat=schema[p]) if rng.random()<density}
    # Guaranteed long chain and a separate distractor relation; no oracle answers.
    facts|={('edge',(perm[i],perm[i+1])) for i in range(n-1)}
    facts|={('eligible',(perm[0],)),('anchor',(perm[0],)),('approved',(perm[-1],)),('not_approved',(perm[-1],))}
    return ({rename[p]:v for p,v in schema.items()},tuple(Rule(tuple(map(morph,r.body)),morph(r.head)) for r in rules),{(rename[p],ts) for p,ts in facts})

def digest(trace):
    return [hashlib.sha256(a).hexdigest() for a in trace]

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    st=time.process_time();wall=time.perf_counter();rows=[];tot=collections.defaultdict(collections.Counter)
    for n in (4,8,16,32):
        for den in (.08,.45):
            for i in range(4):
                seed=4662026+n*1000+int(den*100)*10+i
                schema,rules,facts=fixture(n,den,seed);atoms=lattice(n,schema)
                counts=tot[str(n)]
                t=time.process_time();plan=compile_plan(n,schema,rules);counts['factor_compile_cpu']+=time.process_time()-t
                t=time.process_time();tr=tensor_trace(n,schema,plan,facts);counts['factor_run_cpu']+=time.process_time()-t
                t=time.process_time();gr=ground(n,schema,rules);counts['ground_cpu']+=time.process_time()-t
                t=time.process_time();sw=compile_sparse(atoms,gr);counts['sparse_compile_cpu']+=time.process_time()-t
                t=time.process_time();sr=run_sparse(sw,atoms,facts);counts['sparse_run_cpu']+=time.process_time()-t
                assert np.all((sr==0)|(sr==1))
                assert tr==[r.astype(np.uint8).tobytes() for r in sr]
                # Indexed Python join is deliberately limited to <=8 to avoid redundant cubic scan.
                if n<=8:
                    t=time.process_time();ref=indexed_trace(n,schema,rules,facts);counts['indexed_cpu']+=time.process_time()-t
                    assert ref==tr
                row=dict(n=n,density=den,seed=seed,trace=digest(tr),factor_bytes=len(plan),state_bytes=len(atoms),sparse_bytes=sw.nbytes,grounded_rules=len(gr),interventions={})
                for name,ff,rr in [('dropfact',facts-{min(facts)},rules),('droprule',facts,rules[:1]+rules[2:])]:
                    mt=tensor_trace(n,schema,compile_plan(n,schema,rr),ff)
                    row['interventions'][name]=dict(trace=digest(mt),changed=sum(a!=b for a,b in zip(tr[-1],mt[-1])))
                counts.update(cases=1,factor_bytes=len(plan),sparse_bytes=sw.nbytes,state_bytes=len(atoms),grounded_rules=len(gr),rounds=len(tr)-1,interventions=2,changed=sum(v['changed'] for v in row['interventions'].values()))
                rows.append(row)
    raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    (out/'score.json').write_text(json.dumps(dict(by_domain=tot,receipt_sha256=hashlib.sha256(raw).hexdigest(),cpu_s=time.process_time()-st,wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
