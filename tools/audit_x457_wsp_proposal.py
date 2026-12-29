"""Independent receipt audit of frozen source contracts and captured generations."""
import copy
import hashlib
import json
from pathlib import Path
import random
import sys
import numpy as np


def decode(raw):
    def strict(pairs):
        assert len(pairs)==1 and pairs[0][0]=='edits'
        return dict(pairs)
    try:
        x=json.loads(raw,object_pairs_hook=strict)
        assert isinstance(x,dict) and set(x)=={'edits'}
        rows=x['edits']
        assert type(rows)==list and len(rows)<=2
        assert all(type(e)==list and len(e)==3 and all(type(v)==int and v in range(3) for v in e) for e in rows)
        assert len({(e[0],e[1]) for e in rows})==len(rows)
        return rows
    except (AssertionError,ValueError,TypeError):
        return None


def trace(st,seq,loops,tab):
    arr=[]
    for k in range(loops+1):
        pos=min(k,len(seq))
        arr.append([int(j==st) for j in range(3)]+[int(j==pos) for j in range(9)]+[int(k>len(seq))])
        if k<len(seq):st=tab[st][seq[k]]
    return hashlib.sha256(np.asarray(arr,dtype=np.float32).tobytes()).hexdigest()


def audit(folder,scored):
    cases={r['id']:r for r in json.loads((folder/'manifest.json').read_text())}
    captured={}
    for arm in ('one','two'):
        lines=(folder/(arm+'.tsv')).read_text().splitlines()
        assert len(lines)==13 and lines[0].startswith('LOAD\t')
        for line in lines[1:]:
            key,inp,out,n,stop,cpu,wall=line.split('\t')
            assert (arm,key) not in captured
            captured[arm,key]=(bytes.fromhex(out).decode('utf8','replace'),int(inp),int(n),stop,float(cpu),float(wall))
    seen=set();n=0;counts={}
    for row in scored['rows']:
        arm,key=row['arm'],row['id'];c=cases[key];assert (arm,key) not in seen
        seen.add((arm,key))
        if arm in ('one','two'):
            assert captured.pop((arm,key))==tuple(row[x] for x in ('raw','input_tokens','output_tokens','stop','cpu_s','wall_s'))
        edits=decode(row['raw']);assert row['edits']==edits
        base=c['table'];target=copy.deepcopy(base)
        for s,a,new in c['expected'] or []:target[s][a]=new
        candidate=copy.deepcopy(base)
        structural=bool(edits) and all(base[s][a]!=new for s,a,new in edits)
        if structural:
            for s,a,new in edits:candidate[s][a]=new
        exact=edits==[] and c['expected'] is None or structural and c['expected'] is not None and candidate==target
        executed=bool(exact and structural)
        assert row['exact']==exact and row['structural']==structural and row['wrong_structural']==(structural and not exact)
        assert row['transitioned']==executed
        hashes=[]
        if executed:
            for s in range(3):
                for a in range(4):hashes.append(trace(s,() if a==3 else (a,),1,target))
            rng=random.Random(8100+int(key[1:]))
            hashes.append(trace(0,tuple(rng.randrange(3) for _ in range(8)),18,target))
        assert row['trace_hashes']==hashes and row['traces']==len(hashes)
        n+=len(hashes)
        m=counts.setdefault(arm,dict(exact=0,correct_repairs=0,correct_holds=0,wrong_structural=0,traces=0))
        m['exact']+=int(exact);m['correct_repairs']+=int(executed);m['correct_holds']+=int(exact and not executed);m['wrong_structural']+=int(structural and not exact);m['traces']+=len(hashes)
    assert not captured and len(seen)==48
    for arm,m in counts.items():
        for k,v in m.items():assert scored['metrics'][arm][k]==v
    return dict(readouts=len(seen),verified_trace_hashes=n,counts=counts)


if __name__=='__main__':
    p=Path(sys.argv[1]);scored=json.loads((p/'score.json').read_text());out=audit(p,scored)
    bad=copy.deepcopy(scored);bad['rows'][0]['exact']=not bad['rows'][0]['exact']
    try:audit(p,bad)
    except AssertionError:out['mutated_receipt_rejected']=True
    else:raise AssertionError('corruption missed')
    print(json.dumps(out,indent=2))
