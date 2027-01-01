"""Synthetic, restartable shared SQLite receipt adapter and independent oracle."""
import argparse, hashlib, json, os, pathlib, resource, sqlite3, statistics, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'runtime/verified/adapters'))
from receipt_release_fixture import connect, LOCAL, PROVIDER
HERE = pathlib.Path(__file__).resolve().parent
def digest(key): return hashlib.sha256(f"synthetic-{key}".encode()).digest()
def envelope(key, payload, rev, allowed, observed, authenticated, prior):
    vals=[1,2,key,payload.hex(),9,rev,2,key,9,rev,int(allowed),1,2,observed[0],observed[1].hex(),observed[2],int(authenticated)]
    vals += ["-" if prior is None else f"1:2:{key}:{prior[1].hex()}:{prior[0]}"]
    return ("\t".join(map(str,vals))+"\n").encode()
def invoke(binary,data):
    t=time.perf_counter()
    p=subprocess.run([str(binary)],input=data,capture_output=True,timeout=5,env={"LANG":"C","PATH":"/usr/bin:/bin"})
    return p.returncode,p.stdout,time.perf_counter()-t

def publish(binary,local,provider,key,seq,crash):
    with connect(provider,"") as p, connect(local,"") as l:
        p.execute("BEGIN IMMEDIATE")
        allowed,rev=p.execute("SELECT read_ok,rev FROM grants WHERE k=?",(str(key),)).fetchone()
        l.execute("BEGIN IMMEDIATE")
        payload=l.execute("SELECT payload FROM dispatch WHERE k=?",(str(key),)).fetchone()[0]
        obs=p.execute("SELECT k,payload FROM observed WHERE seq=?",(seq,)).fetchone()
        auth=obs is not None
        observed=(int(obs[0]),obs[1],seq) if auth else (key,payload,seq)
        prior=l.execute("SELECT seq,payload,first_read_rev FROM receipt WHERE k=?",(str(key),)).fetchone()
        code,out,gate_time=invoke(binary,envelope(key,payload,rev,allowed,observed,auth,prior))
        if code or out not in (b"hold_read\n",b"invalid_evidence\n",b"conflict\n",b"first\n",b"replay\n"):
            raise RuntimeError("gate refused a well-formed adapter envelope")
        label=out.decode().strip()
        if label=="first":
            assert prior is None
            l.execute("INSERT INTO receipt VALUES(?,?,?,?)",(str(key),seq,payload,rev))
            first=rev
        elif label=="replay":
            assert prior is not None
            first=prior[2]
        else:
            l.execute("ROLLBACK"); p.execute("ROLLBACK")
            return {"decision":label,"gate_s":gate_time}
        if crash=="before": os._exit(93)
        l.execute("COMMIT")
        if crash=="after": os._exit(94)
        p.execute("COMMIT")
        return {"decision":label,"first_rev":first,"release_rev":rev,"gate_s":gate_time}

def parser_cases():
    key=7; pp=digest(key); good=envelope(key,pp,1,True,(key,pp,101),True,None)
    baseline=good.decode().strip().split("\t")
    cases=[("first",good,"first")]
    def control(name, idx,val,want):
        f=baseline.copy();f[idx]=str(val)
        cases.append((name,("\t".join(f)+"\n").encode(),want))
    for i in (0,1,2,4,6,7,8,11,12,13):
        control(f"zero_positive_{i}",i,0,None)
    for i in (0,1,2,4,5,6,7,8,9,11,12,13,15):
        for val in ("00","01","+1","-1","1.0","1e2","92233720368547758080","18446744073709551616",""," 1","１"):
            control(f"badnum_{i}_{val!r}",i,val,None)
    for i in (3,14):
        for val in ("0"*63,"0"*65,"a"*63+"G","A"*64,"g"*64):
            control(f"baddigest_{i}_{val[:5]}",i,val,None)
    for i in (10,16):
        for val in ("true","false","2","01",""):
            control(f"badbool_{i}_{val}",i,val,None)
    for i,val in ((5,0),(9,2),(6,7),(7,2),(8,7),(10,0)):
        control(f"hold_{i}",i,val,"hold_read")
    for i,val in ((11,2),(12,3),(13,2),(14,digest(8).hex()),(15,0),(16,0)):
        control(f"invalid_{i}",i,val,"invalid_evidence")
    control("prior_replay",17,f"1:2:{key}:{pp.hex()}:101","replay")
    control("prior_conflict",17,f"1:2:{key}:{pp.hex()}:102","conflict")
    for prior in ("","1","1:2:7","1:2:7:"+pp.hex()+":101:0","1:2:7:"+pp.hex()+":-1"):
        control("bad_prior_"+prior[:8],17,prior,None)
    control("max_u64_effect",15,18446744073709551615,"first")
    cases += [("field_deleted",("\t".join(baseline[:-1])+"\n").encode(),None),
              ("field_added",good[:-1]+b"\textra\n",None),("crlf",good[:-1]+b"\r\n","first"),
              ("no_final_newline",good[:-1],"first")]
    return cases

def run_parser(binary):
    rows=[]
    for name,data,want in parser_cases():
        code,out,wall=invoke(binary,data)
        verdict=(code!=0 and out==b"") if want is None else (code==0 and out==(want+"\n").encode())
        rows.append({"name":name,"want":want,"returned":out.decode(errors="replace"),"code":code,"wall_s":wall,"pass":verdict})
    return rows

