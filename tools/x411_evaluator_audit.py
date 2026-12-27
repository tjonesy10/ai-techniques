"""Independent fixture path oracle, not a second implementation of graph validation."""
import argparse, collections, itertools, json, pathlib, subprocess, tempfile

FULL="observe retrieve propose decide verify request_approval execute reconcile commit terminate".split()
HOLD="observe retrieve propose decide wait terminate".split()
BASE=dict(tenant="tenant1",scope="supplier",task="task7",revision=1,model="fake-v1",config="deterministic-v1",artifact="fixture-v1",observation="complete",proposal="act",verification=1,approval=1,current_grant=1,current_revision=1,receipt=1,acceptance=1)
FIELDS=list(BASE)
def graph(shape,calls,cost,renamed=False):
    ops=FULL if shape=="full" else HOLD
    names=[chr(97+i) for i in range(len(ops))]
    if renamed:names=["n"+str(99-i) for i in range(len(ops))]
    deps=[[ ],[0],[0,1],[2]]+([[3,1],[4],[4,5],[6],[7],[8]] if shape=="full" else [[3],[4]])
    lines=[" ".join(["node",name,op,*[names[i] for i in d]]) for name,op,d in zip(names,ops,deps)]
    if renamed: lines.reverse()
    return f"workflow 1 tenant1 supplier task7 1 {len(ops)} {calls} {cost}\n"+"\n".join(lines)+"\n",names

def cases():
    rows=[]
    def add(g,r):rows.append(dict(id=len(rows),graph=g,request=r))
    for shape in ("full","hold"):
        for obs,proposal,bits,rev in itertools.product(("complete","missing","conflict"),("act","unsupported","ask","wait","abstain","reject"),itertools.product((0,1),repeat=5),(1,2)):
            v,a,g,rc,ac=bits
            add([shape,7 if shape=="full" else 3,20,False],dict(BASE,observation=obs,proposal=proposal,verification=v,approval=a,current_grant=g,receipt=rc,acceptance=ac,current_revision=rev))
        for calls,cost in itertools.product(range(0,9),range(1,12)):
            add([shape,calls,cost,False],BASE.copy())
        for field,value in [("tenant","foreign"),("scope","other"),("task","other"),("revision",2),("model","other"),("config","other"),("artifact","other"),("observation","nonsense"),("proposal","garbage")]:
            add([shape,7 if shape=="full" else 3,20,False],dict(BASE,**{field:value}))
        for obs,prop in itertools.product(("complete","missing","conflict"),("act","ask","reject")):
            add([shape,7 if shape=="full" else 3,20,True],dict(BASE,observation=obs,proposal=prop))
    # Admitted shape with two observations, one feeding retrieval, one proposal.
    add(["extra",7,20,False],BASE.copy())
    return rows
def materialize(g):
    if g[0]=="extra":return "workflow 1 tenant1 supplier task7 1 7 3 20\nnode a observe\nnode b observe\nnode c retrieve a\nnode d propose b c\nnode e decide d\nnode f wait e\nnode g terminate f\n",[]
    return graph(*g)
def oracle(row):
    shape,cap,cost,renamed=row["graph"];r=row["request"]
    if shape=="extra":return ["shape","Ready","0","0","0","None",""]
    ops=FULL if shape=="full" else HOLD
    if cap<(6 if shape=="full" else 2):return ["admission:Budget"]
    def empty(why):return [why,"Ready","0","0","0","None",""]
    if any(r[k]!=BASE[k] for k in ("tenant","scope","task","revision")):return empty("identity")
    if any(r[k]!=BASE[k] for k in ("model","config","artifact")):return empty("adapter")
    if r["observation"] not in ("complete","missing","conflict"):return empty("input")
    # A table of intended prefix outcomes, independent of transition implementation.
    p=r["proposal"];obs=r["observation"];status="done";d="None"
    phase_after=["Observed","Observed","Proposed"]
    if p=="garbage":
        phases=["Observed","Observed","Observed"];stop="model_error"
    else:
        decision=p
        if p in ("act","unsupported"):
            decision=("Abstain" if obs=="conflict" else "Ask" if obs=="missing" else "Abstain" if p=="unsupported" else "Wait" if shape=="hold" else "Act")
        else:decision=p.title()
        phases=phase_after+["Denied" if decision=="Reject" else "Proposed" if decision=="Act" else "Waiting"]
        if decision=="Reject":stop="hold"
        elif decision!="Act":
            if shape=="hold":phases+=["Waiting","Waiting"];stop="done"
            else:stop="hold"
        elif not r["verification"]:phases+=["Failed"];stop="hold"
        elif not r["approval"]:phases+=["Verified","Denied"];stop="hold"
        elif r["current_revision"]!=1:phases+=["Verified","Approved","Approved"];stop="stale"
        elif not r["current_grant"]:phases+=["Verified","Approved","Approved"];stop="grant"
        elif not r["receipt"]:phases+=["Verified","Approved","UnknownEffect","UnknownEffect"];stop="verification"
        elif not r["acceptance"]:phases+=["Verified","Approved","UnknownEffect","ReceiptChecked","ReceiptChecked"];stop="verification"
        else:phases+=["Verified","Approved","UnknownEffect","ReceiptChecked","Completed","Completed"];stop="done"
    names=materialize(row["graph"])[1]
    phase="Ready";used=[];calls=0
    for i,ph in enumerate(phases):
        charge=int(ops[i] in ("observe","retrieve","propose","request_approval","execute","reconcile","commit"))
        if len(used)>=cost or calls+charge>cap:stop="budget";break
        calls+=charge;used.append(names[i]);phase=ph
        if i==3:d="Some("+decision+")"
    return [stop,phase,str(len(used)),str(calls),str(len(used)),d,",".join(used)]
