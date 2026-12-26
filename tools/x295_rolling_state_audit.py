"""Independent reference replay of sequential known/unknown slot maps."""
import argparse,copy,hashlib,json,pickle
from pathlib import Path
from tools.x292_mutation import load, fit, choices
from tools.x292_mutation_pins import TRAIN, TEST as T2
from tools.x291_slot import FILES as T1
from tools.x293_mutation_model import TEST as T3,MODEL_HASH
from tools.x294_mutation_gate import TEST as T4
from tools.x295_rolling_state import TEST
from tools.x292_mutation_audit import reference,file
from tools.x293_mutation_model_audit import get_raw
P=("blind","verified_retain","global","schema","candidate","oracle_mask")
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def truth(f,slots):
    return {k:sorted(set(h(x.casefold()) for x in f["state"]["slot_values"].get(k,[]))) for k in slots}
def metrics(state,gold,removed):
    wrong_value=wrong_absence=pos=absent=exact=0
    for k,x in state.items():
        v=x[0];t=gold[k]
        if v==t:exact+=1
        if v:
            if set(v)<=set(t):pos+=1
            else:wrong_value+=1
        elif t:wrong_absence+=1
        else:absent+=1
    return dict(fields=len(gold),positive=sum(bool(x) for x in gold.values()),absent=sum(not x for x in gold.values()),known=len(state),unknown=len(gold)-len(state),valid_positive=pos,valid_absent=absent,exact_fields=exact,wrong_value=wrong_value,wrong_absence=wrong_absence,complete_exact=int(exact==len(gold)),invalidations=removed)
def validate_state(got,want,slots,history):
    assert got==want and set(got)<=set(slots)
    for k,(v,origin) in got.items():
        assert v==sorted(set(v)) and origin in history
        assert all(isinstance(x,str) and len(x)==64 for x in v)
def audit(train,test,previous,out):
    src=get_raw(test,TEST)
    for base,pins in zip(previous,(T1,T2,T3,T4)):assert not set(src)&set(get_raw(base,pins))
    assert not set(src)&set(get_raw(train,TRAIN))
    ref=reference(test,TEST,True)["test"];candidate={r["key"]:r for r in load(test,TEST,"test")}
    assert set(ref)==set(candidate)
    data=load(train,TRAIN,"development");H,sm,pm,_=fit([r for r in data if r["split"]=="train"])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH
    schemas={s["service_name"]:s for s in file(test/"schema.json",TEST["schema.json"])}
    rows=[json.loads(l) for l in (out/"states.jsonl").read_text().splitlines()]
    rr={r["key"]:r for r in rows};assert len(rr)==len(rows)
    counts=dict(dialogues=0,after_states=0,reviews=0,unchanged_reviews=0,one_reviews=0,unresolved_reviews=0,available=0,correct_candidates=0,unsupported_changing=0)
    totals={p:{} for p in P};keys=set();one_example=None;origins=set()
    for name,sha in TEST.items():
        if name=="schema.json":continue
        for d in file(test/name,sha):
            did=d["dialogue_id"];us=[(i,t) for i,t in enumerate(d["turns"]) if t["speaker"]=="USER"]
            if len(d["services"])!=1 or len(us)<2:continue
            ser=d["services"][0]
            if not all(len(t["frames"])==1 and t["frames"][0]["service"]==ser for i,t in us):continue
            sc=schemas[ser];slots=sorted(x["name"] for x in sc["slots"]);intents={i["name"]:i for i in sc["intents"]}
            prev=truth(us[0][1]["frames"][0],slots);origin=did+"|"+str(us[0][0]);history={origin}
            worlds={p:{k:[list(v),origin] for k,v in prev.items()} for p in P};counts["dialogues"]+=1
            for j,(i,t) in enumerate(us[1:]):
                key=did+"|"+str(i);keys.add(key);history.add(key);row=rr[key];frame=t["frames"][0];cur=truth(frame,slots);changed=[k for k in slots if cur[k]!=prev[k]]
                assert (row["service"],row["file"],row["changed"])==(ser,name,changed)
                act=frame["state"]["active_intent"];scope=sorted(set(intents[act]["required_slots"]+list(intents[act]["optional_slots"]))) if act in intents else slots
                assert row["scope"]==scope
                expected=None
                if key in candidate:
                    q=choices(candidate[key],H,sm,pm);p=q["policies"]["factorized"]
                    expected=None if p is None else p["value"]
                assert row["pred"]==expected
                match=False;val=None
                if expected is not None:
                    slot,a,b=expected;assert key in ref and slot in ref[key]["fields"] and (a,b) in ref[key]["spans"]
                    val=h(t["utterance"][a:b].casefold());match=expected==ref[key]["label"]
                    counts["available"]+=1;counts["correct_candidates"]+=match
                assert row["proposal_sha256"]==val and row["source_correct"]==match
                review=(j-int(h("x295-review:"+did),16))%4==0
                verdict=("unchanged" if not changed else "one" if match else "unresolved") if review else "unreviewed"
                assert (row["reviewed"],row["adjudication"])==(review,verdict)
                if review:
                    counts["reviews"]+=1;counts[verdict+"_reviews"]+=1
                counts["unsupported_changing"]+=bool(changed) and (key not in ref or ref[key]["label"] is None)
                counts["after_states"]+=1
                for policy in P:
                    old=worlds[policy];new=dict(old)
                    if expected is not None and (policy=="blind" or verdict=="one"):new[expected[0]]=[[val],key]
                    elif policy not in ("blind","verified_retain") and verdict not in ("unchanged","one"):
                        invalidate=slots if policy=="global" else scope if policy=="schema" else ([expected[0]] if expected is not None else scope) if policy=="candidate" else changed
                        new={k:v for k,v in old.items() if k not in invalidate}
                    validate_state(row["states"][policy],new,slots,history)
                    m=metrics(new,cur,len(set(old)-set(new)))
                    for k,v in m.items():totals[policy][k]=totals[policy].get(k,0)+v
                    if one_example is None and new:one_example=(copy.deepcopy(new),slots,set(history))
                    worlds[policy]=new
                prev=cur
    assert keys==set(rr)
    report=json.loads((out/"report.json").read_text());assert totals==report["totals"] and counts==report["inputs"]
    sc=totals["schema"];g=totals["global"];vr=totals["verified_retain"]
    wrong=lambda x:x["wrong_value"]+x["wrong_absence"]
    gates=dict(zero_wrong=wrong(sc)==0,positive_gain=sc["valid_positive"]>=max(g["valid_positive"]*1.15,g["valid_positive"]+20),positive_recall=sc["valid_positive"]>=.20*sc["positive"],fewer_stale=wrong(sc)<wrong(vr))
    # Deliberate receipt corruption: replaced value, origin, missing entry, unknown-as-absent.
    good,slots,history=one_example;key=next(iter(good));controls=0
    for defect in ("value","origin","drop","absence"):
        alt=copy.deepcopy(good)
        if defect=="value":alt[key][0]=["invalid"]
        elif defect=="origin":alt[key][1]="future-turn"
        elif defect=="drop":del alt[key]
        else:
            alt[key][0]=[] if alt[key][0] else ["a"*64]
        try:validate_state(alt,good,slots,history)
        except AssertionError:controls+=1
        else:raise AssertionError(defect)
    assert keys!=set(list(rr)[:-1]);controls+=1
    result=dict(gates=gates,gate=all(gates.values()),controls=controls,verified_states=len(rows)*len(P),report=report)
    (out/"audit.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--previous",type=Path,nargs=4,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();audit(a.train,a.test,a.previous,a.output)
