"""Fresh NESTful source-only cohort; position-aware grammar and bounded feedback."""
import argparse, hashlib, json, resource, subprocess, time, signal
from pathlib import Path
from tools.x432_nested_probe import SOURCE, OPS, STATES, cohort as previous, prompt, grammar
from tools.x432_nested_audit import execute, unique

def cohort(path):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==SOURCE
    excluded={r["sample_id"] for r in previous(path)}
    rows=[]
    for i,line in enumerate(b.splitlines()):
        r=json.loads(line)
        if not i or r["sample_id"] in excluded:continue
        ts=r["tools"]
        if not {"add","subtract","multiply","divide","inverse"}<={t["name"] for t in ts}:continue
        if len(r["input"])>400 or len(ts)>11:continue
        if any(t["name"] not in OPS or set(t["output_parameters"])!={"result"} or set(t["parameters"])!={f"arg_{j}" for j in range(len(t["parameters"]))} or not 1<=len(t["parameters"])<=2 for t in ts):continue
        rows.append(r)
    return sorted(rows,key=lambda r:hashlib.sha256(("x433:"+r["sample_id"]).encode()).digest())[:8]

def lit(s):return json.dumps(s)
def step_rule(row,i):
    return f"step{i} ::= "+" | ".join(" ".join([lit("["),"ws",lit(json.dumps(t["name"])),"ws"]+sum(([lit(","),"ws",f"arg{i}","ws"] for _ in t["parameters"]),[])+[lit("]")]) for t in row["tools"])
def arg_rule(i):
    return f"arg{i} ::= number" + "".join(" | "+lit(json.dumps(f"r{j}")) for j in range(1,i))
def position_grammar(row):
    shared=grammar(row).splitlines()
    tail=[shared[1],shared[-1]]
    # Nested optional suffixes require a contiguous sequence.
    def suffix(i):
        return "" if i==7 else f'(ws "," ws step{i} {suffix(i+1)})?'
    root='root ::= "{" ws "\\"steps\\"" ws ":" ws "[" ws step1 '+suffix(2)+' ws "]" ws "}"'
    return "\n".join([root]+tail+[rule for i in range(1,7) for rule in (step_rule(row,i),arg_rule(i))])+"\n"
def next_grammar(row,i):
    shared=grammar(row).splitlines();base=[shared[1],shared[-1]]
    root='root ::= "{" ws "\\"step\\"" ws ":" ws step'+str(i)+' ws "}"'
    if i>1:root+=' | "{" ws "\\"stop\\"" ws ":" ws "true" ws "}"'
    return "\n".join([root]+base+[step_rule(row,i),arg_rule(i)])+"\n"
def next_prompt(row,steps,values):
    # Same question and tool signatures, transform only output interface.
    tools=prompt(row).split("Tools:\n",1)[1].rsplit("\nJSON:",1)[0]
    prior="\n".join(f"r{i+1} = {v!r} from {json.dumps(s)}" for i,(s,v) in enumerate(zip(steps,values))) or "(none)"
    return ("Solve using the listed tools. Return the next operation only as {\"step\":[\"tool\",argument1,argument2]}. "
            "Use numbers or strings \"r1\", \"r2\", etc. for existing previous results. "
            "When the last result answers the question, return {\"stop\":true}. Do not guess. "
            "Example first step for 2 times (3 plus 4): {\"step\":[\"add\",3,4]}. "
            "At most six operations.\nTools:\n"+tools+"\nVerified arithmetic results from your previous operations:\n"+prior+"\nJSON:")
def run(a):
    family,name,rev,sha,depth=STATES["dory1"];rt=a.workspace/family/"llama.cpp";weights=a.workspace/family/name;lib=rt/"build/bin"
    assert subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    a.out.mkdir(exist_ok=True,parents=True); exe=a.out/"probe";start=time.perf_counter()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(Path(__file__).with_name("x433_budget_probe.cpp")),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    s=time.process_time();rows=cohort(a.source);assert len(rows)==8
    source_cpu=time.process_time()-s
    input_receipts=[];case_receipts=[]
    with (a.out/"model.log").open("w") as l, (a.out/"calls.tsv").open("w") as ledger:
        proc=subprocess.Popen([str(exe),str(weights),str(depth)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=l,text=True,bufsize=1)
        def alarm(*_):raise TimeoutError("whole run 900s")
        signal.signal(signal.SIGALRM,alarm);signal.alarm(900)
        try:
            header=proc.stdout.readline().strip();assert header.startswith("LOAD\t")
            ledger.write(header+"\n");ledger.flush()
            def query(key,txt,g,budget):
                line="\t".join([key,txt.encode().hex(),g.encode().hex(),str(budget)])
                input_receipts.append(dict(id=key,prompt_sha256=hashlib.sha256(txt.encode()).hexdigest(),grammar_sha256=hashlib.sha256(g.encode()).hexdigest(),cap=budget))
                proc.stdin.write(line+"\n");proc.stdin.flush()
                out=proc.stdout.readline().rstrip("\n");ledger.write(out+"\n");ledger.flush()
                k,n,raw,c,stop,cpu,wall=out.split("\t");assert k==key and int(c)<=budget
                return dict(raw=bytes.fromhex(raw).decode("utf-8","replace"),tokens=int(c),stop=stop,cpu=float(cpu),wall=float(wall))
            for j,row in enumerate(rows):
                ident=row["sample_id"]
                for arm in (("raw","pos","feedback"),("feedback","pos","raw"))[j%2]:
                    cpu0=time.process_time();count=0;steps=[];values=[];reason="cap"
                    if arm!="feedback":
                        rec=query(ident+"-"+arm,prompt(row),grammar(row) if arm=="raw" else position_grammar(row),96)
                        reason=rec["stop"]
                    else:
                        remaining=96
                        for i in range(1,7):
                            if remaining<1:break
                            rec=query(ident+"-feedback-"+str(i),next_prompt(row,steps,values),next_grammar(row,i),remaining)
                            count+=1;remaining-=rec["tokens"]
                            try:
                                obj=json.loads(rec["raw"],object_pairs_hook=unique)
                                if obj=={"stop":True} and steps:reason="stop";break
                                if type(obj)!=dict or set(obj)!={"step"}:raise ValueError("shape")
                                proposed=steps+[obj["step"]]
                                val,_=execute(row,proposed)
                                steps=proposed;values.append(val)
                                reason="step_limit" if i==6 else "budget"
                            except (ValueError,TypeError,ArithmeticError):
                                reason="invalid";break
                    case_receipts.append(dict(id=ident,arm=arm,steps=steps if arm=="feedback" else None,reason=reason,runner_cpu_s=time.process_time()-cpu0))
            proc.stdin.close();assert proc.wait(timeout=15)==0
        finally:
            signal.alarm(0)
            if proc.poll() is None:proc.kill();proc.wait()
    (a.out/"inputs.json").write_text(json.dumps(input_receipts,indent=2)+"\n")
    (a.out/"cases.json").write_text(json.dumps(case_receipts,indent=2)+"\n")
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    receipt=dict(exit=0,wall_s=time.perf_counter()-start,child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss,source_cpu_s=source_cpu)
    (a.out/"receipt.json").write_text(json.dumps(receipt)+"\n");print(receipt)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("workspace",type=Path);p.add_argument("out",type=Path);run(p.parse_args())
