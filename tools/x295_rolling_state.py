"""Sequential projection of uncertain dialogue state on fresh source."""
import argparse,hashlib,json,pickle,resource,time
from pathlib import Path
from tools.x292_mutation import load,fit,choices,read,h
from tools.x292_mutation_pins import TRAIN
from tools.x293_mutation_model import MODEL_HASH
from runtime.observation_projection import Fact,Mutation,POLICIES,project
TEST={'dialogues_013.json':'b31c288da94b084e4963e7eda27e11922c7c230e9de0bb159856facb442684bc','dialogues_014.json':'52c79021d28c2bb2bb69210f360c61c49250696eaf1b04fdfa89e1fd9a7be2c7','dialogues_015.json':'4e14295fac05ce179d72ec30b67f6b01e24e2d4c4836b95cc842d8ae4a93131f','schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb'}
def values(v):return tuple(sorted({h(x.casefold()) for x in v}))
def state_for(f,fields):return {k:values(f["state"]["slot_values"].get(k,[])) for k in fields}
def public(state):return {k:[list(v.values),v.origin] for k,v in sorted(state.items())}
def metric(state,truth):
    m=dict(fields=len(truth),positive=sum(bool(v) for v in truth.values()),absent=sum(not v for v in truth.values()),known=len(state),unknown=len(truth)-len(state),valid_positive=0,valid_absent=0,exact_fields=0,wrong_value=0,wrong_absence=0,complete_exact=0)
    for k,v in state.items():
        t=truth[k]
        if v.values==t:m["exact_fields"]+=1
        if v.values and set(v.values)<=set(t):m["valid_positive"]+=1
        elif not v.values and not t:m["valid_absent"]+=1
        elif not v.values:m["wrong_absence"]+=1
        else:m["wrong_value"]+=1
    m["complete_exact"]=int(m["exact_fields"]==len(truth))
    return m
def run(train,test,out):
    t=time.perf_counter();c=time.process_time();out.mkdir(parents=True,exist_ok=True)
    tr=load(train,TRAIN,"development");H,sm,pm,_=fit([r for r in tr if r["split"]=="train"])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH
    setup={"cpu_s":time.process_time()-c,"wall_s":time.perf_counter()-t}
    proposed={r["key"]:r for r in load(test,TEST,"test")};schemas={s["service_name"]:s for s in read(test/"schema.json",TEST["schema.json"])}
    rows=[];tot={p:{} for p in POLICIES};inputs=dict(dialogues=0,after_states=0,reviews=0,unchanged_reviews=0,one_reviews=0,unresolved_reviews=0,available=0,correct_candidates=0,unsupported_changing=0);seen=set()
    for n,sha in TEST.items():
        if n=="schema.json":continue
        for d in read(test/n,sha):
            did=d["dialogue_id"];assert did not in seen;seen.add(did)
            if len(d["services"])!=1:continue
            ser=d["services"][0];user=[(i,x) for i,x in enumerate(d["turns"]) if x["speaker"]=="USER"]
            if len(user)<2 or any(len(x["frames"])!=1 or x["frames"][0]["service"]!=ser for _,x in user):continue
            schema=schemas[ser];fields=frozenset(x["name"] for x in schema["slots"]);first=user[0][1]["frames"][0]
            truth=state_for(first,fields);origin=did+"|"+str(user[0][0]);ledger={p:{k:Fact(v,origin) for k,v in truth.items()} for p in POLICIES}
            inputs["dialogues"]+=1
            off=int(h("x295-review:"+did),16)%4
            for pos,(i,x) in enumerate(user[1:]):
                key=did+"|"+str(i);f=x["frames"][0];state=state_for(f,fields)
                changed=frozenset(k for k in fields if truth[k]!=state[k])
                intent=next((z for z in schema["intents"] if z["name"]==f["state"]["active_intent"]),None)
                scope=frozenset(set(intent["required_slots"])|set(intent["optional_slots"])) if intent is not None else fields
                r=proposed.get(key);prop=None;pred=None;correct=False
                if r is not None:
                    q=choices(r,H,sm,pm);v=q["policies"]["factorized"]
                    if v is not None:
                        pred=v["value"];k,a,b=pred;prop=Mutation(k,h(x["utterance"][a:b].casefold()),key);correct=pred==r["gold"];inputs["available"]+=1;inputs["correct_candidates"]+=correct
                reviewed=pos%4==off;status="unreviewed"
                if reviewed:
                    inputs["reviews"]+=1
                    if not changed:status="unchanged";inputs["unchanged_reviews"]+=1
                    elif correct:status="one";inputs["one_reviews"]+=1
                    else:status="unresolved";inputs["unresolved_reviews"]+=1
                inputs["unsupported_changing"]+=bool(changed) and (r is None or r["gold"] is None)
                inputs["after_states"]+=1
                receipt=dict(key=key,file=n,service=ser,reviewed=reviewed,adjudication=status,pred=pred,proposal_sha256=None if prop is None else prop.value,source_correct=correct,changed=sorted(changed),scope=sorted(scope),states={})
                for p in POLICIES:
                    before=set(ledger[p]);ledger[p]=project(ledger[p],fields,p,prop,status,scope,changed)
                    m=metric(ledger[p],state);m["invalidations"]=len(before-set(ledger[p]))
                    for k,v in m.items():tot[p][k]=tot[p].get(k,0)+v
                    receipt["states"][p]=public(ledger[p])
                rows.append(receipt);truth=state
    (out/"states.jsonl").write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in rows))
    result=dict(inputs=inputs,totals=tot,setup=setup,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();run(a.train,a.test,a.output)
