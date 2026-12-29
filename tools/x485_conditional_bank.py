"""Fresh contract histories, source-bound tensor execution and mutations."""
import copy,json,random,resource,sys,time,tempfile
from collections import Counter
from pathlib import Path
import numpy as np
from runtime.wsp_skill_registry import Registry,digest
from runtime.wsp_conditional import core,compile_contract,encode,forward,fingerprint,allowed

from tools.x485_contract_fixtures import histories

def reference(c,row):
    if len(row)!=4 or any(not ((t=="t" and isinstance(v,str) and v.isascii() and len(v)<=128) or (t=="i" and type(v)==int and 0<=v<=15) or (t=="c" and v in ("red","tan","blue"))) for t,v in zip(c["types"],row)):return None
    bits=[]
    for k,f,v,neg in c["predicates"]:
        p=row[f];b=p==v if k=="cat" else p>=v if k=="threshold" else v in p if k=="has" else p.endswith(v)
        bits.append(b!=neg)
    a,b=bits;flag=a if c["logic"]=="single" else a and b if c["logic"]=="and" else a!=b
    op,f,*rest=c["branches"][int(flag)];v=row[f]
    return v if op=="id" else v.upper() if op=="upper" else v.lower() if op=="lower" else v+":"+row[rest[0]]

def run(path):
    st=time.process_time();counts=Counter();times=Counter();receipts=[]
    with tempfile.TemporaryDirectory() as d:
        for dtype in (np.float32,np.float16):
            db=Path(d)/dtype.__name__;reg=Registry(db);table=core(dtype);previous={}
            for skill,c,rows in histories():
                rev=c["source_revision"];source=digest(c);key=dtype.__name__
                t=time.process_time();bank=compile_contract(c,dtype);fp=fingerprint(table,bank);times[key+"_compile"]+=time.process_time()-t
                t=time.process_time();old=previous.get(skill);checks={}
                if old:
                    oc,ot,ob=old
                    checks["source_changed_before_promote"]=not allowed(reg,skill,source,oc,ot,table,ob)
                token=reg.promote(skill,source,c,fp,rev-1)
                assert token
                reg.close();reg=Registry(db)
                checks["current_reopen"]=allowed(reg,skill,source,c,token,table,bank)
                checks["bad_source"]=not allowed(reg,skill,"bad",c,token,table,bank)
                checks["bad_token"]=not allowed(reg,skill,source,c,"bad",table,bank)
                forged=copy.deepcopy(c);forged["source_revision"]+=7
                checks["bad_contract"]=not allowed(reg,skill,source,forged,token,table,bank)
                checks["stale_cas"]=reg.promote(skill,source,c,fp,rev-1) is None
                if old:
                    checks["stale_token"]=not allowed(reg,skill,digest(oc),oc,ot,table,ob)
                    checks["old_bank_new_token"]=not allowed(reg,skill,source,c,token,table,ob)
                times[key+"_registry"]+=time.process_time()-t
                t=time.process_time();raw=encode(c["types"],rows,dtype);times[key+"_encode"]+=time.process_time()-t
                t=time.process_time();out,trace,truth,flag=forward(table,bank,*raw);times[key+"_forward"]+=time.process_time()-t
                t=time.process_time();exact=[reference(c,row) for row in rows];times[key+"_exact"]+=time.process_time()-t
                counts[key+"_matched"]+=sum(a==b for a,b in zip(out,exact));counts[key+"_held"]+=out.count(None)
                counts[key+"_rows"]+=len(rows);counts[key+"_bank_bytes"]+=bank.nbytes
                t=time.process_time();mut={}
                for name in ("field","target","logic","out_case","core"):
                    b=copy.deepcopy(bank);ct=table.copy()
                    a=ct if name=="core" else getattr(b,name)
                    # Change first active element; valid enough to run, but not authorized.
                    idx=next(i for i,v in enumerate(a.flat) if v)
                    a.flat[idx]=0 if name!="target" else a.flat[idx]+1
                    denied=not allowed(reg,skill,source,c,token,ct,b)
                    mo,mt,mtruth,mflag=forward(ct,b,*raw)
                    mut[name]=[denied,digest([mo,mt,mtruth,mflag])!=digest([out,trace,truth,flag])]
                times[key+"_mutations"]+=time.process_time()-t
                counts[key+"_gate_checks"]+=len(checks);counts[key+"_gate_pass"]+=sum(checks.values())
                counts[key+"_mutants_denied"]+=sum(v[0] for v in mut.values());counts[key+"_mutants_changed"]+=sum(v[1] for v in mut.values())
                receipts.append(dict(skill=skill,revision=rev,dtype=key,source=source,bank=fp,token=token,out=out,trace=digest(trace),truth=truth,flag=flag,checks=checks,mutants=mut))
                previous[skill]=(c,token,bank)
            reg.close()
    Path(path).write_text(json.dumps(receipts,sort_keys=True,separators=(",",":")))
    return dict(counts=dict(counts),timing_s=dict(times),core_bytes={x.__name__:core(x).nbytes for x in (np.float32,np.float16)},cpu_s=time.process_time()-st,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,digest=digest(receipts))
if __name__=="__main__":print(json.dumps(run(sys.argv[1]),sort_keys=True))