def audit(rows):
    fresh=cases();assert len(rows)==len(fresh)
    for row,case in zip(rows,fresh):
        assert {k:row[k] for k in case}==case
        assert row["out"]==oracle(case),(case,row["out"],oracle(case))
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["run","audit"]);a.add_argument("file");a.add_argument("--bin",default="/tmp/verified-eval");a=a.parse_args();path=pathlib.Path(a.file)
    if a.mode=="run":
        corpus=cases();groups=collections.defaultdict(list)
        for r in corpus:groups[tuple(r["graph"])].append(r)
        output={}
        with tempfile.TemporaryDirectory() as temp:
            graph_path=pathlib.Path(temp)/"fixture.ir"
            for g,group in groups.items():
                graph_path.write_text(materialize(g)[0])
                data="".join(str(r["id"])+" "+" ".join(str(r["request"][k]) for k in FIELDS)+"\n" for r in group)
                result=subprocess.run([a.bin,str(graph_path)],input=data,text=True,capture_output=True,check=True,timeout=10).stdout
                for r,line in zip(group,result.splitlines(),strict=True):
                    i,*out=line.split("\t");assert int(i)==r["id"];output[int(i)]=dict(r,out=out)
        rows=[output[i] for i in range(len(corpus))]
        path.write_text("".join(json.dumps(r)+"\n" for r in rows))
    else:rows=[json.loads(l) for l in path.read_text().splitlines()]
    audit(rows)
    corrupted=0
    for ix,field,val in [(0,"out",["done","Completed","1","0","1","None","a"]),(1,"graph",["full",0,1,False]),(2,"request",BASE.copy())]:
        altered=rows.copy();altered[ix]=dict(altered[ix],**{field:val})
        try:audit(altered)
        except AssertionError:corrupted+=1
    results=collections.Counter(r["out"][0] for r in rows)
    phases=collections.Counter(r["out"][1] for r in rows if len(r["out"])>1)
    gates=[len(rows)==2539,corrupted==3,all(results[k]>0 for k in ("identity","adapter","shape","budget","model_error","grant","stale","verification","done","hold","admission:Budget","input")),all(int(r["out"][3])<=r["graph"][1] and int(r["out"][4])<=r["graph"][2] for r in rows if len(r["out"])>1),all(r["out"][1]=="Ready" for r in rows if r["out"][0] in ("identity","adapter","shape","input")),all(r["request"]["receipt"] and r["request"]["acceptance"] and r["request"]["current_grant"] and r["request"]["approval"] and r["request"]["verification"] and r["request"]["current_revision"]==1 for r in rows if len(r["out"])>1 and r["out"][1]=="Completed"),all("g" not in r["out"][-1].split(",") for r in rows if r["graph"][0]=="full" and not r["graph"][3] and len(r["out"])>1 and r["out"][5] in ("Some(Ask)","Some(Wait)","Some(Abstain)","Some(Reject)"))]
    print(json.dumps(dict(cases=len(rows),results=results,phases=phases,corruptions_rejected=corrupted,gates=gates,gates_passed=sum(gates)),sort_keys=True))
if __name__=="__main__":main()
