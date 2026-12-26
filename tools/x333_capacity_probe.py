"""Capacity-checked exact replay of X331 frozen model inputs, no prompt edits."""
import argparse,collections,hashlib,json,re,time,subprocess,sys
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x331_retail_observation_cards import BACKENDS,construct,prepare,prompt,h
def extract_preflight(out,backend):
    # Runtime logs can contain arbitrary tokenizer bytes. Decode only the
    # controlled ASCII preflight marker rows, not unrelated diagnostics.
    marker=b"X333_PRECHECK\t"
    checks=[]
    for line in (out/(backend+".log")).read_bytes().splitlines():
        if line.startswith(marker):
            k,n=line[len(marker):].decode("ascii").split("\t")
            assert re.fullmatch(r"[0-9a-f]{64}",k) and n.isdigit()
            checks.append([k,n])
    (out/(backend+".preflight.json")).write_text(json.dumps(checks,indent=2)+"\n")
    return checks

def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha: raise ValueError("weight mismatch")
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe_capacity.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    # Subprocess wrapper isolates execution RSS from compilation.
    harness="""import json, subprocess, sys, resource, time
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
with open(inp) as f, open(out,'w') as g, open(log,'w') as h:
    try:
        rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=900).returncode
    except subprocess.TimeoutExpired:
        rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    p=subprocess.run([sys.executable,"-c",harness,str(exe),str(weights),str(loops),str(out/"inputs.tsv"),
        str(out/(backend+".tsv")),str(out/(backend+".log"))],capture_output=True,text=True)
    (out/(backend+".receipt.json")).write_text(p.stdout)
    extract_preflight(out,backend)
    print(backend,p.stdout,p.stderr,flush=True)
    return p.returncode
def score(source,out,audit=False):
    cases,n=construct(source);byid={c["uid"]:c for c in cases}
    m=json.loads((out/"manifest.json").read_text())["rows"];assert len(m)==24
    allrows=[];process={};summary={};gates={}
    base=[]
    start=time.process_time()
    for c in cases:
        chosen=c["ranked"][0] if c["scores"][c["ranked"][0]]>0 else "HOLD"
        base.append(chosen in c["acceptable"])
    base_cpu=time.process_time()-start
    for b in BACKENDS:
        proc=json.loads((out/(b+".receipt.json")).read_text());assert proc["exit"]==0;process[b]=proc
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
        raw={x.split("\t")[0]:x.split("\t")[1:] for x in lines[1:]};assert len(raw)==24
        preflight=json.loads((out/(b+".preflight.json")).read_text());assert len(preflight)==24
        assert {k:int(v) for k,v in preflight}=={k:int(v[0]) for k,v in raw.items()}
        for r in m:
            c=byid[r["uid"]];assert r["options"]==c["opts"] and r["prompt_sha256"]==h(prompt(c,r["arm"]))
            tokens,hx,letter,cpu,wall=raw[r["key"]];assert 0<int(tokens)<=1024 and letter in "ABCD"
            byt=bytes.fromhex(hx);native=byt.decode(errors="replace").strip()
            allrows.append(dict(**r,backend=b,acceptable=c["acceptable"],source_gold=c["source_gold"],native=c["opts"]["ABCD".index(native)] if native in tuple("ABCD") else None,
                restricted=c["opts"]["ABCD".index(letter)],raw_sha256=hashlib.sha256(byt).hexdigest(),input_tokens=int(tokens),cpu_s=float(cpu),wall_s=float(wall)))
        arm_results={}
        for arm in ("full","card"):
            for mode in ("native","restricted"):
                rs=[r for r in allrows if r["backend"]==b and r["arm"]==arm];assert len(rs)==12
                correct=sum(r[mode] in r["acceptable"] for r in rs)
                wrong=sum(r[mode] not in (None,"HOLD") and r[mode] not in r["acceptable"] for r in rs)
                arm_results[arm+"_"+mode]=dict(correct=correct,wrong_product=wrong,invalid=sum(r[mode] is None for r in rs),hold=sum(r[mode]=="HOLD" for r in rs),input_tokens=sum(r["input_tokens"] for r in rs),cpu_s=sum(r["cpu_s"] for r in rs),cpu_per_correct=sum(r["cpu_s"] for r in rs)/correct if correct else None)
        # Counterfactual selection reuses actual paired forward costs, not new runtime.
        for mode in ("native","restricted"):
            rs=[r for r in allrows if r["backend"]==b and ((r["arm"]=="full")==r["selective_full"])];assert len(rs)==12
            correct=sum(r[mode] in r["acceptable"] for r in rs)
            arm_results["selective_"+mode]=dict(correct=correct,wrong_product=sum(r[mode] not in (None,"HOLD") and r[mode] not in r["acceptable"] for r in rs),
              invalid=sum(r[mode] is None for r in rs),hold=sum(r[mode]=="HOLD" for r in rs),input_tokens=sum(r["input_tokens"] for r in rs),
              cpu_s=sum(r["cpu_s"] for r in rs),cpu_per_correct=sum(r["cpu_s"] for r in rs)/correct if correct else None,full_reads=sum(r["selective_full"] for r in rs))
        x,y,z=arm_results["full_restricted"],arm_results["card_restricted"],arm_results["selective_restricted"]
        gates[b]={"card_correct_no_loss":y["correct"]>=x["correct"],"no_wrong_product_increase":y["wrong_product"]<=x["wrong_product"],"ten_percent_input_saving":y["input_tokens"]<=.9*x["input_tokens"],"case_cpu_no_increase":y["cpu_s"]<=x["cpu_s"],"two_more_correct_than_cheap":y["correct"]>=sum(base)+2}
        gates[b]["selective_no_quality_loss_and_ten_percent_saving"]=z["correct"]>=x["correct"] and z["wrong_product"]<=x["wrong_product"] and z["input_tokens"]<=.9*x["input_tokens"]
        summary[b]=arm_results
    previous={r["key"]:r for r in map(json.loads,(ROOT/"runs/X331-dev-001/rows.jsonl").read_text().splitlines())}
    now=[r for r in allrows if r["backend"]=="dory1"]
    repeat={"same_tokens":sum(r["input_tokens"]==previous[r["key"]]["input_tokens"] for r in now),"same_native_bytes":sum(r["raw_sha256"]==previous[r["key"]]["raw_sha256"] for r in now),"same_restricted":sum(r["restricted"]==previous[r["key"]]["restricted"] for r in now)}
    report={"dory_repeat":repeat,"capacity":{"dory1":max(r["input_tokens"] for r in now),"inkling3":max(r["input_tokens"] for r in allrows if r["backend"]=="inkling3")},"models":summary,"gates":gates,"processes":process,"cheap":{"correct":sum(base),"decision_cpu_s":base_cpu},"eligible_positions":n,"candidate_source_read_coverage":sum(c["acceptable"]!=["HOLD"] for c in cases)}
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text());assert old==allrows and all(prev[k]==report[k] for k in ("models","gates","processes","eligible_positions","candidate_source_read_coverage","dory_repeat","capacity"))
        for r in allrows:
            c=byid[r["uid"]]
            assert r["acceptable"]==(sorted(set(c["opts"])&set(r["source_gold"])) or ["HOLD"])
            assert r["restricted"] in r["options"] and (r["native"] is None or r["native"] in r["options"])
        (out/"audit.json").write_text(json.dumps({"verified_readouts":len(old),"verified_choices":2*len(old)},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in allrows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert a.workspace and a.backend
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X333-dev-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
