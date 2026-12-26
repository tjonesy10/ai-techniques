"""Synthetic bitemporal memory controls on actual Dory/Inkling CPU models."""
import argparse,hashlib,json,random,time
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run
ARMS=("history","projection","tool")
FIXTURE=ROOT/"benchmarks/x276/cases.json"
def projection(case):
    state={}
    for key in case["keys"]:
        eligible=[e for e in case["events"] if e["key"]==key and e["day"]<=case["day"] and e["record"]<=case["known"]]
        state[key]=max(eligible,key=lambda e:(e["day"],e["record"]))["value"] if eligible else None
    return state
def result(case,state):
    vals=[state[k] for k in case["keys"]]
    return None if any(v is None for v in vals) else sum(vals)
def text(v):return "unknown" if v is None else str(v)
def fixture():
    rng=random.Random(276041)
    cases=[]
    specs=[(4,8,["A"]),(4,7,["A","B"]),(4,9,["A","B"]),(3,11,["A"]),(4,11,["A","B"]),(0,11,["A"]),(6,10,["A"]),(5,6,["A","B"])]
    for i,(day,known,keys) in enumerate(specs):
        a,b,c,d,e,f,g,h,j,k=[rng.randint(1,15) for _ in range(10)]
        rows=[("A",1,a),("B",1,b),("C",3,c),("A",4,d),("B",4,e),("A",2,f),("B",4,None),("A",4,g),("B",4,h),("A",6,j),("B",2,k)]
        events=[{"record":r,"key":key,"day":date,"value":v} for r,(key,date,v) in enumerate(rows,1)]
        case={"id":f"tm{i:02d}","events":events,"day":day,"known":known,"keys":keys}
        answer=result(case,projection(case))
        options=[None,answer,answer+1,answer+3] if answer is not None else [None,4,8,12]
        rng.shuffle(options);case["options"]=options
        cases.append(case)
    return cases
def question(case):
    keys=case["keys"]
    query=("quantity of "+keys[0] if len(keys)==1 else "sum of quantities of "+" and ".join(keys))
    choices=" ".join(f"{l}) {text(v)}" for l,v in zip("ABCD",case["options"]))
    return f"What is the {query} on effective day {case['day']} using only records through {case['known']}? If any requested quantity is unknown, answer unknown. {choices} Answer:"
def render(case,arm,state,answer):
    if arm=="history":
        history="; ".join(f"r{e['record']} d{e['day']} {e['key']}={text(e['value'])}" for e in case["events"])
        return "Records list receipt number r and effective day d. Ignore records after known cutoff and days after effective cutoff. For each requested key use the latest effective day, then highest record number on that day. A value unknown retracts that key. "+history+". "+question(case)
    if arm=="projection":
        return "Verified state at the requested cutoffs: "+", ".join(f"{k}={text(v)}" for k,v in state.items())+". "+question(case)
    if arm=="tool":
        return "Verified exact tool result for the requested query and cutoffs: "+text(answer)+". "+question(case)
    raise ValueError(arm)
def prepare(out):
    cases=json.loads(FIXTURE.read_text())
    assert cases==fixture()
    rows=[];prompts=[]
    for i,case in enumerate(cases):
        t=time.process_time();state=projection(case);proj=time.process_time()-t
        t=time.process_time();answer=result(case,state);execute=time.process_time()-t
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            p=render(case,arm,state,answer)
            key=case["id"]+"-"+arm
            rows.append({"key":key,"prompt_sha256":hashlib.sha256(p.encode()).hexdigest(),
                         "projection_cpu_s":proj if arm!="history" else 0.0,
                         "exact_cpu_s":execute if arm=="tool" else 0.0})
            prompts.append(key+"\t"+p)
    (out/"inputs.tsv").write_text("\n".join(prompts)+"\n")
    (out/"manifest.json").write_text(json.dumps(rows,indent=2)+"\n")
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);prepare(a.output)
    for b in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,b),flush=True)
if __name__=="__main__":main()
