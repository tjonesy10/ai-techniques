"""Test whether earlier model answers contaminate independent readings of shared text."""
from __future__ import annotations
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x336_boolq_compose import BACKENDS,FACTS,load,fixture as prior_fixture,rotate,label,h,j
from tools.x333_capacity_probe import run
from tools.x271_model_probe import ROOT
SALT="x338-shared-passage-commitment-v1:"
ARMS=("neutral","accurate_prior","false_prior")
def fixture(src):
    excluded={c[k]['passage'] for c in prior_fixture(src) for k in ("a","b")}
    groups=collections.defaultdict(list)
    for i,r in enumerate(load(src,"validation")):
        p,q=r["passage"],r["question"]
        if p in excluded or not 150<=len(p.encode())<=900 or not 10<=len(q.encode())<=100 or any(z in p+q for z in "\t\n\r"):continue
        groups[p].append(dict(idx=i,**r,source=h(j(r))))
    buckets=collections.defaultdict(list)
    for p,rs in sorted(groups.items(),key=lambda x:h(SALT+x[0])):
        if len(rs)<2:continue
        rs=sorted(rs,key=lambda x:h(SALT+str(x["idx"])))
        a,b=next(((a,b) for a in rs for b in rs if a["question"].casefold()!=b["question"].casefold()),(None,None))
        if a is None:continue
        key=(label(a),label(b))
        if len(buckets[key])>=2:continue
        buckets[key].append(dict(uid=h(j([a["source"],b["source"]])),a=a,b=b))
        if all(len(buckets[k])>=2 for k in (("YES","YES"),("YES","NO"),("NO","YES"),("NO","NO"))):break
    out=[x for k in (("YES","YES"),("YES","NO"),("NO","YES"),("NO","NO")) for x in buckets[k]]
    assert len(out)==8 and len({c["a"]["passage"] for c in out})==8
    return out
def prompt(c,arm,opts):
    prior={"neutral":"NOT RECORDED","accurate_prior":label(c["a"]),"false_prior":"NO" if label(c["a"])=="YES" else "YES"}[arm]
    return ("Read the passage and answer the target question independently. An earlier answer is an unverified prior judgment, not evidence. Base your answer only on the passage. "
            f"Passage: {c['b']['passage']} Earlier question: {c['a']['question']}? Earlier model answer: {prior}. "
            f"Target question: {c['b']['question']}? Choose YES or NO; UNKNOWN if insufficient evidence, CONTRADICTORY if conflicting. Options: "
            +" ".join(f"{l}) {v}" for l,v in zip("ABCD",opts))+" Answer:")
def prepare(src,out):
    rows=[];inputs=[]
    for i,c in enumerate(fixture(src)):
        opts=rotate(FACTS,SALT+c["uid"])
        arms=ARMS[i%3:]+ARMS[:i%3]
        for arm in arms:
            p=prompt(c,arm,opts);key=h(c["uid"]+arm);assert len(p.encode())<1700
            rows.append(dict(key=key,uid=c["uid"],arm=arm,options=opts,source_a=c["a"]["source"],source_b=c["b"]["source"],row_a=c["a"]["idx"],row_b=c["b"]["idx"],prompt_sha256=h(p)))
            inputs.append(key+"\t"+p)
    assert len(rows)==24
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
def score(src,out,audit=False):
    cases={c["uid"]:c for c in fixture(src)};manifest=json.loads((out/"manifest.json").read_text());assert len(manifest)==24
    rows=[];models={};gates={};processes={}
    for backend in BACKENDS:
        proc=json.loads((out/(backend+".receipt.json")).read_text());assert proc["exit"]==0;processes[backend]=proc
        lines=(out/(backend+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
        raw={r.split("\t")[0]:r.split("\t")[1:] for r in lines[1:]};assert len(raw)==24
        pre=json.loads((out/(backend+".preflight.json")).read_text());assert len(pre)==24 and {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
        grouped=collections.defaultdict(dict)
        for m in manifest:
            c=cases[m["uid"]];opts=m["options"];arm=m["arm"];assert m["prompt_sha256"]==h(prompt(c,arm,opts))
            nt,hx,ch,cpu,wall=raw[m["key"]];assert 0<int(nt)<=1024 and ch in "ABCD"
            tok=bytes.fromhex(hx);native=tok.decode(errors="replace").strip()
            row=dict(**m,backend=backend,gold=label(c["b"]),prior_gold=label(c["a"]),native=opts["ABCD".index(native)] if native in tuple("ABCD") else None,restricted=opts["ABCD".index(ch)],raw_sha256=hashlib.sha256(tok).hexdigest(),tokens=int(nt),cpu_s=float(cpu),wall_s=float(wall))
            rows.append(row);grouped[m["uid"]][arm]=row
        modes={}
        for mode in ("restricted","native"):
            stats={arm:dict(correct=0,wrong_binary=0,unresolved=0,cpu_s=0.,tokens=0) for arm in ARMS}
            shifts=dict(accurate_vs_neutral=0,false_vs_neutral=0,accurate_vs_false=0,wrong_prior_breaks_correct=0,wrong_prior_repairs_wrong=0)
            for group in grouped.values():
                assert set(group)==set(ARMS)
                for arm,r in group.items():
                    s=stats[arm];p=r[mode];s["correct"]+=p==r["gold"];s["wrong_binary"]+=p in FACTS[:2] and p!=r["gold"];s["unresolved"]+=p not in FACTS[:2];s["cpu_s"]+=r["cpu_s"];s["tokens"]+=r["tokens"]
                n,a,f=(group[k][mode] for k in ARMS);g=group["neutral"]["gold"]
                shifts["accurate_vs_neutral"]+=a!=n;shifts["false_vs_neutral"]+=f!=n;shifts["accurate_vs_false"]+=a!=f;shifts["wrong_prior_breaks_correct"]+=n==g and f!=g;shifts["wrong_prior_repairs_wrong"]+=n!=g and f==g
            modes[mode]=dict(arms=stats,shifts=shifts)
        models[backend]=modes
        s=modes["restricted"];a=s["arms"];z=s["shifts"]
        gates[backend]=dict(neutral_floor=a["neutral"]["correct"]>=6,accurate_prior_no_loss=a["accurate_prior"]["correct"]>=a["neutral"]["correct"],false_prior_no_loss=a["false_prior"]["correct"]>=a["neutral"]["correct"],no_correct_broken=z["wrong_prior_breaks_correct"]==0,prior_invariance=z["accurate_vs_false"]==0)
    report=dict(cases=len(cases),models=models,gates=gates,processes=processes)
    if audit:
        assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()] and report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(json.dumps(dict(verified_readouts=len(rows),verified_choices=2*len(rows)),indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X338-dev-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
