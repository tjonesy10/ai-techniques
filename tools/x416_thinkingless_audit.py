"""Independent receipt audit: no model calls and no generation-driver imports."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

KEY={0:"B",1:"A",2:"C",3:"D"}
ARMS=("base","control","target")
MODES=("prefill","native")
SEEDS=(42,43,44)
FINAL="<|message_model|><|content_text|>"
THOUGHT="<|message_model|><|content_thinking|>"
END="<|end_message|>"
EOS="<|content_model_end_sampling|>"
LABEL=re.compile(r"\s*([ABCD])\.?\s*")


def score(g,mode):
    if mode=="native":
        if g.startswith(THOUGHT):
            t=g[len(THOUGHT):].split(END,1)
            if len(t)!=2 or FINAL in t[0] or not t[1].startswith(FINAL):
                return None,"no_final"
            g=t[1]
        if not g.startswith(FINAL):
            return None,"no_final"
        g=g[len(FINAL):]
    if g.endswith(EOS):
        g=g[:-len(EOS)]
    if g.endswith(END):
        g=g[:-len(END)]
    m=LABEL.fullmatch(g)
    return (m[1],"valid") if m else (None,"invalid")


def audit(out):
    manifest=json.loads((out/"manifest.json").read_text())
    inputs=[line.split("\t") for line in (out/"inputs.tsv").read_text().splitlines()]
    keys=[f"{i:02d}-{s}-{m}-{a}" for i in KEY for s in SEEDS for m in MODES for a in ARMS]
    assert len(manifest)==len(inputs)==len(keys)==72
    assert len({r["key"] for r in manifest})==72
    assert {k for k,p in inputs}==set(keys)=={r["key"] for r in manifest}
    md={r["key"]:r["prompt_sha256"] for r in manifest}
    for k,p in inputs:
        assert hashlib.sha256(bytes.fromhex(p)).hexdigest()==md[k]
    for i in KEY:
        for m in MODES:
            assert len({md[f"{i:02d}-{s}-{m}-{a}"] for s in SEEDS for a in ARMS})==1
    rows={}
    load=None
    for line in (out/"outputs.tsv").read_text().splitlines():
        fields=line.split("\t")
        if fields[0]=="LOAD":
            assert len(fields)==3 and load is None
            load=[float(v) for v in fields[1:]]
            continue
        assert len(fields)==12
        k,inp,raw,selected,fc,fw,g,ng,eog,c,w,at=fields
        assert k in keys and k not in rows
        i,s,mode,arm=k.split("-")
        i=int(i); s=int(s); inp=int(inp); ng=int(ng); at=int(at)
        fc,fw,c,w=map(float,(fc,fw,c,w))
        assert all(math.isfinite(v) and v>=0 for v in (fc,fw,c,w))
        assert c+1e-8>=fc and w+1e-8>=fw
        assert 0<inp<512 and 1<=ng<=(24 if mode=="native" else 4) and 0<=at<=ng
        assert eog in ("0","1") and selected in KEY.values()
        generated=bytes.fromhex(g).decode("utf-8",errors="replace")
        assert bytes.fromhex(g).startswith(bytes.fromhex(raw))
        label,status=score(generated,mode)
        rows[k]={"correct":label==KEY[i],"status":status,"tokens":ng,"cpu":c,"wall":w}
    # Deliberate scorer controls.
    assert score(THOUGHT+"A"+END+FINAL+"B"+EOS,"native")==("B","valid")
    assert score(THOUGHT+"B"+END,"native")== (None,"no_final")
    assert score(FINAL+"B or A","native")== (None,"invalid")
    assert score("B"+END+EOS,"prefill")==("B","valid")
    assert score("B because yes","prefill")== (None,"invalid")
    summary={}
    for m in MODES:
        for a in ARMS:
            group=[rows.get(f"{i:02d}-{s}-{m}-{a}") for i in KEY for s in SEEDS]
            correct=sum(bool(r and r["correct"]) for r in group)
            cpu=sum(r["cpu"] for r in group if r)
            summary[f"{m}-{a}"]={"rows":sum(r is not None for r in group),"correct":correct,
               "all_three":sum(all(group[j*3+t] and group[j*3+t]["correct"] for t in range(3)) for j in range(4)),
               "no_final":sum(bool(r and r["status"]=="no_final") for r in group),
               "invalid":sum(bool(r and r["status"]=="invalid") for r in group),
               "tokens":sum(r["tokens"] for r in group if r),"cpu_s":cpu,
               "cpu_per_correct":cpu/correct if correct else None}
    base=summary["native-base"]; control=summary["native-control"]; target=summary["native-target"]
    regressions=sum(bool(rows.get(f"{i:02d}-{s}-native-base",{}).get("correct") and not rows.get(f"{i:02d}-{s}-native-target",{}).get("correct")) for i in KEY for s in SEEDS)
    receipt=json.loads((out/"receipt.json").read_text())
    gates=[len(rows)==72 and receipt["exit"]==0,target["correct"]>=base["correct"]+2 and target["correct"]>=control["correct"]+2,
           regressions==0,target["all_three"]>=base["all_three"]+1,
           target["cpu_per_correct"] is not None and base["cpu_per_correct"] is not None and target["cpu_per_correct"]<=base["cpu_per_correct"],
           summary["prefill-target"]["correct"]>=summary["prefill-base"]["correct"]]
    return {"receipt":receipt,"load_cpu_wall":load,"rows":len(rows),"missing":72-len(rows),"arms":summary,
          "native_base_correct_regressions":regressions,"gates":gates,"gates_passed":sum(gates),"scorer_controls":5}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.output),indent=2))
