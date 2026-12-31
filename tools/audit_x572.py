"""Independent quadratic graph audit of frozen source-admission receipts."""
import hashlib
import json
import sys
import time
import unicodedata
from pathlib import Path

def digest(x):
    return hashlib.sha256(x.encode('utf-8')).hexdigest()

def norm(x):
    return ' '.join(unicodedata.normalize('NFKC',x).casefold().split())

def blob(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))

def main(root,paths):
    t=time.process_time()
    hashes={'coarse_grained':('172a0403dcdb8f9d070c517ccd2fe9f8c8f1323c',1270333,2798),
            'fine_grained':('e4b6f1c7ba7ab703ca773564754ff4ae1a2ddb86',354287,1185)}
    raw_rows=[];bad=[];dups=[];seen=set();manifest={}
    for config,(pin,length,num) in hashes.items():
        data=(root/config/'test.jsonl').read_bytes()
        assert len(data)==length and hashlib.sha1(b'blob '+str(length).encode()+b'\0'+data).hexdigest()==pin
        lines=data.decode('utf8').splitlines();assert len(lines)==num
        manifest[config]={'bytes':length,'git_blob':pin,'sha256':hashlib.sha256(data).hexdigest(),'rows':num}
        for j,line in enumerate(lines):
            obj=json.loads(line)
            w,a,b=tuple(norm(obj[k]) for k in ['word','sentence1','sentence2'])
            assert all([w,a,b])
            if config.startswith('coarse'):
                ix=[int(i) for i in obj['target_index'].split('-')]
                at=[obj['sentence1'].split(),obj['sentence2'].split()]
                if any(i<0 or i>=len(s) or norm(s[i])!=w for i,s in zip(ix,at)):
                    bad.append([config,j,'invalid target offset'])
                    continue
            key=blob([w]+sorted([a,b]))
            if key in seen:
                dups.append([config,j,digest(key)])
                continue
            seen.add(key);raw_rows.append((config,j,w,frozenset((a,b)),key))
    def graph(rows):
        n=len(rows);edges=[[] for _ in rows]
        for i,(c,j,w,s,k) in enumerate(rows):
            for l in range(i):
                z=rows[l]
                if z[2]==w or not s.isdisjoint(z[3]):
                    edges[i].append(l);edges[l].append(i)
        left=set(range(n));groups=[]
        while left:
            todo=[left.pop()];g=[]
            while todo:
                i=todo.pop();g.append(rows[i])
                for x in edges[i]:
                    if x in left:left.remove(x);todo.append(x)
            groups.append(g)
        return groups
    def members(g):
        return sorted([c,j,digest(k)] for c,j,w,s,k in g)
    def stats(rows,groups):
        hist={};train=test=exposed=0
        for g in groups:
            hist[str(len(g))]=hist.get(str(len(g)),0)+1
            evens=sum(int(digest(r[4])[-1],16)%2==0 for r in g)
            odds=len(g)-evens
            train+=evens;test+=odds
            if evens:exposed+=odds
        return {'rows':len(rows),'words':len({r[2] for r in rows}),'groups':len(groups),'size_histogram':hist,
                'component_sha256':digest(blob(sorted(members(g) for g in groups))),
                'parity_train':train,'parity_test':test,'test_shared_component':exposed}
    all_groups=graph(raw_rows)
    per={}
    for c in hashes:
        single=[r for r in raw_rows if r[0]==c];per[c]=stats(single,graph(single))
    f=sorted([g for g in all_groups if any(r[0]=='fine_grained' for r in g)],
             key=lambda g:digest('X572-qual-'+min(x[4] for x in g)))
    selection=[]
    for g in f[:64]:
        r=sorted([x for x in g if x[0]=='fine_grained'],key=lambda x:x[1])[0]
        selection.append({'row':r[1],'pair_sha256':digest(r[4]),'group_sha256':digest(blob(members(g)))})
    ref={'manifest':manifest,'excluded':bad,'duplicates':dups,'all':stats(raw_rows,all_groups),
         'per_config':per,'fine_components':len(f),'qualification':selection[:32],'assessment':selection[32:64]}
    assert len(selection)==64 and len(set(x['group_sha256'] for x in selection))==64
    for path in paths:
        d=json.loads(path.read_text())
        assert d['malformed_controls']==6 and d['timing']['wall_s']<=120
        for k,v in ref.items():assert d[k]==v,(k,d[k],v)
    print(json.dumps({'gates':[True]*6,'pairwise_audit_cpu_s':time.process_time()-t,
                      'groups':len(all_groups),'member_receipts':len(raw_rows),'selected':len(selection)}))

if __name__=='__main__':
    main(Path(sys.argv[1]),[Path(x) for x in sys.argv[2:]])
