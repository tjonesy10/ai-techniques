"""Independent main-file prompt and strict output-channel audit."""
import argparse, hashlib, json, math, re
from pathlib import Path
from collections import Counter
import pyarrow.parquet as pq
def h(s): return hashlib.sha256(s.encode()).hexdigest()
THINK="<|message_model|><|content_thinking|>"
FINAL="<|message_model|><|content_text|>"
END="<|end_message|>"
STOP="<|content_model_end_sampling|>"
CAPS={"direct":1,"prefill":8,"native":64}
def decode(s):
    try: return bytes.fromhex(s).decode()
    except (ValueError,UnicodeError): return None
def label(s):
    if s is None:return None
    match=re.fullmatch(r"(?:Answer:\s*)?([ABCD])\.?",s.strip())
    return match[1] if match else None
def parse(s,arm):
    if s is None:return None,"malformed"
    if arm=="direct":return label(s),"direct"
    if arm=="native":
        if s.startswith(THINK):
            body=s[len(THINK):]
            if END not in body:return None,"unclosed_thought"
            thought,rest=body.split(END,1)
            if "<|" in thought:return None,"malformed"
            if not rest.startswith(FINAL):return None,"no_final_channel"
            s=rest[len(FINAL):]
        elif s.startswith(FINAL):s=s[len(FINAL):]
        else:return None,"no_final_channel"
    for suffix in (STOP,END):
        if s.endswith(suffix):s=s[:-len(suffix)]
    x=label(s)
    return x,"final_label" if x else "invalid_final_text"
def audit(src,out):
    p=src/"main-test.parquet"
    assert hashlib.sha256(p.read_bytes()).hexdigest()=="cd5483e366daa230c1c87bbdc512d8b7229f14f6dd04d19fc8b1a3855aaaa8a3"
    data={r["id"]:r for r in pq.read_table(p).to_pylist()}
    assert len(data)==500
    old=set(sorted(data,key=lambda k:h("x272-obqa-first-24-v1:"+k))[:24])
    old.update(sorted(set(data)-old,key=lambda k:h("x273-format-12-v1:"+k))[:12])
    ids=sorted(set(data)-old,key=lambda k:h("x274-final-8-v1:"+k))[:8]
    expected={f"{i:02d}-{a}":k for i,k in enumerate(ids) for a in CAPS}
    manifest=json.loads((out/"manifest.json").read_text())
    m={r["key"]:r for r in manifest}; assert len(m)==len(manifest)==24
    prompts={}
    for line in (out/"inputs.tsv").read_text().splitlines():
        k,v=line.split("\t"); assert k not in prompts;prompts[k]=decode(v)
    assert set(prompts)==set(m)==set(expected)
    for k,sid in expected.items():
        row=data[sid];c=dict(zip(row["choices"]["label"],row["choices"]["text"]))
        q=" ".join(row["question_stem"].split())+" "+" ".join(" ".join(f"{x}) {c[x]}".split()) for x in "ABCD")
        a=k.split("-")[1]
        p=q+" Answer:" if a=="direct" else "<|message_system|><|content_text|>Thinking effort level: 0<|end_message|><|message_user|><|content_text|>Choose the best answer. Respond with exactly one letter A, B, C or D. "+q+END
        if a=="prefill":p+=FINAL
        assert prompts[k]==p and m[k]["source_id"]==sid and m[k]["prompt_sha256"]==h(p)
    totals={a:Counter() for a in CAPS};rows={}
    for line in (out/"outputs.tsv").read_text().splitlines():
        if line.startswith("LOAD\t"):continue
        k,n,first,con,fc,fw,full,gen,ended,cpu,wall,final_at=line.split("\t")
        assert k in expected and k not in rows
        arm=k.split("-")[1];gold=data[expected[k]]["answerKey"]
        assert gold in "ABCD" and con in "ABCD" and 0<int(n)<512
        assert 1<=int(gen)<=CAPS[arm] and (ended=="1" or int(gen)==CAPS[arm]) and ended in ("0","1")
        assert all(math.isfinite(float(t)) and float(t)>=0 for t in (fc,fw,cpu,wall))
        assert float(fc)<=float(cpu)+.00001 and float(fw)<=float(wall)+.00001
        assert full.startswith(first) and 0<=int(final_at)<=int(gen)
        assert arm=="native" or final_at=="0"
        if final_at!="0": assert FINAL in decode(full)
        first_s=decode(first); raw=first_s.strip() if first_s and first_s.strip() in "ABCD" and len(first_s.strip())==1 else None
        final,state=parse(decode(full),arm)
        # A forced letter at a native role-token position is only diagnostic.
        totals[arm].update({"attempted":1,"first_correct":int(raw==gold),"constrained_correct":int(con==gold),"full_correct":int(final==gold),"full_invalid":int(final is None),state:1,"generated_tokens":int(gen),"pre_final_tokens":int(final_at) if int(final_at) else (int(gen) if arm=="native" else 0),"final_channel_seen":int(int(final_at)>0),"ended":int(ended),"first_cpu":float(fc),"full_cpu":float(cpu),"first_wall":float(fw),"full_wall":float(wall)})
        rows[k]={"gold":gold,"raw":raw,"constrained":con,"final":final,"state":state}
    missing=sorted(set(expected)-set(rows))
    receipt=json.loads((out/"receipt.json").read_text())
    comparisons={}
    for arm,field in (("prefill","constrained"),("prefill","final"),("native","final")):
        t=totals[arm];b=totals["direct"]; gains=regressions=0
        for i in range(8):
            old=rows.get(f"{i:02d}-direct");new=rows.get(f"{i:02d}-{arm}")
            if old and new:
                before=old["constrained"]==old["gold"];after=new[field]==new["gold"]
                gains+=after and not before;regressions+=before and not after
        correct=t["constrained_correct" if field=="constrained" else "full_correct"]
        cost=t["first_cpu" if field=="constrained" else "full_cpu"]
        comparisons[arm+"_"+field]={"gains":gains,"regressions":regressions,"cpu_per_correct":cost/correct if correct else None,
          "gate":{"complete":not missing and receipt["exit"]==0,"gain":correct>=b["constrained_correct"]+2,"regressions":regressions<=1,"cpu_per_correct":bool(correct and b["constrained_correct"] and cost/correct<=b["first_cpu"]/b["constrained_correct"])}}
    return {"receipt":receipt,"totals":totals,"comparisons":comparisons,"missing":missing,"rows":rows,"audit":{"prompt_hash_checks":24,"parser_controls":10,"source_ids":8}}
def controls():
    for s,a,result in [("A","direct","A"),("Answer: C."+END+STOP,"prefill","C"),(FINAL+"D"+END,"native","D"),(THINK+"A?"+END+FINAL+"B"+END+STOP,"native","B"),(THINK+"A","native",None),(THINK+"A"+END,"native",None),("A","native",None),(FINAL+"A or B","native",None),(THINK+"A"+FINAL+"B"+END,"native",None),(FINAL+"B"+END+"C","native",None)]:
        assert parse(s,a)[0]==result,(s,a,result)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    controls();print(json.dumps(audit(a.source,a.output),indent=2))
