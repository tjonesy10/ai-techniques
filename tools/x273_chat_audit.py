"""Independent selection and scoring of X273; main-file labels never reach runner."""
import argparse, hashlib, json, math, re
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq

def h(s): return hashlib.sha256(s.encode()).hexdigest()
def first_label(hexstr):
    try: s=bytes.fromhex(hexstr).decode().strip()
    except (ValueError,UnicodeError): return None
    return s if s in ("A","B","C","D") else None
def full_label(hexstr,chat=False):
    try: s=bytes.fromhex(hexstr).decode().strip()
    except (ValueError,UnicodeError): return None
    if chat:
        s=re.sub(r"^<\|message_model\|><\|content_text\|>", "", s)
        s=re.sub(r"(?:<\|end_message\|>)?(?:<\|content_model_end_sampling\|>)?$","",s).strip()
    m=re.fullmatch(r"(?:Answer:\s*)?([ABCD])\.?",s)
    return m[1] if m else None
def audit(src,out):
    assert hashlib.sha256((src/"main-test.parquet").read_bytes()).hexdigest()=="cd5483e366daa230c1c87bbdc512d8b7229f14f6dd04d19fc8b1a3855aaaa8a3"
    data={r["id"]:r for r in pq.read_table(src/"main-test.parquet").to_pylist()}
    assert len(data)==500
    old=set(sorted(data,key=lambda k:h("x272-obqa-first-24-v1:"+k))[:24])
    ids=sorted(set(data)-old,key=lambda k:h("x273-format-12-v1:"+k))[:12]
    expected={f"{i:02d}-{a}":k for i,k in enumerate(ids) for a in ("direct","instruction","chat")}
    results={"disjoint_ids":len(ids),"models":{}}
    for model in ("dory1","inkling3"):
        mf=json.loads((out/(model+".manifest.json")).read_text())
        manifests={r["key"]:r for r in mf}; assert len(mf)==len(manifests)==36
        prompts={}
        for line in (out/(model+".inputs.tsv")).read_text().splitlines():
            k,v=line.split("\t");assert k not in prompts
            prompts[k]=bytes.fromhex(v).decode()
        assert set(prompts)==set(manifests)==set(expected)
        for k,sid in expected.items():
            row=data[sid]; c=dict(zip(row["choices"]["label"],row["choices"]["text"]))
            q=" ".join(row["question_stem"].split())+" "+" ".join(" ".join(f"{letter}) {c[letter]}".split()) for letter in "ABCD")
            arm=k.split("-")[1]
            content="Choose the best answer. Respond with exactly one letter A, B, C or D. "+q
            if arm=="direct": p=q+" Answer:"
            elif arm=="instruction": p=content+" Answer:"
            elif model=="dory1": p="<|im_start|>system\n<|im_end|>\n<|im_start|>user\n"+content+"<|im_end|>\n<|im_start|>assistant\n<think></think>"
            else: p="<|message_system|><|content_text|>Thinking effort level: 0<|end_message|><|message_user|><|content_text|>"+content+"<|end_message|>"
            assert k in manifests and manifests[k]["source_id"]==sid and p==prompts[k] and h(p)==manifests[k]["prompt_sha256"]
        totals={a:Counter() for a in ("direct","instruction","chat")}; rows={}
        for line in (out/(model+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"): continue
            k,n,first,con,fc,fw,full,gen,ended,cpu,wall=line.split("\t"); assert k in expected and k not in rows
            arm=k.split("-")[1]; gold=data[expected[k]]["answerKey"]
            assert gold in ("A","B","C","D") and con in ("A","B","C","D")
            assert 0<int(n)<512 and 1<=int(gen)<=(1 if arm=="direct" else 8) and ended in ("0","1")
            assert all(math.isfinite(float(x)) and float(x)>=0 for x in (fc,fw,cpu,wall))
            assert float(fc)<=float(cpu)+.00001 and float(fw)<=float(wall)+.00001
            assert ended=="1" or int(gen)==(1 if arm=="direct" else 8)
            assert full.startswith(first) or (int(gen)==1 and ended=="1" and not full)
            raw=first_label(first); final=full_label(full,arm=="chat" and model=="inkling3")
            totals[arm].update({"attempted":1,"first_correct":int(raw==gold),"first_invalid":int(raw is None),"constrained_correct":int(con==gold),"full_correct":int(final==gold),"full_invalid":int(final is None),"ended":int(ended),"generated_tokens":int(gen),"prompt_tokens":int(n),"first_cpu":float(fc),"first_wall":float(fw),"full_cpu":float(cpu),"full_wall":float(wall)})
            rows[k]={"gold":gold,"first":raw,"constrained":con,"full":final}
        missing=sorted(set(expected)-set(rows))
        pairs={}
        # Practical comparison to direct constrained label; also compare chat
        # full to equally budgeted instruction-only full.
        for arm,base,bfield in (("instruction","direct","constrained"),("chat","direct","constrained"),("chat","instruction","full")):
            counts=Counter({"gains":0,"regressions":0})
            for i in range(12):
                b=rows.get(f"{i:02d}-{base}");c=rows.get(f"{i:02d}-{arm}")
                if b and c:
                    before=b[bfield]==b["gold"];after=c["full"]==c["gold"]
                    counts.update({"gains":int(after and not before),"regressions":int(before and not after)})
            pairs[f"{arm}_vs_{base}"]=counts
        receipt=json.loads((out/(model+".receipt.json")).read_text())
        b=totals["direct"]; c=totals["chat"]
        gate={"complete":not missing and receipt["exit"]==0,"gain":c["full_correct"]>=b["constrained_correct"]+2,
            "regressions":pairs["chat_vs_direct"]["regressions"]<=1,"cpu_per_correct":bool(c["full_correct"] and b["constrained_correct"] and c["full_cpu"]/c["full_correct"]<=b["first_cpu"]/b["constrained_correct"]),
            "chat_specific":c["full_correct"]>=totals["instruction"]["full_correct"]+2}
        results["models"][model]={"receipt":receipt,"totals":totals,"pairs":pairs,"missing":missing,"gate":gate,"rows":rows}
    return results
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    for s,chat,expected in [(" A",False,"A"),("Answer: B.",False,"B"),("A or B",False,None),("AB",False,None),("<|message_model|><|content_text|>C<|end_message|>",True,"C"),("<|message_model|><|content_thinking|>D",True,None),("D. Extra",False,None),("",False,None)]:
        assert full_label(s.encode().hex(),chat)==expected
    print(json.dumps(audit(a.source,a.output),indent=2))