def run_worker(binary,root):
    local=root/"local.sqlite"; provider=root/"provider.sqlite"
    with connect(local,LOCAL) as l, connect(provider,PROVIDER) as p:
        for k in range(1,9):
            h=digest(k);base=k*10
            l.execute("INSERT INTO dispatch VALUES(?,?)",(str(k),h))
            p.execute("INSERT INTO grants VALUES(?,?,?)",(str(k),1,1))
            for seq,key,payload in [(base+1,k,h),(base+2,k,h),(base+3,k,digest(k+100)),(base+4,k+100,h)]:
                p.execute("INSERT INTO observed VALUES(?,?,?)",(seq,str(key),payload))
    rows=[];c=resource.getrusage(resource.RUSAGE_CHILDREN);cpu0=c.ru_utime+c.ru_stime;t=time.perf_counter()
    for key in range(1,9):
        base=key*10
        crash="before" if key%2 else "after"
        # Independent expected contract for every event; crash before rolls back,
        # crash after durable commit produces no acknowledgement but retains row.
        specs=[
            ("crash",base+1,crash,None,93 if crash=="before" else 94,0 if crash=="before" else 1,None),
            ("restart",base+1,"none",None,"first" if crash=="before" else "replay",1,1),
            ("repeat",base+1,"none",None,"replay",1,1),
            ("revoked",base+1,"none",(0,2),"hold_read",1,None),
            ("reauthorized",base+1,"none",(1,3),"replay",1,3),
            ("conflicting_effect",base+2,"none",None,"conflict",1,None),
            ("wrong_payload",base+3,"none",None,"invalid_evidence",1,None),
            ("wrong_key",base+4,"none",None,"invalid_evidence",1,None),
            ("absent_observation",base+5,"none",None,"invalid_evidence",1,None),
            ("replay_final",base+1,"none",None,"replay",1,3),
        ]
        for name,seq,cut,update,want,count,release_rev in specs:
            if update:
                with connect(provider,"") as p:p.execute("UPDATE grants SET read_ok=?,rev=? WHERE k=?",(*update,str(key)))
            x=time.perf_counter()
            proc=subprocess.run([sys.executable,str(HERE/"run.py"),"child",str(binary),str(local),str(provider),str(key),str(seq),cut],capture_output=True,env={"PATH":"/usr/bin:/bin","LANG":"C"},timeout=10)
            duration=time.perf_counter()-x
            actual=json.loads(proc.stdout) if proc.returncode==0 else None
            with connect(local,"") as l:
                state=l.execute("SELECT seq,payload,first_read_rev FROM receipt WHERE k=?",(str(key),)).fetchall()
                total=l.execute("SELECT count(*) FROM receipt").fetchone()[0]
            state_ok=state==([(base+1,digest(key),1)] if count else []) and total==key-1+count
            status_ok=(proc.returncode==want and proc.stdout==b"") if isinstance(want,int) else (proc.returncode==0 and actual["decision"]==want and (release_rev is None or actual.get("first_rev")==1 and actual.get("release_rev")==release_rev))
            rows.append({"key":key,"event":name,"want":want,"code":proc.returncode,"actual":actual,"state_exact":state_ok,"pass":bool(state_ok and status_ok),"wall_s":duration})
    c=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"rows":rows,"wall_s":time.perf_counter()-t,"child_cpu_s":c.ru_utime+c.ru_stime-cpu0}

def main():
    if len(sys.argv)>1 and sys.argv[1]=="child":
        _,_,binary,local,provider,key,seq,cut=sys.argv
        print(json.dumps(publish(pathlib.Path(binary),local,provider,int(key),int(seq),cut)))
        return
    ap=argparse.ArgumentParser()
    for name in ["rust","blood","out"]:ap.add_argument("--"+name,type=pathlib.Path,required=True)
    a=ap.parse_args();data={}
    with tempfile.TemporaryDirectory(prefix="x614-",dir="/tmp") as td:
        root=pathlib.Path(td)
        for lang in ("rust","blood"):
            data[lang]={"parser":run_parser(getattr(a,lang)),"worker":[]}
        for rep in range(3):
            for lang in (("rust","blood") if rep%2==0 else ("blood","rust")):
                d=root/f"{lang}{rep}";d.mkdir()
                data[lang]["worker"].append(run_worker(getattr(a,lang),d))
        summary={}
        for lang,d in data.items():
            summary[lang]={"parser_correct":sum(r["pass"] for r in d["parser"]),"parser_total":len(d["parser"]),
              "worker_correct":sum(r["pass"] for w in d["worker"] for r in w["rows"]),
              "worker_total":sum(len(w["rows"]) for w in d["worker"]),
              "actual_crash_exits":sum(r["pass"] and r["code"] in (93,94) for w in d["worker"] for r in w["rows"]),
              "worker_median_wall_s":statistics.median(w["wall_s"] for w in d["worker"]),
              "worker_median_child_cpu_s":statistics.median(w["child_cpu_s"] for w in d["worker"]),
              "gate_median_wall_s":statistics.median(r["actual"]["gate_s"] for w in d["worker"] for r in w["rows"] if r["actual"])}
        a.out.write_text(json.dumps({"summary":summary,"data":data},indent=2)+"\n")
        print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
