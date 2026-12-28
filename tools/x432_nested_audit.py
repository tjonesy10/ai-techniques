"""Bounded independent numeric execution and comparison to publisher references."""
import argparse, collections, copy, hashlib, json, math, re, time
from pathlib import Path
from tools.x432_nested_probe import cohort

def number(x):
    if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e15:raise ValueError("numeric bound")
    return x

def integral(x):
    if int(x)!=x or not 0<=x<=100:raise ValueError("integer bound")
    return int(x)

def operation(n,a):
    x=a[0]; y=a[1] if len(a)==2 else None
    if n in ("power","cube_edge_by_volume") and abs(x)>1e12:raise ValueError("power base")
    if n=="power" and abs(y)>100:raise ValueError("power exponent")
    if n=="add":return x+y
    if n=="subtract":return x-y
    if n=="multiply" or n=="rectangle_area":return x*y
    if n in ("divide","speed"):return x/y
    if n=="inverse":return 1/x
    if n=="negate":return -x
    if n=="negate_prob":return 1-x
    if n=="power":return x**y
    if n=="sqrt":return math.isqrt(integral(x)) if x<=100 else math.isqrt(int(x)) if int(x)==x else None
    if n=="factorial":return math.factorial(integral(x))
    if n=="choose":return math.comb(integral(x),integral(y))
    if n=="permutation":return math.perm(integral(x),integral(y))
    if n=="floor":return math.floor(x)
    if n=="log":return int(math.log(x,y))
    if n=="gcd":return math.gcd(int(x),int(y))
    if n=="lcm":return math.lcm(int(x),int(y)) if int(x)==x and int(y)==y else None
    if n in ("remainder","reminder"):return x%y
    if n=="rectangle_perimeter":return 2*(x+y)
    if n=="circle_area":return math.pi*x*x
    if n=="circumface":return 2*math.pi*x
    if n=="square_area":return x*x
    if n=="square_perimeter":return 4*x
    if n=="square_edge_by_area":return math.sqrt(x)
    if n=="square_edge_by_perimeter":return x/4
    if n in ("triangle_area","rhombus_area"):return x*y/2
    if n=="diagonal":return math.hypot(x,y)
    if n=="volume_cylinder":return math.pi*x*x*y
    if n=="volume_cube":return x**3
    if n=="volume_cone":return math.pi*x*x*y/3
    if n=="volume_sphere":return 4*math.pi*x**3/3
    if n=="cube_edge_by_volume":return math.pow(x,1/3)
    if n=="surface_cube":return 6*x*x
    if n=="surface_cylinder":return 2*math.pi*x*(x+y)
    if n=="surface_sphere":return 4*math.pi*x*x
    raise ValueError("unknown op")

def execute(row,plan,cap=6):
    allowed={t["name"]:len(t["parameters"]) for t in row["tools"]}
    if type(plan)!=list or not 1<=len(plan)<=cap:raise ValueError("step count")
    results=[]; refs=0
    for i,s in enumerate(plan,1):
        if type(s)!=list or not s or type(s[0])!=str or s[0] not in allowed or len(s)!=allowed[s[0]]+1:raise ValueError("signature")
        args=[]
        for v in s[1:]:
            if type(v)==str:
                if not re.fullmatch(r"r[1-9][0-9]*",v) or int(v[1:])>=i:raise ValueError("reference")
                args.append(results[int(v[1:])-1]);refs+=1
            else:args.append(number(v))
        results.append(number(operation(s[0],args)))
    return results[-1],refs

def reference(row):
    labels={};plan=[]
    for i,s in enumerate(row["output"],1):
        args=[]
        for k in sorted(s["arguments"]):
            v=s["arguments"][k]
            if isinstance(v,str):
                if v not in labels:raise ValueError("source reference")
                v=labels[v]
            args.append(v)
        plan.append([s["name"],*args])
        labels[s["label"]+".result$"]="r"+str(i)
    return plan

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate")
        d[k]=v
    return d

def decode(raw):
    obj=json.loads(raw,object_pairs_hook=unique)
    if type(obj)!=dict or set(obj)!={"steps"}:raise ValueError("shape")
    return obj["steps"]

def close(a,b):
    try:return math.isclose(number(a),number(b),rel_tol=1e-6,abs_tol=1e-6)
    except (ValueError,OverflowError):return False

def checked(row,plan,cap=6):
    try:return execute(row,plan,cap)
    except (ValueError,TypeError,OverflowError,ArithmeticError):return None,0

