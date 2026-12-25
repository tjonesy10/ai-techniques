"""Independent X80 audit from immutable X55 receipt archives."""
import base64,gzip,hashlib,json,sys,random,statistics,math,copy
from pathlib import Path
from collections import defaultdict
DEV="01692ae173969408a2021ccad37d891e24fe1759a3a43dec899661b41be48f0b"
TEST="de001f90d0b881116e5f6855355a7c2bb471950eb083ff1581427301b6eb7f6f"
REGIMES=("uniform","opposed","zero");TARGETS=("margin-25","margin-50")
SEEDS=range(310,342)
def verify_bytes(raw,expected):assert hashlib.sha256(raw).hexdigest()==expected
def unpack(p,h):
    raw=gzip.decompress(base64.b64decode(Path(p).read_bytes()))
    verify_bytes(raw,h);return raw,[json.loads(line) for line in raw.splitlines()]
def check_model(dev,mod):
    cut=sorted(r[5] for r in dev)
    q=[cut[750],cut[1500],cut[2250]]
    assert q==mod["cuts"]
    for b in range(4):
        sub=[r for r in dev if sum(r[5]>=x for x in q)==b]
        assert len(sub)+2==mod["counts"][b]
        for a in (0,1):assert mod["values"][b][a]==(1+sum(r[3+a]==r[1] for r in sub))/(len(sub)+2)
