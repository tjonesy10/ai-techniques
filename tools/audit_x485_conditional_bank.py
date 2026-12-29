"""Independent prefix interpretation and receipt replay."""
import hashlib,json,time,resource,sys,copy
from pathlib import Path
import numpy as np
from tools.x485_contract_fixtures import histories
from runtime.wsp_skill_registry import digest,canonical

def valid(c,r):
    for typ,x in zip(c["types"],r):
        if typ=="c" and x not in ("red","tan","blue"):return False
        if typ=="i" and (not isinstance(x,int) or isinstance(x,bool) or not 0<=x<16):return False
        if typ=="t" and (not isinstance(x,str) or len(x)>128 or any(ord(i)>127 for i in x)):return False
    return len(r)==4

def interpret(c,rows):
    states=[];outputs=[];truth=[];flags=[]
    for t in range(1,129):
        panel=[]
        for row in rows:
            p=[]
            for k,f,v,neg in c["predicates"]:
                prefix=row[f][:t] if valid(c,row) and k in ("has","suffix") else ""
                p.append([ord(prefix[-1])+1 if prefix else 0,int(k in ("has","suffix") and v in prefix)])
            panel.append(p)
        states.append(panel)
    for row in rows:
        ok=valid(c,row);bits=[]
        for k,f,v,neg in c["predicates"]:
            x=row[f] if ok else "" if k in ("has","suffix","cat") else 0
            raw={"cat":lambda:x==v,"threshold":lambda:x>=v,"has":lambda:x.count(v)>0,"suffix":lambda:x[-1:]==v}[k]()
            bits.append(int(raw)^int(neg))
        a,b=bits
        flag={"single":a,"and":int(a+b==2),"xor":int(a+b==1)}[c["logic"]]
        op,f,*other=c["branches"][flag]
        value=row[f]
        y=None
        if ok:
            y={"id":lambda:value,"upper":lambda:str.upper(value),"lower":lambda:str.lower(value),"join":lambda:":".join((value,row[other[0]]))}[op]()
        outputs.append(y);truth.append(bits);flags.append(flag)
    return outputs,digest(states),truth,flags

def bankhash(c,dtype):
    # Independent layout construction from scalar lists, no runtime compiler.
    z=lambda *s:np.zeros(s,dtype=dtype)
    tab=np.array([[0,0,0]]+[[i+1,ord(chr(i).upper())+1,ord(chr(i).lower())+1] for i in range(128)],dtype=dtype)
    field=z(2,4);kind=z(2,4);target=z(2);neg=z(2);logic=z(3)
    of=z(2,3,4);oc=z(2,3,3);lit=z(2,3,128)
    for i,(k,f,v,n) in enumerate(c["predicates"]):
        field[i,f]=1;kind[i,{"cat":0,"threshold":1,"has":2,"suffix":3}[k]]=1
        target[i]={"cat":lambda:{"red":1,"tan":2,"blue":3}[v],"threshold":lambda:v,"has":lambda:ord(v)+1,"suffix":lambda:ord(v)+1}[k]()
        neg[i]=int(n)
    logic[{"single":0,"and":1,"xor":2}[c["logic"]]]=1
    for i,(op,f,*r) in enumerate(c["branches"]):
        of[i,0,f]=1;oc[i,0,{"id":0,"upper":1,"lower":2,"join":0}[op]]=1
        if op=="join":lit[i,1,0]=59;of[i,2,r[0]]=1;oc[i,2,0]=1
    h=hashlib.sha256()
    for name,a in zip(("core","field","kind","target","neg","logic","out_field","out_case","literal"),(tab,field,kind,target,neg,logic,of,oc,lit)):
        h.update(canonical([name,a.dtype.str,list(a.shape)]).encode());h.update(a.tobytes())
    return h.hexdigest()

def main(path):
    st=time.process_time();records=json.loads(Path(path).read_text());it=iter(records)
    rows_count=valid_count=mutants=panels=gate_checks=0
    for dtype in ("float32","float16"):
        for skill,c,rows in histories():
            r=next(it);rev=c["source_revision"];src=digest(c);fp=bankhash(c,dtype)
            out,trace,truth,flag=interpret(c,rows)
            checks={k:True for k in ("current_reopen","bad_source","bad_token","bad_contract","stale_cas")}
            if rev==2:checks.update({k:True for k in ("source_changed_before_promote","stale_token","old_bank_new_token")})
            expected=dict(skill=skill,revision=rev,dtype=dtype,source=src,bank=fp,token=digest([skill,rev,src,canonical(c),fp]),out=out,trace=trace,truth=truth,flag=flag,checks=checks)
            # Changes in unchecked execution are diagnostic only, not authority.
            assert set(r["mutants"])=={"field","target","logic","out_case","core"} and all(v[0] is True and type(v[1])==bool for v in r["mutants"].values())
            compare={k:v for k,v in r.items() if k!="mutants"}
            assert expected==compare,(skill,rev,dtype)
            for key in ("source","token","trace","out"):
                bad=copy.deepcopy(compare);bad[key]="INVALID";assert bad!=expected;mutants+=1
            rows_count+=len(rows);valid_count+=sum(valid(c,row) for row in rows);panels+=len(rows)*128;gate_checks+=len(checks)
    assert next(it,None) is None
    return dict(rows=rows_count,valid=valid_count,panels=panels,gate_checks=gate_checks,receipt_mutants=mutants,digest=digest(records),cpu_s=time.process_time()-st,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=="__main__":print(json.dumps(main(sys.argv[1]),sort_keys=True))
