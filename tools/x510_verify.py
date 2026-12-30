"""Independent explicit contract evaluation; does not use AST execution or cache."""
import json
import hashlib
import sys
from pathlib import Path
from tools.x510_dynamic_dependencies import history,SEEDS,ARMS

# Independent authorized contract literal, not imported from the evaluator.
CONTRACT=hashlib.sha256(b'["choose",["read","selector"],["sub",["mul",["read","domestic_quantity"],["read","domestic_price"]],["read","domestic_deduction"]],["sub",["mul",["read","export_quantity"],["read","export_price"]],["read","export_deduction"]]]').hexdigest()


def oracle(row,line):
    chosen=row.get('selector')
    keys=['selector']
    answer=None
    if chosen is not None and chosen[2] and chosen[0] in (0,1):
        prefix='domestic' if chosen[0]==0 else 'export'
        keys.extend(prefix+'_'+k for k in ('quantity','price','deduction'))
        q,p,d=(row.get(k) for k in keys[1:])
        if all(x is not None and x[2] for x in (q,p,d)):
            answer=q[0]*p[0]-d[0]
    return {'line':line,'contract':CONTRACT,'value':answer,
            'deps':{k:list(row[k]) if k in row else None for k in keys}}


def audit(path):
    expected=[{'seed':seed,'stage':stage,'receipt':oracle(row,line)}
              for seed in SEEDS for stage,rows in enumerate(history(seed)) for line,row in enumerate(rows)]
    metrics={}
    mutants=0
    for arm in ARMS:
        actual=[json.loads(s) for s in (path/(arm+'.jsonl')).read_text().splitlines()]
        if len(actual)!=len(expected): raise ValueError('length')
        exact=wrong_release=wrong_hold=stale_equal=0
        for a,e in zip(actual,expected):
            if (a['seed'],a['stage'],a['receipt']['line'])!=(e['seed'],e['stage'],e['receipt']['line']): raise ValueError('alignment')
            ar,er=a['receipt'],e['receipt']
            exact+=a==e
            wrong_release+=a!=e and ar['value'] is not None
            wrong_hold+=ar['value'] is None and er['value'] is not None
            stale_equal+=ar!=er and ar['value']==er['value'] and ar['value'] is not None
            if arm=='active' and ar['value'] is not None:
                variants=[ar|{'value':ar['value']+1},ar|{'contract':'0'*64},
                          ar|{'deps':{k:v for k,v in ar['deps'].items() if k!='selector'}}]
                key=next(iter(ar['deps']))
                dep=ar['deps'][key]
                variants.append(ar|{'deps':ar['deps']|{key:[dep[0],dep[1]+1,dep[2]]}})
                mutants+=sum(x!=er for x in variants)
        metrics[arm]={'exact':exact,'wrong_releases':wrong_release,'wrong_holds':wrong_hold,'stale_equal':stale_equal}
    t=json.loads((path/'timings.json').read_text())
    a,s,f=t['active'],t['static'],t['full']
    n=len(expected)
    expected_mutants=4*sum(e['receipt']['value'] is not None for e in expected)
    gates=[metrics['full']['exact']==metrics['active']['exact']==n,
           metrics['active']['wrong_releases']==metrics['active']['wrong_holds']==0,
           a['recalculated']<=.8*s['recalculated'],a['total_reads']<=.8*s['total_reads'],
           mutants==expected_mutants and metrics['value_only']['stale_equal']>0,
           a['cpu_seconds']<=f['cpu_seconds']]
    return {'n':n,'arms':metrics,'mutants_rejected':mutants,'expected_mutants':expected_mutants,'gates':gates}

if __name__=='__main__':
    path=Path(sys.argv[1])
    result=audit(path)
    print(json.dumps(result,indent=2))
    (path/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
