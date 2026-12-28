"""Finite correspondence and malformed adapter controls; no trust in model output."""
import argparse,collections,json,subprocess,time,hashlib,resource
from pathlib import Path
def digest(n):return f"{n:064x}"
def fmt(mask,m):
    v=lambda i:2 if mask>>i&1 else 1
    d=(1,1,1,digest(1))
    g=(v(1),v(2),v(3),v(4),int(not mask&1))
    r=(v(6),v(7),v(8),digest(v(9)),0 if mask&1024 else 1)
    prior="-" if m==0 else ":".join(map(str,r if m==1 else (*r[:4],r[4]+1) if m==2 else (*r[:3],digest(v(9)+1),r[4])))
    return "\t".join(map(str,(*d,1,0 if mask&2048 else 1,*g,*r,int(not mask&32),prior)))
def oracle(mask,m):
    if mask&2079:return "hold_read"  # rejection bits 0..4 or 11
    if mask&2016:return "invalid_evidence" # bits 5..10
    return ("first","replay","conflict","conflict")[m]
def audit(lean,gate):
    start=time.perf_counter()
    combos=[(i,j) for i in range(4096) for j in range(4)]
    expected=[oracle(i,j) for i,j in combos]
    data="\n".join(fmt(i,j) for i,j in combos)+"\n"
    result=subprocess.run([str(gate)],input=data,text=True,capture_output=True,timeout=60,check=True)
    actual=result.stdout.splitlines()
    lines=lean.read_text().splitlines()
    assert len(lines)==len(actual)==len(expected)==16384
    assert lines==[f"{i}\t{j}\t{x}" for (i,j),x in zip(combos,expected)]
    assert actual==expected
    base=fmt(0,0).split("\t")
    mutations=[base[:-1],base+["extra"]]
    for i,x in [(0,"0"),(3,"00"),(3,"G"*64),(4,"-1"),(5,"01"),(10,"2"),(15,"18446744073709551616"),(16,"true"),(17,"1:2")]:
        c=base.copy();c[i]=x;mutations.append(c)
    for m in mutations:
        r=subprocess.run([str(gate)],input="\t".join(m)+"\n",text=True,capture_output=True,timeout=5)
        assert r.returncode!=0 and not r.stdout
    # Independently mutate three output rows: count/order/value check.
    bad=[lines[1:]+lines[:1],lines[:-1],lines[:1]+["0\t1\tfirst"]+lines[2:]]
    target=[f"{i}\t{j}\t{x}" for (i,j),x in zip(combos,expected)]
    assert all(x!=target for x in bad)
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(cases=len(actual),decisions=dict(collections.Counter(actual)),malformed=len(mutations),corruptions=len(bad),
                output_sha256=hashlib.sha256(result.stdout.encode()).hexdigest(),lean_sha256=hashlib.sha256(lean.read_bytes()).hexdigest(),
                wall_s=time.perf_counter()-start,child_cpu_s=r.ru_utime+r.ru_stime,child_rss_kib=r.ru_maxrss)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("lean",type=Path);p.add_argument("gate",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    r=audit(a.lean,a.gate);a.out.write_text(json.dumps(r,indent=2)+"\n");print(r)
