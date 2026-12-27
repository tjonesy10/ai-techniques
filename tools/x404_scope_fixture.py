"""Synthetic endpoint; Rust chooses, mock provider applies effects."""
import itertools,json,subprocess,sys
from pathlib import Path
def main():
    cases=[]
    for k,m,a,d,prior in itertools.product(("receipt","closure","lease","none"),range(8),range(2),range(2),range(2)):
        e=[11,21,31,41,30,1]
        if 1<=m<=4:e[m-1]+=1
        if m==5:e[4]=5
        if m==6:e[4]=15
        if m==7:e[5]=0
        ident=bool(e[5]) and e[:3]==[11,21,31]
        pred=ident and e[3]==41
        if (k=="receipt" and ident and not prior) or (k=="closure" and pred and prior):continue
        for p in ("kind","admission","dispatch"):
            cases.append(dict(k=k,m=m,a=a,d=d,prior=prior,p=p,e=e))
    inp="".join("|".join(map(str,[r["p"],r["k"],*r["e"],r["a"],r["d"]]))+"\n" for r in cases)
    out=subprocess.run([sys.argv[1]],input=inp,text=True,capture_output=True,check=True,timeout=30).stdout.splitlines()
    assert len(out)==len(cases)
    for r,v in zip(cases,out):
        e=r["e"]; lease=r["k"]=="lease" and e[:4]==[11,21,31,41] and bool(e[5]) and e[4]>20
        r["v"]=v
        r["after"]=r["prior"]+int(v=="retry" and not (lease and r["prior"]))
    Path(sys.argv[2]).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in cases))
if __name__=="__main__":main()