def rank_flags(test):
    rank=sorted(test,key=lambda r:(r[5],r[0]))
    for j,bit in ((4,3),(2,5)):
        ids={r[0] for r in rank[:len(test)//j]}
        assert all(bool(r[6]&(1<<bit))==(r[0] in ids) for r in test)
def check_equal(row,key,expected):
    x=row[key]
    if expected is None: assert x is None
    elif isinstance(expected,list): assert len(x)==len(expected) and all(abs(i-j)<1e-9 for i,j in zip(x,expected))
    elif isinstance(expected,str): assert x==expected
    else: assert abs(x-expected)<1e-9,(key,x,expected)
def calculations(test,mod,reg,seed):
    rng=random.Random(seed);inputs=[];full=[]
    for i,g,hp,c,r,margin,f in test:
        bin_no=sum(margin>=k for k in mod["cuts"])
        pr=.5 if reg=="uniform" else (.95 if bin_no>=2 else .05) if reg=="opposed" else float(bin_no>=2)
        a=int(rng.random()<pr)
        rec=[i,margin,(f>>3)&1,(f>>5)&1,a,int([c,r][a]==g),pr]
        inputs.append(rec);full.append(([int(c==g),int(r==g)],mod["values"][bin_no]))
    raw=json.dumps(inputs,separators=(",",":")).encode();dg=hashlib.sha256(raw).hexdigest()
    output=[]
    for j in (2,3):
        weights=[];weighted=[];dm=[];residual=[];wrong=[];wrongres=[];missing=matches=rich=correct=obs=0
        eips=[];edr=[];eipswrong=[];edrwrong=[]
        for row,(rewards,mu) in zip(inputs,full):
            t=row[j];a,y,pr=row[-3:];q=pr if t else 1-pr
            v=rewards[t];m=mu[t];correct+=v;rich+=t;dm.append(m);missing+=q==0
            match=a==t
            matches+=match
            if match:
                w=1/q;weights.append(w);weighted.append(y*w);residual.append((y-m)*w);wrong.append(2*y);wrongres.append(2*(y-m));obs+=y
            eips.append(v);edr.append(v)
            eipswrong.append(2*q*v);edrwrong.append(m+2*q*(v-m))
        n=len(test);den=math.fsum(weights);d=math.fsum(dm)/n
        stats=dict(dm=d,match=matches,unsupported=missing,rich=rich,ess=den**2/math.fsum(w*w for w in weights),log_sha=dg,
                   ips=None,snips=None,dr=None,wrong_ips=None,wrong_dr=None,bounds=None)
        if missing:stats["bounds"]=[obs/n,(obs+missing)/n];assert stats["bounds"][0]<=correct/n<=stats["bounds"][1]
        else:
            stats.update(ips=math.fsum(weighted)/n,snips=math.fsum(weighted)/den,dr=d+math.fsum(residual)/n,wrong_ips=math.fsum(wrong)/n,wrong_dr=d+math.fsum(wrongres)/n)
        exp=None if missing else dict(ips=math.fsum(eips)/n,dr=math.fsum(edr)/n,wrong_ips=math.fsum(eipswrong)/n,wrong_dr=math.fsum(edrwrong)/n)
        output.append((stats,correct/n,exp))
    return inputs,output
def keys(rows):
    expected={(g,s,t) for g in REGIMES for s in SEEDS for t in TARGETS}
    assert len(rows)==len(expected) and {(r["regime"],r["seed"],r["target"]) for r in rows}==expected
def check_result(r,expected):
    for k,v in expected.items():check_equal(r,k,v)
def main(devraw,dev,test,model,rows):
    check_model(dev,model);rank_flags(test);keys(rows)
    by={(r["regime"],r["seed"],r["target"]):r for r in rows}
    sums=defaultdict(list);truth={};expected_values={};last=None
    for reg in REGIMES:
        for seed in SEEDS:
            inp,expected=calculations(test,model,reg,seed)
            for target,(es,v,ev) in zip(TARGETS,expected):
                row=by[reg,seed,target];check_result(row,es)
                sums[reg,target].append(row);truth[target]=v;expected_values[reg,target]=ev
                if reg=="zero":last=(row,es,inp)
    reports={}
    for (reg,target),rs in sums.items():
        v=truth[target];summary=dict(oracle=v,expected=expected_values[reg,target],rich=rs[0]["rich"],unsupported=rs[0]["unsupported"],mean_ess=statistics.mean(r["ess"] for r in rs),mean_matches=statistics.mean(r["match"] for r in rs),bounds=rs[0]["bounds"])
        for method in ("dm","ips","snips","dr","wrong_ips","wrong_dr"):
            vals=[r[method] for r in rs]
            if vals[0] is None:summary[method]=None
            else:summary[method]={"mean":statistics.mean(vals),"bias":statistics.mean(vals)-v,"rmse":math.sqrt(statistics.mean((x-v)**2 for x in vals))}
        reports.setdefault(reg,{})[target]=summary
    controls=[]
    def reject(name,fun):
        try:fun()
        except AssertionError:controls.append(name)
        else:raise AssertionError("accepted "+name)
    reject("archive_hash",lambda:verify_bytes(devraw+b"x",DEV))
    row,es,inp=last
    for name,j in (("chosen_reward",5),("propensity",6)):
        corrupt=copy.deepcopy(inp);corrupt[0][j]=1-corrupt[0][j]
        bad=dict(row,log_sha=hashlib.sha256(json.dumps(corrupt,separators=(",",":")).encode()).hexdigest())
        reject(name,lambda:check_result(bad,es))
    reject("unsupported_estimate",lambda:check_result(dict(row,ips=.5),es))
    r=by["uniform",310,"margin-25"];e=calculations(test,model,"uniform",310)[1][0][0]
    reject("wrong_denominator",lambda:check_result(dict(r,ips=r["ips"]*len(test)/(len(test)-1)),e))
    reject("missing_condition",lambda:keys(rows[:-1]))
    bad=copy.deepcopy(test);bad[0][6]^=8
    reject("policy_flag",lambda:rank_flags(bad))
    return dict(rows=len(rows),unique_logs=96,logged_decisions=96*len(test),target_policy_evaluations=len(rows)*len(test),controls=controls,results=reports)
if __name__=="__main__":
    raw,dev=unpack(sys.argv[1],DEV);_,test=unpack(sys.argv[2],TEST)
    mod=json.loads(Path(sys.argv[3]).read_text());rows=json.loads(Path(sys.argv[4]).read_text())
    report=main(raw,dev,test,mod,rows)
    Path(sys.argv[5]).write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report["rows"],report["logged_decisions"],report["controls"])
