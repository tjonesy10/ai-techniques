"""Independent X82 arithmetic, frozen policy, beam and gradient audit."""
import itertools,math,hashlib,json,gzip,base64,random,sys,copy,statistics
from pathlib import Path
from collections import defaultdict
import numpy as np
MIX=("U","M");SEEDS=range(830,834);METHODS=("supervised","reinforce","critic")
ALL=list(itertools.product((0,1,2),repeat=4))
def read(path):return json.loads(gzip.decompress(base64.b64decode(Path(path).read_bytes())))
def sha(o):return hashlib.sha256(json.dumps(o,separators=(",",":"),sort_keys=True).encode()).hexdigest()
def calc(task,ops):
    a=task[0]
    for i,op in enumerate(ops,1):
        b=task[i];a=(a+b,a-b,a*b)[op]
    return a
def taskset(m,count):
    rng=random.Random(821 if m=="U" else 822);seen=set();items=[]
    while len(items)<count:
        nums=tuple(rng.randrange(1,10) for _ in range(5))
        if nums in seen:continue
        seen.add(nums)
        op=rng.choices([0,1,2],weights=[1,1,1] if m=="U" else [2,2,6],k=4)
        items.append(list(nums)+[calc(nums,op)])
    assert len(seen)==count
    return items
def vector(task,v,step):
    def log(x):return math.copysign(math.log1p(abs(x))/10,x)
    return np.array([*(n/9 for n in task[:5]),log(v),log(task[5]),log(task[5]-v),v/59049,task[5]/59049,*[float(i==step) for i in range(4)],1.])
def paths_for(task,model,k):
    w=np.array(model["w"]);z=np.array(model["z"]);partial={():0.};calls=0
    for j in range(4):
        ext={}
        for path,lp in partial.items():
            val=calc(task,path);x=vector(task,val,j)
            logits=np.tanh(x@w)@z
            # independent log-sum-exp scoring
            top=float(max(logits));den=top+math.log(sum(math.exp(float(l)-top) for l in logits))
            for op in (0,1,2):ext[path+(op,)]=lp+float(logits[op])-den
            calls+=1
        partial=dict(sorted(ext.items(),key=lambda kv:(-kv[1],kv[0]))[:k])
    return list(partial),calls
def result(task,paths,calls):
    good=[i for i,a in enumerate(paths) if calc(task,a)==task[5]]
    return [list(paths[good[0]]) if good else None,good[0]+1 if good else len(paths),calls,sha([list(a) for a in paths])]
def verify_training(m,obj):
    train=taskset(m,512);assert sha(train)==obj["training_sha"]
    teacher=sum(next(i+1 for i,a in enumerate(ALL) if calc(t,a)==t[5]) for t in train)
    assert set(obj["models"])=={f"{k}:{s}" for k in METHODS for s in SEEDS}
    for name,v in obj["models"].items():
        k=name.split(":")[0];assert v["episodes"]==16384 and v["actions"]==65536
        assert len(v["history"])==32 and sum(v["history"])==v["successes"] and all(0<=h<=512 for h in v["history"])
        assert v["teacher_checks"]==(teacher if k=="supervised" else 0)
        if k=="supervised":assert v["successes"]==16384
        assert np.array(v["w"]).shape==(15,24) and np.array(v["z"]).shape==(24,3) and np.array(v["critic"]).shape==(15,)
    return teacher
def keys(rows):
    want={(m,i,k,s,b) for m in MIX for i in range(128) for b in (1,4,8) for k in METHODS for s in SEEDS}
    want|={(m,i,k,0,b) for m in MIX for i in range(128) for b in (1,4,8) for k in ("lex","random")}
    want|={(m,i,"exact",0,81) for m in MIX for i in range(128)}
    assert len(rows)==len(want) and {tuple(r[:5]) for r in rows}==want
def verify_row(actual,expected):assert actual[5:]==expected
def gradient_check():
    # Candidate analytic gradients, independent central differences of weighted log likelihood.
    try:import verifiable_policy_gradient as candidate
    except ModuleNotFoundError:import candidate
    rng=np.random.default_rng(6);x=rng.normal(size=(5,15))*.2;w,z=candidate.init(831);a=np.array([0,1,2,1,0]);adv=np.array([1.,-.3,.2,0.,.8])
    h,p=candidate.forward(x,w,z);dw,dz=candidate.grads(x,h,p,a,adv,w,z)
    def loss(w,z):
        logits=np.tanh(x@w)@z
        return sum(float(adv[j])*(math.log(sum(math.exp(float(i)) for i in logits[j]))-logits[j,a[j]]) for j in range(len(a)))/len(a)
    maxerr=0.
    for mat,g in ((w,dw),(z,dz)):
        for ix in np.ndindex(mat.shape):
            before=mat[ix];mat[ix]=before+1e-5;plus=loss(w,z);mat[ix]=before-1e-5;minus=loss(w,z);mat[ix]=before
            maxerr=max(maxerr,abs((plus-minus)/2e-5-g[ix]))
    assert maxerr<1e-7
    return maxerr
def audit(frozen,rows):
    keys(rows);teachers={m:verify_training(m,frozen[m]) for m in MIX};data={m:taskset(m,640)[512:] for m in MIX}
    ag=defaultdict(list);last=None
    for r in rows:
        m,i,k,s,b=r[:5];t=data[m][i]
        if k=="exact":paths,calls=ALL,0
        elif k=="lex":paths,calls=ALL[:b],0
        elif k=="random":paths,calls=random.Random(82000+i).sample(ALL,b),0
        else:paths,calls=paths_for(t,frozen[m]["models"][f"{k}:{s}"],b)
        e=result(t,paths,calls);verify_row(r,e);last=(r,e)
        ag[m,k,b].append((r[5] is not None,r[6],r[7]))
    out={}
    for (m,k,b),v in ag.items():
        out.setdefault(m,{}).setdefault(str(b),{})[k]=dict(rows=len(v),successes=sum(x[0] for x in v),mean_success=statistics.mean(x[0] for x in v),mean_terminal_checks=statistics.mean(x[1] for x in v),mean_forward_states=statistics.mean(x[2] for x in v))
    controls=[]
    def reject(n,fn):
        try:fn()
        except AssertionError:controls.append(n)
        else:raise AssertionError(n)
    r,e=last
    for n,j,new in (("witness",5,[9]*4),("check_count",6,r[6]+1),("path_digest",8,"0"*64),("forward_states",7,r[7]+1)):
        bad=list(r);bad[j]=new;reject(n,lambda:verify_row(bad,e))
    bad=copy.deepcopy(frozen["U"]);bad["training_sha"]="0"*64
    reject("train_hash",lambda:verify_training("U",bad))
    bad=copy.deepcopy(frozen["U"]);bad["models"]["supervised:830"]["teacher_checks"]+=1
    reject("teacher_count",lambda:verify_training("U",bad))
    reject("missing_condition",lambda:keys(rows[:-1]))
    return dict(rows=len(rows),test_tasks=256,teacher_checks=teachers,gradient_max_abs_error=gradient_check(),controls=controls,aggregates=out)
if __name__=="__main__":
    f=read(sys.argv[1]);r=read(sys.argv[2]);o=audit(f,r)
    Path(sys.argv[3]).write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print(o["rows"],o["teacher_checks"],o["gradient_max_abs_error"],o["controls"])