def read_model(path):
    out={};load=None
    for line in path.read_text().splitlines():
        fields=line.split("\t")
        if fields[0]=="LOAD":load=list(map(float,fields[1:]));continue
        key,n,raw,g,stop,cpu,wall=fields
        if key in out:raise ValueError("duplicate receipt")
        out[key]=dict(raw=bytes.fromhex(raw).decode("utf-8","replace"),input_tokens=int(n),output_tokens=int(g),stop=stop,cpu_s=float(cpu),wall_s=float(wall))
    return load,out

def audit(source,out):
    start=time.process_time();rows=cohort(source)
    loaded={d:read_model(out/f"model-{d}.tsv") for d in (1,4)}
    assert all(set(v[1])=={r["sample_id"] for r in rows} for v in loaded.values())
    stats={str(d):collections.Counter() for d in loaded};ctrl=collections.Counter();records=[]
    for r in rows:
        key=r["sample_id"];gold=r["gold_answer"]
        try:ref=reference(r)
        except (ValueError,KeyError):ref=None
        v,n=checked(r,ref,64)
        good=close(v,gold)
        ctrl.update({"source_rows":1,"reference_exec":int(v is not None),"reference_answer":int(good),"reference_dependent":int(n>0),"reference_over_cap":int(ref is not None and len(ref)>6)})
        item=dict(id=key,reference_executable=v is not None,reference_answer=good,reference_steps=None if ref is None else len(ref),reference_dependencies=n)
        for d,(_,models) in loaded.items():
            rec=models[key];raw=rec["raw"];plan=None
            try:plan=decode(raw)
            except (ValueError,TypeError):pass
            val,refs=checked(r,plan)
            exact=val is not None and plan==ref
            answer=val is not None and close(val,gold)
            accepted=exact and answer and refs>0
            flags=dict(executable=val is not None,dependency=refs>0,exact=exact,answer=answer,accepted=accepted,answer_nonexact=answer and not exact)
            stats[str(d)].update({"cases":1,**{k:int(v) for k,v in flags.items()},"input_tokens":rec["input_tokens"],"output_tokens":rec["output_tokens"],"cpu_s":rec["cpu_s"]})
            item[str(d)]={**flags,"stop":rec["stop"],"output_sha256":hashlib.sha256(raw.encode()).hexdigest()}
        if ref and v is not None:
            # Mutations of executable publisher trajectory: unknown tool, forward/self
            # reference, and missing argument are structural; extra final arithmetic
            # is valid but changes target. This deliberately changes semantics.
            for kind in ("unknown","forward","missing","wrong"):
                p=copy.deepcopy(ref)
                if kind=="unknown":p[0][0]="unknown"
                elif kind=="forward":p[0][1]="r1"
                elif kind=="missing":p[0].pop()
                else:p.append(["add","r"+str(len(p)),1])
                v2,_=checked(r,p,65)
                ctrl.update({kind+"_count":1,kind+"_exec":int(v2 is not None),kind+"_answer":int(close(v2,gold)),kind+"_strict":int(p==ref and close(v2,gold))})
        records.append(item)
    a,b=stats["1"],stats["4"]
    gains=sum(not r["1"]["accepted"] and r["4"]["accepted"] for r in records)
    regress=sum(r["1"]["accepted"] and not r["4"]["accepted"] for r in records)
    gates=dict(source=ctrl["reference_answer"]>=10,depth_gain=b["accepted"]>=a["accepted"]+2,no_regression=regress==0,
               cost=a["accepted"]>0 and b["accepted"]>0 and b["cpu_s"]/b["accepted"]<=1.5*a["cpu_s"]/a["accepted"],
               structural=ctrl["reference_exec"]>0 and all(ctrl[k+"_exec"]==0 for k in ("unknown","forward","missing")),
               wrong_outcome=ctrl["wrong_count"]>0 and ctrl["wrong_exec"]==ctrl["wrong_count"] and ctrl["wrong_answer"]==0 and ctrl["wrong_strict"]==0)
    return dict(arms=stats,controls=ctrl,gains=gains,regressions=regress,gates=gates,load={str(d):l for d,(l,_) in loaded.items()},records=records,audit_cpu_s=time.process_time()-start)
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    x=audit(a.source,a.out);(a.out/"audit.json").write_text(json.dumps(x,indent=2)+"\n");print({k:v for k,v in x.items() if k!="records"})
if __name__=="__main__":main()
